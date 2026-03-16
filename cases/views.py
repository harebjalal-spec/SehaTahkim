import hashlib
import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.http import JsonResponse, HttpResponseForbidden
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Q
from accounts.decorators import admin_required, arbitrator_required
from accounts.models import AuditLog, User
from accounts.views import get_client_ip
from messaging.models import Notification
from .models import Case, WorkflowState, WorkflowTransition, CaseStatusHistory, CaseNote, Evidence
from .forms import CaseStep1Form, CaseStep2Form, EvidenceUploadForm, CaseNoteForm, CaseAssignForm, DraftRecommendationForm
from .workflow_service import ExpertOnlyRestriction
import magic


@login_required
def case_list_view(request):
    user = request.user
    
    if user.is_admin:
        cases = Case.objects.all()
    elif user.is_arbitrator:
        cases = Case.objects.filter(arbitrator=user)
    elif user.role == 'lawyer':
        cases = Case.objects.filter(
            Q(claimant=user) | Q(assigned_lawyer=user)
        )
    elif user.role == 'expert':
        cases = Case.objects.filter(
            Q(claimant=user) | Q(assigned_expert=user)
        )
    else:
        cases = Case.objects.filter(claimant=user)
    
    status_filter = request.GET.get('status')
    if status_filter:
        cases = cases.filter(status__name=status_filter)
    
    paginator = Paginator(cases, 10)
    page = request.GET.get('page')
    cases = paginator.get_page(page)
    
    statuses = WorkflowState.objects.filter(is_active=True)
    
    return render(request, 'cases/case_list.html', {
        'cases': cases,
        'statuses': statuses,
        'current_status': status_filter
    })


@login_required
def case_create_step1(request):
    if request.method == 'POST':
        form = CaseStep1Form(request.POST)
        if form.is_valid():
            request.session['case_step1'] = form.cleaned_data
            return redirect('case_create_step2')
    else:
        initial = request.session.get('case_step1', {
            'full_name': request.user.full_name,
            'national_id': request.user.national_id,
            'mobile': request.user.mobile,
            'email': request.user.email,
            'city': request.user.city,
        })
        form = CaseStep1Form(initial=initial)
    
    return render(request, 'cases/case_wizard_step1.html', {'form': form, 'step': 1})


@login_required
def case_create_step2(request):
    if 'case_step1' not in request.session:
        return redirect('case_create_step1')
    
    if request.method == 'POST':
        form = CaseStep2Form(request.POST)
        if form.is_valid():
            request.session['case_step2'] = {
                **form.cleaned_data,
                'incident_date': form.cleaned_data['incident_date'].isoformat()
            }
            return redirect('case_create_step3')
    else:
        initial = request.session.get('case_step2', {})
        form = CaseStep2Form(initial=initial)
    
    return render(request, 'cases/case_wizard_step2.html', {'form': form, 'step': 2})


@login_required
def case_create_step3(request):
    if 'case_step1' not in request.session or 'case_step2' not in request.session:
        return redirect('case_create_step1')
    
    temp_files = request.session.get('temp_evidence', [])
    form = EvidenceUploadForm()
    
    if request.method == 'POST':
        print(f"POST data: {request.POST}")
        print(f"FILES: {request.FILES}")
        
        # Handle file upload
        if request.FILES.get('file'):
            uploaded_file = request.FILES['file']
            print(f"Uploaded file: {uploaded_file.name}, size: {uploaded_file.size}")
            
            try:
                mime = magic.Magic(mime=True)
                file_content = uploaded_file.read()
                file_type = mime.from_buffer(file_content)
                uploaded_file.seek(0)
                
                from cases.file_security import FileSecurityScanner, sanitize_filename
                scan_results = FileSecurityScanner.scan_file(file_content, uploaded_file.name, file_type)
                if not scan_results['safe']:
                    threat_msg = '; '.join(scan_results['threats'])
                    messages.error(request, _('File rejected: security threats detected. تم رفض الملف: تم اكتشاف تهديدات أمنية.') + f' ({threat_msg})')
                else:
                    safe_name = sanitize_filename(uploaded_file.name)
                    temp_files.append({
                        'name': safe_name,
                        'size': uploaded_file.size,
                        'type': file_type
                    })
                    request.session['temp_evidence'] = temp_files
                    request.session.modified = True
                    messages.success(request, _('File uploaded successfully! تم تحميل الملف بنجاح!'))
            except Exception as e:
                messages.error(request, _('Error processing file. Please try again. خطأ في معالجة الملف.'))
        else:
            messages.warning(request, _('Please select a file to upload. الرجاء اختيار ملف للتحميل.'))
    
    return render(request, 'cases/case_wizard_step3.html', {
        'form': form,
        'step': 3,
        'temp_files': temp_files
    })


@login_required
def case_create_step4(request):
    if 'case_step1' not in request.session or 'case_step2' not in request.session:
        return redirect('case_create_step1')
    
    step1_data = request.session.get('case_step1', {})
    step2_data = request.session.get('case_step2', {})
    
    if request.method == 'POST':
        consent = request.POST.get('consent')
        if not consent:
            messages.error(request, _('You must agree to the consent terms to submit your case.'))
        else:
            new_status = WorkflowState.objects.filter(name='New').first()
            if not new_status:
                new_status = WorkflowState.objects.create(name='New', name_ar='جديد', order=1)
            
            from datetime import date
            incident_date = step2_data.get('incident_date')
            if isinstance(incident_date, str):
                incident_date = date.fromisoformat(incident_date)
            
            case = Case.objects.create(
                claimant=request.user,
                status=new_status,
                full_name=step1_data.get('full_name'),
                national_id=step1_data.get('national_id'),
                mobile=step1_data.get('mobile'),
                email=step1_data.get('email'),
                city=step1_data.get('city'),
                claimant_role=step1_data.get('claimant_role'),
                healthcare_provider=step2_data.get('healthcare_provider'),
                incident_date=incident_date,
                harm_type=step2_data.get('harm_type'),
                chronology_summary=step2_data.get('chronology_summary'),
                requested_outcome=step2_data.get('requested_outcome'),
                narrative=step2_data.get('narrative'),
                consent_given=True,
                consent_date=timezone.now(),
                submitted_at=timezone.now()
            )
            
            CaseStatusHistory.objects.create(
                case=case,
                to_status=new_status,
                changed_by=request.user,
                notes=_('Case submitted')
            )
            
            AuditLog.objects.create(
                user=request.user,
                action='case_create',
                target_model='Case',
                target_id=case.id,
                details={'case_number': case.case_number},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            try:
                from cases.services.sla_service import SLAService
                SLAService.initialize_sla(case)
            except Exception as e:
                import logging
                logging.getLogger('sla').error(f"SLA init error for case {case.case_number}: {e}")
            
            for key in ['case_step1', 'case_step2', 'temp_evidence']:
                if key in request.session:
                    del request.session[key]
            
            return redirect('case_submission_success', case_number=case.case_number)
    
    return render(request, 'cases/case_wizard_step4.html', {
        'step': 4,
        'step1_data': step1_data,
        'step2_data': step2_data
    })


@login_required
def case_submission_success(request, case_number):
    case = get_object_or_404(Case, case_number=case_number, claimant=request.user)
    return render(request, 'cases/case_submission_success.html', {'case': case})


@login_required
def case_detail_view(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    user = request.user
    
    can_view = (
        user.is_admin
        or case.claimant == user
        or case.arbitrator == user
        or case.assigned_lawyer == user
        or case.assigned_expert == user
    )
    if not can_view:
        return HttpResponseForbidden(_('You do not have permission to view this case.'))
    
    evidence = case.evidence.all()
    status_history = case.status_history.all()
    notes = case.notes.filter(is_internal=False) if user.is_regular_user else case.notes.all()
    case_messages = case.messages.all()[:10]
    
    can_add_note = user.is_arbitrator or user.is_admin
    can_change_status = user.is_arbitrator or user.is_admin
    can_assign = user.is_admin
    can_manage_sla = user.is_admin or user.is_arbitrator
    
    available_transitions = []
    if case.status and can_change_status:
        transitions = WorkflowTransition.objects.filter(from_state=case.status)
        for t in transitions:
            if user.role in t.allowed_roles or user.is_admin:
                available_transitions.append(t.to_state)
    
    from cases.services.sla_service import SLAService
    from cases.models_sla import CaseSLA
    sla_time_remaining = SLAService.get_time_remaining(case)
    current_sla = CaseSLA.objects.filter(
        case=case, sla_status__in=['active', 'warning', 'paused', 'breached']
    ).first()
    
    return render(request, 'cases/case_detail.html', {
        'case': case,
        'evidence': evidence,
        'status_history': status_history,
        'notes': notes,
        'messages': case_messages,
        'can_add_note': can_add_note,
        'can_change_status': can_change_status,
        'can_assign': can_assign,
        'can_manage_sla': can_manage_sla,
        'available_transitions': available_transitions,
        'sla_time_remaining': sla_time_remaining,
        'current_sla': current_sla,
    })


@login_required
def case_upload_evidence(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    
    is_case_participant = (
        request.user.is_admin or
        case.claimant == request.user or
        case.arbitrator == request.user or
        (request.user.is_lawyer and case.claimant == request.user) or
        (request.user.is_expert and hasattr(case, 'assigned_expert') and case.assigned_expert == request.user)
    )
    if not is_case_participant:
        return HttpResponseForbidden()
    
    is_expert_report = request.POST.get('is_expert_report', 'false') == 'true'
    if is_expert_report:
        is_valid, error = ExpertOnlyRestriction.validate_expert_report_upload(request.user, case)
        if not is_valid:
            messages.error(request, error)
            return redirect('case_detail', case_number=case_number)
    
    if request.method == 'POST' and request.FILES.get('file'):
        start_time = time.time()
        uploaded_file = request.FILES['file']
        
        mime = magic.Magic(mime=True)
        file_content = uploaded_file.read()
        file_type = mime.from_buffer(file_content)
        uploaded_file.seek(0)
        
        from cases.file_security import FileSecurityScanner, sanitize_filename
        scan_results = FileSecurityScanner.scan_file(file_content, uploaded_file.name, file_type)
        if not scan_results['safe']:
            AuditLog.objects.create(
                user=request.user,
                action='file_upload_blocked',
                target_model='Evidence',
                target_id=0,
                details={
                    'filename': uploaded_file.name,
                    'case': case_number,
                    'threats': scan_results['threats'],
                    'mime_type': file_type,
                    'antivirus': scan_results['scan_details'].get('antivirus', 'n/a'),
                },
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            threat_msg = '; '.join(scan_results['threats'])
            messages.error(request, _('File rejected: security threats detected. تم رفض الملف: تم اكتشاف تهديدات أمنية.') + f' ({threat_msg})')
            return redirect('case_detail', case_number=case_number)
        
        uploaded_file.name = sanitize_filename(uploaded_file.name)
        checksum = scan_results['scan_details']['sha256']
        
        evidence_type = 'pdf' if file_type == 'application/pdf' else 'image'
        
        evidence = Evidence.objects.create(
            case=case,
            file=uploaded_file,
            original_filename=uploaded_file.name,
            file_type=evidence_type,
            file_size=uploaded_file.size,
            mime_type=file_type,
            checksum=checksum,
            uploaded_by=request.user,
            upload_time_ms=int((time.time() - start_time) * 1000)
        )
        
        if evidence_type == 'image':
            evidence.generate_thumbnail()
            evidence.save()
        
        if evidence_type == 'pdf':
            try:
                from PyPDF2 import PdfReader
                uploaded_file.seek(0)
                reader = PdfReader(uploaded_file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() or ""
                evidence.extracted_text = text
                evidence.save()
            except Exception:
                pass
        
        if is_expert_report:
            try:
                case.set_expert_report(evidence, request.user)
                case.save()
            except PermissionError as e:
                evidence.delete()
                messages.error(request, str(e))
                return redirect('case_detail', case_number=case_number)
            
            AuditLog.objects.create(
                user=request.user,
                action='expert_report_uploaded',
                target_model='Evidence',
                target_id=evidence.id,
                details={'filename': uploaded_file.name, 'case': case_number, 'is_expert_report': True},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            messages.success(request, _('Expert report uploaded successfully.'))
        else:
            AuditLog.objects.create(
                user=request.user,
                action='document_upload',
                target_model='Evidence',
                target_id=evidence.id,
                details={'filename': uploaded_file.name, 'case': case_number},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            messages.success(request, _('Evidence uploaded successfully.'))
    
    return redirect('case_detail', case_number=case_number)


@arbitrator_required
def case_add_note(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    
    if not (request.user.is_admin or case.arbitrator == request.user):
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        form = CaseNoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.case = case
            note.author = request.user
            note.save()
            messages.success(request, _('Note added successfully.'))
    
    return redirect('case_detail', case_number=case_number)


@arbitrator_required
def case_change_status(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    
    if not (request.user.is_admin or case.arbitrator == request.user):
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        new_status_id = request.POST.get('status')
        if new_status_id:
            new_status = get_object_or_404(WorkflowState, id=new_status_id)
            old_status = case.status
            
            if not request.user.is_admin:
                transition = WorkflowTransition.objects.filter(
                    from_state=old_status,
                    to_state=new_status
                ).first()
                
                if not transition:
                    messages.error(request, _('This status transition is not allowed.'))
                    return redirect('case_detail', case_number=case_number)
                
                if transition.allowed_roles and request.user.role not in transition.allowed_roles:
                    messages.error(request, _('You do not have permission to make this status change.'))
                    return redirect('case_detail', case_number=case_number)
            
            case.status = new_status
            if new_status.name == 'Closed':
                case.closed_at = timezone.now()
            case.save()
            
            CaseStatusHistory.objects.create(
                case=case,
                from_status=old_status,
                to_status=new_status,
                changed_by=request.user
            )
            
            AuditLog.objects.create(
                user=request.user,
                action='case_status',
                target_model='Case',
                target_id=case.id,
                details={'from': old_status.name if old_status else None, 'to': new_status.name},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            try:
                from cases.services.sla_service import SLAService
                SLAService.transition_sla(
                    case, new_status.name, request.user,
                    get_client_ip(request), request.META.get('HTTP_USER_AGENT', '')
                )
            except Exception as e:
                import logging
                logging.getLogger('sla').error(f"SLA transition error: {e}")
            
            Notification.objects.create(
                user=case.claimant,
                notification_type='status_change',
                title=_('Case Status Updated'),
                message=_('Your case %(case)s status has been updated to %(status)s') % {
                    'case': case.case_number,
                    'status': new_status.name
                },
                link=f'/cases/{case.case_number}/'
            )
            
            messages.success(request, _('Case status updated successfully.'))
    
    return redirect('case_detail', case_number=case_number)


@admin_required
def case_assign(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    
    if request.method == 'POST':
        form = CaseAssignForm(request.POST)
        if form.is_valid():
            arbitrator = form.cleaned_data['arbitrator']
            case.arbitrator = arbitrator
            
            assigned_status = WorkflowState.objects.filter(name='Assigned').first()
            if assigned_status and case.status.name == 'New':
                old_status = case.status
                case.status = assigned_status
                CaseStatusHistory.objects.create(
                    case=case,
                    from_status=old_status,
                    to_status=assigned_status,
                    changed_by=request.user,
                    notes=_('Case assigned to arbitrator')
                )
            
            case.save()
            
            AuditLog.objects.create(
                user=request.user,
                action='case_assign',
                target_model='Case',
                target_id=case.id,
                details={'arbitrator': arbitrator.email},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            Notification.objects.create(
                user=arbitrator,
                notification_type='assignment',
                title=_('New Case Assigned'),
                message=_('Case %(case)s has been assigned to you') % {'case': case.case_number},
                link=f'/cases/{case.case_number}/'
            )
            
            messages.success(request, _('Case assigned successfully.'))
            return redirect('case_detail', case_number=case_number)
    else:
        form = CaseAssignForm(initial={'arbitrator': case.arbitrator})
    
    arbitrators = User.objects.filter(role='arbitrator', is_active=True)
    return render(request, 'cases/case_assign.html', {
        'case': case,
        'form': form,
        'arbitrators': arbitrators
    })


@arbitrator_required
def case_draft_recommendation(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    
    if not (request.user.is_admin or case.arbitrator == request.user):
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        form = DraftRecommendationForm(request.POST, instance=case)
        if form.is_valid():
            form.save()
            
            draft_status = WorkflowState.objects.filter(name='Draft Recommendation').first()
            if draft_status and case.status.name != 'Draft Recommendation':
                old_status = case.status
                case.status = draft_status
                case.save()
                CaseStatusHistory.objects.create(
                    case=case,
                    from_status=old_status,
                    to_status=draft_status,
                    changed_by=request.user
                )
            
            messages.success(request, _('Draft recommendation saved.'))
            return redirect('case_detail', case_number=case_number)
    else:
        form = DraftRecommendationForm(instance=case)
    
    return render(request, 'cases/case_draft_recommendation.html', {
        'case': case,
        'form': form
    })


@admin_required
def workflow_management(request):
    states = WorkflowState.objects.all()
    transitions = WorkflowTransition.objects.all()
    return render(request, 'cases/workflow_management.html', {
        'states': states,
        'transitions': transitions
    })


@admin_required
def sla_dashboard(request):
    from cases.services.sla_service import SLAService
    from cases.models_sla import CaseSLA

    metrics = SLAService.get_sla_metrics()

    active_slas = CaseSLA.objects.filter(
        sla_status__in=['active', 'warning', 'breached', 'paused']
    ).select_related('case', 'case__status').order_by('deadline')

    avg_completion_display = None
    if metrics.get('avg_completion_seconds'):
        avg_seconds = metrics['avg_completion_seconds']
        hours = int(avg_seconds // 3600)
        minutes = int((avg_seconds % 3600) // 60)
        if hours > 24:
            days = hours // 24
            remaining_hours = hours % 24
            avg_completion_display = f"{days}d {remaining_hours}h {minutes}m"
        else:
            avg_completion_display = f"{hours}h {minutes}m"

    return render(request, 'cases/sla_dashboard.html', {
        'metrics': metrics,
        'active_slas': active_slas,
        'avg_completion_display': avg_completion_display,
    })


@login_required
def sla_pause(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)

    if not (request.user.is_admin or (request.user.is_arbitrator and case.arbitrator == request.user)):
        return HttpResponseForbidden()

    if request.method == 'POST':
        reason = request.POST.get('pause_reason', '').strip()
        if not reason:
            messages.error(request, _('A reason is required to pause the SLA.'))
            return redirect('case_detail', case_number=case_number)

        from cases.services.sla_service import SLAService
        success, msg = SLAService.pause_sla(
            case, reason, request.user,
            get_client_ip(request), request.META.get('HTTP_USER_AGENT', '')
        )
        if success:
            messages.success(request, msg)
        else:
            messages.error(request, msg)

    return redirect('case_detail', case_number=case_number)


@login_required
def sla_resume(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)

    if not (request.user.is_admin or (request.user.is_arbitrator and case.arbitrator == request.user)):
        return HttpResponseForbidden()

    if request.method == 'POST':
        from cases.services.sla_service import SLAService
        success, msg = SLAService.resume_sla(
            case, request.user,
            get_client_ip(request), request.META.get('HTTP_USER_AGENT', '')
        )
        if success:
            messages.success(request, msg)
        else:
            messages.error(request, msg)

    return redirect('case_detail', case_number=case_number)


@login_required
def sla_override(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)

    if not request.user.is_admin:
        return HttpResponseForbidden()

    if request.method == 'POST':
        reason = request.POST.get('override_reason', '').strip()
        new_deadline_str = request.POST.get('new_deadline', '').strip()

        if not reason or not new_deadline_str:
            messages.error(request, _('Both a new deadline and a reason are required.'))
            return redirect('case_detail', case_number=case_number)

        try:
            from datetime import datetime as dt
            naive = dt.fromisoformat(new_deadline_str)
            if timezone.is_naive(naive):
                new_deadline = timezone.make_aware(naive)
            else:
                new_deadline = naive
        except (ValueError, TypeError):
            messages.error(request, _('Invalid deadline format.'))
            return redirect('case_detail', case_number=case_number)

        from cases.services.sla_service import SLAService
        success, msg = SLAService.override_deadline(
            case, new_deadline, reason, request.user,
            get_client_ip(request), request.META.get('HTTP_USER_AGENT', '')
        )
        if success:
            messages.success(request, msg)
        else:
            messages.error(request, msg)

    return redirect('case_detail', case_number=case_number)

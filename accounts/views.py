from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _, activate
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import User, AuditLog, DeletionRequest
from .forms import UserRegistrationForm, UserProfileForm, DeletionRequestForm
from .decorators import admin_required
from cases.models import Case
from messaging.models import Notification


def home_view(request):
    return render(request, 'home.html')


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    error_message = None

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if not identifier or not password:
            error_message = _('Please enter your email/ID and password.')
        else:
            user = None
            try:
                user = User.objects.get(email=identifier)
            except User.DoesNotExist:
                try:
                    user = User.objects.filter(national_id=identifier).first()
                except Exception:
                    pass

            if user is None:
                error_message = _('User does not exist.')
            elif not user.is_active:
                error_message = _('This account has been deactivated. Please contact the administrator.')
            elif not user.check_password(password):
                error_message = _('Incorrect username or password.')
            else:
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                AuditLog.objects.create(
                    user=user,
                    action='login',
                    details='Login via email/ID',
                    ip_address=request.META.get('REMOTE_ADDR', ''),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                )
                next_url = request.GET.get('next') or request.POST.get('next', '')
                if not next_url or not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
                    next_url = 'dashboard'
                return redirect(next_url)

    return render(request, 'accounts/login.html', {'error_message': error_message})


def feature_security_view(request):
    return render(request, 'features/security.html')


def feature_ai_analysis_view(request):
    return render(request, 'features/ai_analysis.html')


def feature_bilingual_view(request):
    return render(request, 'features/bilingual.html')


def saudi_healthcare_view(request):
    return render(request, 'features/saudi_healthcare.html')


def set_language(request, lang):
    if lang in ['en', 'ar']:
        activate(lang)
        response = redirect(request.META.get('HTTP_REFERER', '/'))
        response.set_cookie('django_language', lang, max_age=365*24*60*60)
        if request.user.is_authenticated:
            request.user.preferred_language = lang
            request.user.save(update_fields=['preferred_language'])
    else:
        response = redirect('/')
    return response


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            AuditLog.objects.create(
                user=user,
                action='login',
                details={'method': 'registration'},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            messages.success(request, _('Registration successful! Welcome to SehaTahkim.'))
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def dashboard_view(request):
    user = request.user
    context = {'user': user}

    if user.is_system_admin or user.is_admin:
        context['total_cases'] = Case.objects.count()
        context['new_cases'] = Case.objects.filter(status__name__in=['con_draft', 'arb_draft']).count()
        context['active_cases'] = Case.objects.exclude(status__name__in=['con_closed', 'arb_closed']).count()
        context['total_users'] = User.objects.count()
        context['total_arbitrators'] = User.objects.filter(role='arbitrator').count()
        context['total_lawyers'] = User.objects.filter(role='lawyer').count()
        context['total_experts'] = User.objects.filter(role='expert').count()
        context['pending_deletions'] = DeletionRequest.objects.filter(status='pending').count()
        context['recent_logs'] = AuditLog.objects.all().select_related('user')[:10]
        context['recent_cases'] = Case.objects.order_by('-submitted_at')[:5]

        context['sla_breached'] = Case.objects.filter(sla_status='breached').exclude(status__name__in=['con_closed', 'arb_closed']).count()
        context['sla_warning'] = Case.objects.filter(sla_status='warning').exclude(status__name__in=['con_closed', 'arb_closed']).count()
        try:
            from cases.services.sla_service import SLAService
            metrics = SLAService.get_sla_metrics()
            context['sla_compliance'] = metrics.get('compliance_rate', 0)
        except Exception:
            context['sla_compliance'] = 0

        return render(request, 'accounts/admin_dashboard.html', context)

    elif user.is_arbitrator:
        context['assigned_cases'] = Case.objects.filter(arbitrator=user).exclude(status__name__in=['con_closed', 'arb_closed'])
        context['case_count'] = context['assigned_cases'].count()
        context['pending_hearings'] = Case.objects.filter(arbitrator=user, status__name__in=['arb_hearing_schedule', 'arb_hearing']).count()
        context['pending_awards'] = Case.objects.filter(arbitrator=user, status__name__in=['arb_award_draft', 'arb_award_signature']).count()
        context['notifications'] = Notification.objects.filter(user=user, is_read=False)[:5]
        return render(request, 'accounts/arbitrator_dashboard.html', context)

    elif user.is_lawyer:
        from django.db.models import Q
        context['my_cases'] = Case.objects.filter(Q(claimant=user) | Q(assigned_lawyer=user)).distinct()
        context['case_count'] = context['my_cases'].count()
        context['cases_needing_review'] = Case.objects.filter(status__name='con_lawyer_review').count()
        context['notifications'] = Notification.objects.filter(user=user, is_read=False)[:5]
        return render(request, 'accounts/lawyer_dashboard.html', context)

    elif user.is_expert:
        context['assigned_cases'] = Case.objects.filter(assigned_expert=user).exclude(status__name__in=['con_closed', 'arb_closed'])
        context['case_count'] = context['assigned_cases'].count()
        context['pending_reports'] = Case.objects.filter(assigned_expert=user, status__name__in=['arb_expert_appoint', 'arb_expert_report']).count()
        context['notifications'] = Notification.objects.filter(user=user, is_read=False)[:5]
        return render(request, 'accounts/expert_dashboard.html', context)

    else:
        context['my_cases'] = Case.objects.filter(claimant=user)
        context['case_count'] = context['my_cases'].count()
        context['active_cases'] = context['my_cases'].exclude(status__name__in=['con_closed', 'arb_closed']).count()
        context['notifications'] = Notification.objects.filter(user=user, is_read=False)[:5]
        return render(request, 'accounts/client_dashboard.html', context)


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, _('Profile updated successfully.'))
            return redirect('profile')
    else:
        form = UserProfileForm(instance=request.user)
    
    return render(request, 'accounts/profile.html', {'form': form})


@login_required
def delete_account_request(request):
    if request.method == 'POST':
        form = DeletionRequestForm(request.POST)
        if form.is_valid():
            deletion_request = form.save(commit=False)
            deletion_request.user = request.user
            deletion_request.save()
            
            AuditLog.objects.create(
                user=request.user,
                action='deletion_request',
                target_model='DeletionRequest',
                target_id=deletion_request.id,
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            messages.success(request, _('Your deletion request has been submitted for review.'))
            return redirect('dashboard')
    else:
        form = DeletionRequestForm()
    
    return render(request, 'accounts/delete_account.html', {'form': form})


@admin_required
def user_list_view(request):
    users = User.objects.all().order_by('-created_at')
    return render(request, 'accounts/user_list.html', {'users': users})


@admin_required
def user_edit_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    old_role = user.role
    
    if request.method == 'POST':
        new_role = request.POST.get('role')
        if new_role in ['user', 'arbitrator', 'admin']:
            user.role = new_role
            user.save()
            
            if old_role != new_role:
                AuditLog.objects.create(
                    user=request.user,
                    action='role_change',
                    target_model='User',
                    target_id=user.id,
                    details={'old_role': old_role, 'new_role': new_role},
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
            
            messages.success(request, _('User role updated successfully.'))
            return redirect('user_list')
    
    return render(request, 'accounts/user_edit.html', {'edit_user': user})


@admin_required
def audit_log_view(request):
    logs = AuditLog.objects.all().select_related('user')[:200]
    return render(request, 'accounts/audit_log.html', {'logs': logs})


@admin_required
def deletion_requests_view(request):
    requests_list = DeletionRequest.objects.all().select_related('user', 'reviewed_by')
    return render(request, 'accounts/deletion_requests.html', {'requests': requests_list})


@admin_required
def process_deletion_request(request, request_id):
    deletion_request = get_object_or_404(DeletionRequest, id=request_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action in ['approve', 'reject']:
            deletion_request.status = 'approved' if action == 'approve' else 'rejected'
            deletion_request.reviewed_by = request.user
            deletion_request.reviewed_at = timezone.now()
            deletion_request.save()
            
            if action == 'approve':
                deletion_request.user.is_active = False
                deletion_request.user.save()
                deletion_request.status = 'completed'
                deletion_request.save()
            
            messages.success(request, _('Deletion request processed.'))
            return redirect('deletion_requests')
    
    return render(request, 'accounts/process_deletion.html', {'deletion_request': deletion_request})


def privacy_policy_view(request):
    return render(request, 'accounts/privacy_policy.html')


def terms_view(request):
    return render(request, 'accounts/terms.html')


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


@admin_required
def data_retention_settings(request):
    from .models import SystemSettings
    
    retention_days = 365
    auto_purge_enabled = False
    
    try:
        retention_setting = SystemSettings.objects.get(key='data_retention_days')
        retention_days = int(retention_setting.value)
    except (SystemSettings.DoesNotExist, ValueError):
        pass
    
    try:
        purge_setting = SystemSettings.objects.get(key='auto_purge_enabled')
        auto_purge_enabled = purge_setting.value.lower() == 'true'
    except SystemSettings.DoesNotExist:
        pass
    
    if request.method == 'POST':
        new_retention_days = request.POST.get('retention_days', 365)
        new_auto_purge = request.POST.get('auto_purge', 'off') == 'on'
        
        SystemSettings.objects.update_or_create(
            key='data_retention_days',
            defaults={
                'value': str(new_retention_days),
                'description': 'Number of days to retain closed case data',
                'updated_by': request.user
            }
        )
        
        SystemSettings.objects.update_or_create(
            key='auto_purge_enabled',
            defaults={
                'value': str(new_auto_purge).lower(),
                'description': 'Whether to automatically purge expired data',
                'updated_by': request.user
            }
        )
        
        AuditLog.objects.create(
            user=request.user,
            action='admin_action',
            target_model='SystemSettings',
            details={
                'action': 'data_retention_update',
                'retention_days': new_retention_days,
                'auto_purge': new_auto_purge
            },
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        messages.success(request, _('Data retention settings updated successfully.'))
        return redirect('data_retention_settings')
    
    expired_cases = []
    if auto_purge_enabled:
        from datetime import timedelta
        cutoff_date = timezone.now() - timedelta(days=retention_days)
        expired_cases = Case.objects.filter(
            status__name='Closed',
            closed_at__lt=cutoff_date
        )
    
    return render(request, 'accounts/data_retention_settings.html', {
        'retention_days': retention_days,
        'auto_purge_enabled': auto_purge_enabled,
        'expired_cases': expired_cases
    })


@admin_required
def purge_expired_data(request):
    if request.method == 'POST':
        from .models import SystemSettings
        from datetime import timedelta
        
        try:
            retention_setting = SystemSettings.objects.get(key='data_retention_days')
            retention_days = int(retention_setting.value)
        except (SystemSettings.DoesNotExist, ValueError):
            retention_days = 365
        
        cutoff_date = timezone.now() - timedelta(days=retention_days)
        expired_cases = Case.objects.filter(
            status__name='Closed',
            closed_at__lt=cutoff_date
        )
        
        count = expired_cases.count()
        
        for case in expired_cases:
            case.evidence.all().delete()
        
        expired_cases.delete()
        
        AuditLog.objects.create(
            user=request.user,
            action='admin_action',
            target_model='Case',
            details={
                'action': 'data_purge',
                'cases_deleted': count,
                'retention_days': retention_days
            },
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        messages.success(request, _('%(count)d expired cases have been purged.') % {'count': count})
    
    return redirect('data_retention_settings')

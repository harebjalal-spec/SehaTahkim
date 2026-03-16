import logging
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from cases.file_security import FileSecurityScanner

from .forms import ContactRequestForm, JoinUsApplicationForm
from .models import ContactRequest, JoinUsApplication

logger = logging.getLogger(__name__)


@require_POST
def contact_submit(request):
    form = ContactRequestForm(request.POST)
    if form.is_valid():
        contact = form.save(commit=False)
        if request.user.is_authenticated:
            contact.submitted_by = request.user
            if not contact.email:
                contact.email = request.user.email
        contact.save()

        email_sent = False
        try:
            subject = f"New Contact Request from SehaTahkim - {contact.name}"
            body_lines = [
                f"Full Name: {contact.name}",
                f"Case Reference: {contact.case_reference or 'N/A'}",
                f"Phone: {contact.phone}",
                f"Email: {contact.email or 'N/A'}",
                f"Preferred Contact: {contact.get_preferred_contact_display() or 'N/A'}",
                f"",
                f"Message:",
                f"{contact.message}",
                f"",
                f"--- Metadata ---",
                f"Submitted: {timezone.now():%Y-%m-%d %H:%M:%S %Z}",
            ]
            if contact.submitted_by:
                body_lines.append(f"User ID: {contact.submitted_by.id}")
                body_lines.append(f"User Email: {contact.submitted_by.email}")
                body_lines.append(f"Username: {contact.submitted_by.full_name or contact.submitted_by.email}")

            send_mail(
                subject=subject,
                message="\n".join(body_lines),
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@sehatakim.local'),
                recipient_list=[getattr(settings, 'SUPPORT_EMAIL', 'support@sehatakim.local')],
                fail_silently=False,
            )
            email_sent = True
        except Exception as e:
            logger.warning(f"Contact email failed: {e}")

        if email_sent:
            return JsonResponse({
                'success': True,
                'message': str(_('Your message has been submitted successfully. We will contact you soon.'))
            })
        else:
            return JsonResponse({
                'success': True,
                'message': str(_('Your message has been saved. Our team will review it shortly.'))
            })
    else:
        errors = {}
        for field, errs in form.errors.items():
            errors[field] = [str(e) for e in errs]
        return JsonResponse({'success': False, 'errors': errors}, status=400)


def join_us_page(request):
    from django.utils.translation import get_language
    is_rtl = get_language() == 'ar'
    return render(request, 'support/join_us.html', {'is_rtl': is_rtl})


def join_us_apply(request, role):
    from django.utils.translation import get_language
    valid_roles = dict(JoinUsApplication.ROLE_CHOICES)
    if role not in valid_roles:
        return redirect('join_us')

    is_rtl = get_language() == 'ar'

    if request.method == 'POST':
        form = JoinUsApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            application.application_role = role
            if request.user.is_authenticated:
                application.submitted_by = request.user

            for field_name in ['cv_file', 'supporting_document']:
                uploaded = request.FILES.get(field_name)
                if uploaded:
                    import mimetypes
                    file_content = uploaded.read()
                    mime_type = getattr(uploaded, 'content_type', None) or mimetypes.guess_type(uploaded.name)[0] or 'application/octet-stream'
                    scan_result = FileSecurityScanner.scan_file(file_content, uploaded.name, mime_type)
                    uploaded.seek(0)
                    if not scan_result['safe']:
                        threats = scan_result.get('threats', [])
                        reason = threats[0] if threats else str(_('File rejected for security reasons.'))
                        form.add_error(field_name, reason)
                        return render(request, 'support/join_us_form.html', {
                            'form': form, 'role': role,
                            'role_label': valid_roles[role],
                            'is_rtl': is_rtl,
                        })

            application.save()

            try:
                role_label = valid_roles.get(role, role)
                subject = f"New Join Us Application - {role_label}"
                body_lines = [
                    f"Full Name: {application.full_name}",
                    f"Email: {application.email}",
                    f"Phone: {application.phone}",
                    f"Nationality: {application.nationality}",
                    f"Country: {application.country}",
                    f"Professional Title: {application.professional_title}",
                    f"Application Role: {role_label}",
                    f"License Number: {application.license_number}",
                    f"Years of Experience: {application.years_of_experience}",
                    f"Specialization: {application.specialization}",
                    f"",
                    f"Professional Summary:",
                    f"{application.professional_summary}",
                    f"",
                    f"Notes: {application.notes or 'N/A'}",
                    f"CV Uploaded: {'Yes' if application.cv_file else 'No'}",
                    f"Supporting Doc: {'Yes' if application.supporting_document else 'No'}",
                    f"",
                    f"Submitted: {timezone.now():%Y-%m-%d %H:%M:%S %Z}",
                ]
                if application.submitted_by:
                    body_lines.append(f"Logged-in User: {application.submitted_by.email}")

                send_mail(
                    subject=subject,
                    message="\n".join(body_lines),
                    from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@sehatakim.local'),
                    recipient_list=[getattr(settings, 'SUPPORT_EMAIL', 'support@sehatakim.local')],
                    fail_silently=False,
                )
            except Exception as e:
                logger.warning(f"Join Us email failed: {e}")

            return render(request, 'support/join_us_success.html', {
                'application': application,
                'role_label': valid_roles[role],
                'is_rtl': is_rtl,
            })
    else:
        initial = {'application_role': role}
        if request.user.is_authenticated:
            initial['full_name'] = getattr(request.user, 'full_name', '')
            initial['email'] = request.user.email
        form = JoinUsApplicationForm(initial=initial)

    return render(request, 'support/join_us_form.html', {
        'form': form, 'role': role,
        'role_label': valid_roles[role],
        'is_rtl': is_rtl,
    })

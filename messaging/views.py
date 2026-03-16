from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.http import HttpResponseForbidden
from accounts.models import AuditLog
from accounts.views import get_client_ip
from cases.models import Case
from .models import Message, MessageAttachment, Notification
from .forms import MessageForm


@login_required
def inbox_view(request):
    user = request.user
    if user.is_admin:
        user_cases = Case.objects.all()
    elif user.is_arbitrator:
        user_cases = Case.objects.filter(arbitrator=user)
    else:
        user_cases = Case.objects.filter(claimant=user)
    
    cases_with_messages = []
    for case in user_cases:
        unread_count = Message.objects.filter(case=case, recipient=user, is_read=False).count()
        last_message = case.messages.last()
        cases_with_messages.append({
            'case': case,
            'unread_count': unread_count,
            'last_message': last_message
        })
    
    return render(request, 'messaging/inbox.html', {
        'cases_with_messages': cases_with_messages
    })


@login_required
def message_list(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    user = request.user
    
    if not (user.is_admin or case.claimant == user or case.arbitrator == user):
        return HttpResponseForbidden()
    
    case_messages = case.messages.all()
    
    unread = case_messages.filter(recipient=user, is_read=False)
    unread.update(is_read=True, read_at=timezone.now())
    
    return render(request, 'messaging/message_list.html', {
        'case': case,
        'messages_list': case_messages
    })


@login_required
def send_message(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    user = request.user
    
    if not (user.is_admin or case.claimant == user or case.arbitrator == user):
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        form = MessageForm(request.POST, request.FILES)
        if form.is_valid():
            if user.is_regular_user:
                recipient = case.arbitrator
                msg_type = 'user_to_arbitrator'
            else:
                recipient = case.claimant
                msg_type = 'arbitrator_to_user' if not form.cleaned_data.get('is_info_request') else 'info_request'
            
            message = Message.objects.create(
                case=case,
                sender=user,
                recipient=recipient,
                message_type=msg_type,
                subject=form.cleaned_data.get('subject', ''),
                content=form.cleaned_data['content']
            )
            
            if request.FILES.get('attachment'):
                attachment_file = request.FILES['attachment']
                
                import magic as magic_lib
                from cases.file_security import FileSecurityScanner, sanitize_filename
                file_content = attachment_file.read()
                mime = magic_lib.Magic(mime=True)
                file_type = mime.from_buffer(file_content)
                attachment_file.seek(0)
                
                scan_results = FileSecurityScanner.scan_file(file_content, attachment_file.name, file_type)
                if not scan_results['safe']:
                    AuditLog.objects.create(
                        user=user,
                        action='file_upload_blocked',
                        target_model='MessageAttachment',
                        target_id=0,
                        details={
                            'filename': attachment_file.name,
                            'case': case_number,
                            'threats': scan_results['threats'],
                            'source': 'messaging',
                        },
                        ip_address=get_client_ip(request),
                        user_agent=request.META.get('HTTP_USER_AGENT', '')
                    )
                    messages.error(request, _('Attachment rejected: security threats detected. تم رفض المرفق: تم اكتشاف تهديدات أمنية.'))
                else:
                    safe_name = sanitize_filename(attachment_file.name)
                    MessageAttachment.objects.create(
                        message=message,
                        file=attachment_file,
                        original_filename=safe_name,
                        file_size=attachment_file.size
                    )
            
            if recipient:
                Notification.objects.create(
                    user=recipient,
                    notification_type='new_message',
                    title=_('New Message'),
                    message=_('You have a new message for case %(case)s') % {'case': case.case_number},
                    link=f'/messaging/{case.case_number}/'
                )
            
            AuditLog.objects.create(
                user=user,
                action='message_sent',
                target_model='Message',
                target_id=message.id,
                details={'case': case.case_number},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            messages.success(request, _('Message sent successfully.'))
            return redirect('message_list', case_number=case_number)
    else:
        form = MessageForm()
    
    return render(request, 'messaging/send_message.html', {
        'case': case,
        'form': form
    })


@login_required
def notifications_view(request):
    user_notifications = Notification.objects.filter(user=request.user)
    unread_count = user_notifications.filter(is_read=False).count()
    
    return render(request, 'messaging/notifications.html', {
        'notifications': user_notifications[:50],
        'unread_count': unread_count
    })


@login_required
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    
    if notification.link:
        return redirect(notification.link)
    return redirect('notifications')


@login_required
def mark_all_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, _('All notifications marked as read.'))
    return redirect('notifications')

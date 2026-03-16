from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class Message(models.Model):
    MESSAGE_TYPES = [
        ('user_to_arbitrator', _('User to Arbitrator')),
        ('arbitrator_to_user', _('Arbitrator to User')),
        ('system', _('System Notification')),
        ('info_request', _('Information Request')),
    ]
    
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='sent_messages')
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='received_messages')
    message_type = models.CharField(max_length=30, choices=MESSAGE_TYPES)
    subject = models.CharField(max_length=255, blank=True)
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Message')
        verbose_name_plural = _('Messages')
    
    def __str__(self):
        return f"Message from {self.sender} - {self.case.case_number}"


def message_attachment_path(instance, filename):
    from cases.file_security import generate_secure_filename
    secure_name = generate_secure_filename(filename)
    return f"message_attachments/{instance.message.case.case_number}/{secure_name}"


class MessageAttachment(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to=message_attachment_path)
    original_filename = models.CharField(max_length=255)
    file_size = models.IntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('Message Attachment')
        verbose_name_plural = _('Message Attachments')
    
    def __str__(self):
        return self.original_filename


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('new_message', _('New Message')),
        ('case_update', _('Case Update')),
        ('status_change', _('Status Change')),
        ('assignment', _('Case Assignment')),
        ('info_request', _('Information Request')),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    link = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Notification')
        verbose_name_plural = _('Notifications')
    
    def __str__(self):
        return f"{self.title} - {self.user}"

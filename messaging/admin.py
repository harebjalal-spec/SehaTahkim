from django.contrib import admin
from .models import Message, MessageAttachment, Notification


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('case', 'sender', 'recipient', 'message_type', 'is_read', 'created_at')
    list_filter = ('message_type', 'is_read', 'created_at')
    search_fields = ('case__case_number', 'sender__email', 'recipient__email', 'subject')
    readonly_fields = ('created_at',)


@admin.register(MessageAttachment)
class MessageAttachmentAdmin(admin.ModelAdmin):
    list_display = ('original_filename', 'message', 'file_size', 'uploaded_at')
    readonly_fields = ('uploaded_at',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('user__email', 'title')

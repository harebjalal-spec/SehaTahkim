from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, AuditLog, SystemSettings, DeletionRequest


def deactivate_users(modeladmin, request, queryset):
    count = queryset.exclude(is_superuser=True).update(is_active=False)
    modeladmin.message_user(request, _('%(count)d user(s) deactivated.') % {'count': count})
deactivate_users.short_description = _('Deactivate selected users')


def reactivate_users(modeladmin, request, queryset):
    count = queryset.update(is_active=True)
    modeladmin.message_user(request, _('%(count)d user(s) reactivated.') % {'count': count})
reactivate_users.short_description = _('Reactivate selected users')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'full_name', 'role', 'is_active', 'is_staff', 'created_at')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('email', 'full_name', 'national_id', 'mobile')
    ordering = ('-created_at',)
    actions = [deactivate_users, reactivate_users]

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal Info'), {'fields': ('full_name', 'national_id', 'mobile', 'city')}),
        (_('Role & Permissions'), {'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Settings'), {'fields': ('preferred_language', 'consent_given', 'consent_date', 'google_linked')}),
        (_('Important Dates'), {'fields': ('last_login', 'created_at', 'updated_at')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'full_name', 'role', 'password1', 'password2'),
        }),
    )

    readonly_fields = ('created_at', 'updated_at')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'target_model', 'created_at', 'ip_address')
    list_filter = ('action', 'created_at')
    search_fields = ('user__email', 'target_model', 'ip_address')
    readonly_fields = ('user', 'action', 'target_model', 'target_id', 'details', 'ip_address', 'user_agent', 'created_at')
    ordering = ('-created_at',)


@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'updated_at')
    search_fields = ('key', 'description')


@admin.register(DeletionRequest)
class DeletionRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'status', 'created_at', 'reviewed_by', 'reviewed_at')
    list_filter = ('status',)
    search_fields = ('user__email',)

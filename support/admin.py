from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import ContactRequest, JoinUsApplication


@admin.register(ContactRequest)
class ContactRequestAdmin(admin.ModelAdmin):
    list_display = ['name', 'case_reference', 'phone', 'email', 'status', 'created_at', 'submitted_by']
    list_filter = ['status', 'preferred_contact', 'created_at']
    search_fields = ['name', 'case_reference', 'phone', 'email', 'message']
    readonly_fields = ['created_at', 'updated_at', 'submitted_by']
    list_editable = ['status']
    ordering = ['-created_at']
    fieldsets = (
        (_('Contact Information'), {
            'fields': ('name', 'phone', 'email', 'preferred_contact')
        }),
        (_('Request Details'), {
            'fields': ('case_reference', 'message')
        }),
        (_('Status & Admin'), {
            'fields': ('status', 'admin_notes', 'submitted_by', 'created_at', 'updated_at')
        }),
    )


@admin.register(JoinUsApplication)
class JoinUsApplicationAdmin(admin.ModelAdmin):
    list_display = [
        'full_name', 'application_role', 'email', 'phone',
        'license_number', 'review_status', 'created_at'
    ]
    list_filter = ['application_role', 'review_status', 'nationality', 'created_at']
    search_fields = [
        'full_name', 'email', 'phone', 'license_number',
        'specialization', 'professional_title'
    ]
    readonly_fields = ['created_at', 'updated_at', 'submitted_by']
    list_editable = ['review_status']
    ordering = ['-created_at']
    fieldsets = (
        (_('Personal Information'), {
            'fields': ('full_name', 'email', 'phone', 'nationality', 'country')
        }),
        (_('Professional Details'), {
            'fields': (
                'professional_title', 'application_role', 'license_number',
                'years_of_experience', 'specialization', 'professional_summary'
            )
        }),
        (_('Documents'), {
            'fields': ('cv_file', 'supporting_document')
        }),
        (_('Application'), {
            'fields': ('consent_accepted', 'notes', 'submitted_by')
        }),
        (_('Review'), {
            'fields': ('review_status', 'reviewer_notes', 'created_at', 'updated_at')
        }),
    )

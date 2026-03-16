from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.utils.html import format_html
from .models import Case, WorkflowState, WorkflowTransition, CaseStatusHistory, CaseNote, Evidence
from .models_sla import CaseSLA


@admin.register(WorkflowState)
class WorkflowStateAdmin(admin.ModelAdmin):
    list_display = ('name', 'name_ar', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    ordering = ('order',)


@admin.register(WorkflowTransition)
class WorkflowTransitionAdmin(admin.ModelAdmin):
    list_display = ('from_state', 'to_state', 'allowed_roles')
    list_filter = ('from_state', 'to_state')


@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ('case_number', 'full_name', 'status', 'sla_status_colored', 'current_sla_deadline', 'escalation_level', 'claimant', 'arbitrator', 'created_at')
    list_filter = ('status', 'sla_status', 'escalation_level', 'harm_type', 'city')
    search_fields = ('case_number', 'full_name', 'national_id', 'healthcare_provider')
    readonly_fields = ('case_number', 'created_at', 'updated_at', 'sla_status', 'current_sla_deadline', 'sla_breached_at', 'escalation_level')
    raw_id_fields = ('claimant', 'arbitrator')

    def sla_status_colored(self, obj):
        colors = {
            'active': '#28a745',
            'warning': '#fd7e14',
            'breached': '#dc3545',
            'completed': '#6c757d',
            'paused': '#17a2b8',
        }
        color = colors.get(obj.sla_status, '#6c757d')
        label = obj.get_sla_status_display() if obj.sla_status else '-'
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, label)
    sla_status_colored.short_description = _('SLA Status')
    sla_status_colored.admin_order_field = 'sla_status'


@admin.register(CaseSLA)
class CaseSLAAdmin(admin.ModelAdmin):
    list_display = ('case_link', 'stage', 'sla_status_colored', 'deadline', 'escalation_level', 'time_remaining_display')
    list_filter = ('sla_status', 'stage', 'escalation_level')
    search_fields = ('case__case_number',)
    readonly_fields = ('case', 'started_at', 'completed_at', 'breached_at', 'created_at', 'updated_at')
    raw_id_fields = ('overridden_by',)

    def case_link(self, obj):
        return format_html('<a href="/admin/cases/case/{}/change/">{}</a>', obj.case.id, obj.case.case_number)
    case_link.short_description = _('Case')

    def sla_status_colored(self, obj):
        colors = {
            'active': '#28a745',
            'warning': '#fd7e14',
            'breached': '#dc3545',
            'completed': '#6c757d',
            'paused': '#17a2b8',
        }
        color = colors.get(obj.sla_status, '#6c757d')
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, obj.get_sla_status_display())
    sla_status_colored.short_description = _('SLA Status')
    sla_status_colored.admin_order_field = 'sla_status'

    def time_remaining_display(self, obj):
        if obj.sla_status in ('completed', 'paused'):
            return '-'
        remaining = obj.time_remaining
        if remaining.total_seconds() <= 0:
            overdue = obj.time_overdue
            hours = int(overdue.total_seconds() // 3600)
            minutes = int((overdue.total_seconds() % 3600) // 60)
            return format_html('<span style="color: #dc3545; font-weight: bold;">Overdue {}h {}m</span>', hours, minutes)
        hours = int(remaining.total_seconds() // 3600)
        minutes = int((remaining.total_seconds() % 3600) // 60)
        if hours < 6:
            return format_html('<span style="color: #fd7e14;">{}h {}m</span>', hours, minutes)
        return f"{hours}h {minutes}m"
    time_remaining_display.short_description = _('Time Remaining')


@admin.register(CaseStatusHistory)
class CaseStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('case', 'from_status', 'to_status', 'changed_by', 'created_at')
    list_filter = ('to_status', 'created_at')
    readonly_fields = ('case', 'from_status', 'to_status', 'changed_by', 'notes', 'created_at')


@admin.register(CaseNote)
class CaseNoteAdmin(admin.ModelAdmin):
    list_display = ('case', 'author', 'is_internal', 'created_at')
    list_filter = ('is_internal', 'created_at')


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = ('original_filename', 'case', 'file_type', 'file_size', 'uploaded_at')
    list_filter = ('file_type', 'uploaded_at')
    search_fields = ('original_filename', 'case__case_number')
    readonly_fields = ('checksum', 'uploaded_at')

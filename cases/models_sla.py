from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
import datetime


class CaseSLA(models.Model):
    SLA_STAGE_CHOICES = [
        ('initial_review', _('Initial Review')),
        ('document_review', _('Document Review')),
        ('opponent_response', _('Opponent Response')),
        ('preliminary_decision', _('Preliminary Decision')),
        ('final_resolution', _('Final Resolution')),
    ]

    SLA_STATUS_CHOICES = [
        ('active', _('Active')),
        ('warning', _('Warning')),
        ('breached', _('Breached')),
        ('completed', _('Completed')),
        ('paused', _('Paused')),
    ]

    SLA_PRIORITY_CHOICES = [
        ('low', _('Low')),
        ('medium', _('Medium')),
        ('high', _('High')),
        ('critical', _('Critical')),
    ]

    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='sla_records')
    stage = models.CharField(max_length=30, choices=SLA_STAGE_CHOICES)
    sla_status = models.CharField(max_length=20, choices=SLA_STATUS_CHOICES, default='active')
    sla_priority = models.CharField(max_length=20, choices=SLA_PRIORITY_CHOICES, default='medium')

    deadline = models.DateTimeField()
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    breached_at = models.DateTimeField(null=True, blank=True)

    warning_sent = models.BooleanField(default=False)
    escalation_level = models.IntegerField(default=0)

    paused_at = models.DateTimeField(null=True, blank=True)
    total_paused_duration = models.DurationField(default=datetime.timedelta)
    pause_reason = models.TextField(blank=True)

    override_reason = models.TextField(blank=True)
    overridden_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='sla_overrides'
    )
    overridden_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Case SLA')
        verbose_name_plural = _('Case SLAs')
        indexes = [
            models.Index(fields=['sla_status', 'deadline']),
            models.Index(fields=['case', 'sla_status']),
        ]

    def __str__(self):
        return f"{self.case.case_number} - {self.get_stage_display()} ({self.sla_status})"

    @property
    def time_remaining(self):
        if self.sla_status in ('completed', 'breached'):
            return datetime.timedelta(0)
        if self.sla_status == 'paused' and self.paused_at:
            return self.deadline - self.paused_at
        now = timezone.now()
        remaining = self.deadline - now
        return remaining if remaining.total_seconds() > 0 else datetime.timedelta(0)

    @property
    def time_overdue(self):
        if self.sla_status != 'breached':
            return datetime.timedelta(0)
        now = timezone.now()
        overdue = now - self.deadline
        return overdue if overdue.total_seconds() > 0 else datetime.timedelta(0)

    @property
    def is_overdue(self):
        if self.sla_status == 'paused':
            return False
        return timezone.now() > self.deadline

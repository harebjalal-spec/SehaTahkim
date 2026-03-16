from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import uuid


class SUSResponse(models.Model):
    participant_id = models.CharField(max_length=50)
    q1 = models.IntegerField(help_text=_('I think I would like to use this system frequently'))
    q2 = models.IntegerField(help_text=_('I found the system unnecessarily complex'))
    q3 = models.IntegerField(help_text=_('I thought the system was easy to use'))
    q4 = models.IntegerField(help_text=_('I think I would need support to use this system'))
    q5 = models.IntegerField(help_text=_('I found the various functions well integrated'))
    q6 = models.IntegerField(help_text=_('I thought there was too much inconsistency'))
    q7 = models.IntegerField(help_text=_('I would imagine most people would learn quickly'))
    q8 = models.IntegerField(help_text=_('I found the system very cumbersome to use'))
    q9 = models.IntegerField(help_text=_('I felt very confident using the system'))
    q10 = models.IntegerField(help_text=_('I needed to learn a lot before getting going'))
    
    comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('SUS Response')
        verbose_name_plural = _('SUS Responses')
    
    def calculate_score(self):
        odd_items = [self.q1, self.q3, self.q5, self.q7, self.q9]
        even_items = [self.q2, self.q4, self.q6, self.q8, self.q10]
        odd_contribution = sum(x - 1 for x in odd_items)
        even_contribution = sum(5 - x for x in even_items)
        return (odd_contribution + even_contribution) * 2.5
    
    def __str__(self):
        return f"SUS Response {self.participant_id}"


class PerformanceMetric(models.Model):
    METRIC_TYPES = [
        ('upload', _('Document Upload')),
        ('retrieval', _('Legal Retrieval')),
        ('ai_analysis', _('AI Analysis')),
        ('page_load', _('Page Load')),
    ]
    
    metric_type = models.CharField(max_length=30, choices=METRIC_TYPES)
    duration_ms = models.IntegerField()
    details = models.JSONField(default=dict)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Performance Metric')
        verbose_name_plural = _('Performance Metrics')
    
    def __str__(self):
        return f"{self.metric_type} - {self.duration_ms}ms"

from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class AIAnalysis(models.Model):
    ANALYSIS_TYPE_CHOICES = [
        ('case_summary', _('Case Summary')),
        ('facts_extraction', _('Facts Extraction')),
        ('legal_analysis_summary', _('Legal Analysis Summary')),
        ('legal_classification', _('Legal Classification')),
        ('smart_questions', _('Smart Questions')),
        ('law_suggestion', _('Law Suggestion')),
    ]
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('in_progress', _('In Progress')),
        ('completed', _('Completed')),
        ('failed', _('Failed')),
        ('reviewed', _('Reviewed')),
    ]
    
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='ai_analyses')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='requested_analyses')
    analysis_type = models.CharField(max_length=30, choices=ANALYSIS_TYPE_CHOICES, default='case_summary')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Input
    input_documents = models.JSONField(default=list)
    input_prompt = models.TextField(blank=True)
    
    # Output
    dispute_summary = models.TextField(blank=True)
    output_summary_ar = models.TextField(blank=True)
    output_summary_en = models.TextField(blank=True)
    output_details = models.JSONField(default=dict)
    key_facts = models.JSONField(default=list)
    evidence_checklist = models.JSONField(default=list)
    clarifying_questions = models.JSONField(default=list)
    issue_classification = models.JSONField(default=list)
    legal_excerpts = models.JSONField(default=list)
    suggested_articles = models.JSONField(default=list)
    explanation_ar = models.TextField(blank=True)
    explanation_en = models.TextField(blank=True)
    
    # Metrics
    confidence_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    model_version = models.CharField(max_length=50, blank=True)
    retrieval_time_ms = models.IntegerField(null=True, blank=True)
    analysis_time_ms = models.IntegerField(null=True, blank=True)
    total_time_ms = models.IntegerField(null=True, blank=True)
    execution_time_ms = models.IntegerField(null=True, blank=True)
    
    chunks_used = models.ManyToManyField('legal_library.LegalChunk', blank=True)
    
    # Review
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_analyses')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    is_approved = models.BooleanField(null=True, blank=True)
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('AI Analysis')
        verbose_name_plural = _('AI Analyses')
    
    def __str__(self):
        return f"AI Analysis ({self.analysis_type}) for {self.case.case_number}"


class AIConfiguration(models.Model):
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    description = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('AI Configuration')
        verbose_name_plural = _('AI Configurations')
    
    def __str__(self):
        return self.key

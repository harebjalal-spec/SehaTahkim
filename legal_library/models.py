from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import uuid


class LegalDocument(models.Model):
    CATEGORY_CHOICES = [
        ('law', _('Law')),
        ('regulation', _('Regulation')),
        ('guideline', _('Guideline')),
        ('policy', _('Policy')),
        ('circular', _('Circular')),
        ('precedent', _('Precedent')),
    ]
    
    title = models.CharField(max_length=500)
    title_ar = models.CharField(max_length=500, blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    is_enabled = models.BooleanField(default=True)
    current_version = models.IntegerField(default=1)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_legal_docs')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
        verbose_name = _('Legal Document')
        verbose_name_plural = _('Legal Documents')
    
    def __str__(self):
        return f"{self.title} (v{self.current_version})"


def legal_file_upload_path(instance, filename):
    from cases.file_security import generate_secure_filename
    secure_name = generate_secure_filename(filename)
    return f"legal_library/{instance.document.id}/{secure_name}"


class LegalDocumentVersion(models.Model):
    document = models.ForeignKey(LegalDocument, on_delete=models.CASCADE, related_name='versions')
    version_number = models.IntegerField()
    content = models.TextField()
    content_ar = models.TextField(blank=True)
    file = models.FileField(upload_to=legal_file_upload_path, null=True, blank=True)
    change_reason = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-version_number']
        unique_together = ['document', 'version_number']
        verbose_name = _('Legal Document Version')
        verbose_name_plural = _('Legal Document Versions')
    
    def __str__(self):
        return f"{self.document.title} - v{self.version_number}"


class LegalChunk(models.Model):
    document_version = models.ForeignKey(LegalDocumentVersion, on_delete=models.CASCADE, related_name='chunks')
    chunk_id = models.CharField(max_length=50, unique=True)
    content = models.TextField()
    content_ar = models.TextField(blank=True)
    chunk_index = models.IntegerField()
    metadata = models.JSONField(default=dict)
    
    class Meta:
        ordering = ['chunk_index']
        verbose_name = _('Legal Chunk')
        verbose_name_plural = _('Legal Chunks')
    
    def save(self, *args, **kwargs):
        if not self.chunk_id:
            self.chunk_id = f"{self.document_version.document.id}-v{self.document_version.version_number}-c{self.chunk_index}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Chunk {self.chunk_id}"


class HelpfulLink(models.Model):
    CATEGORY_CHOICES = [
        ('health_regulatory', _('Health and Regulatory Authorities')),
        ('health_justice', _('Health Justice and Medical Liability')),
        ('arbitration', _('Arbitration and Dispute Resolution')),
        ('patient_rights', _('Patient Rights and Service Quality')),
        ('digital_governance', _('Digital Transformation and Governance')),
        ('government', _('Government Resources')),
        ('healthcare', _('Healthcare Authorities')),
        ('legal', _('Legal Resources')),
        ('support', _('Support Services')),
        ('education', _('Educational Resources')),
    ]
    
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    url = models.URLField()
    url_ar = models.URLField(blank=True, help_text=_('Arabic version URL if available'))
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['category', 'order']
        verbose_name = _('Helpful Link')
        verbose_name_plural = _('Helpful Links')
    
    def __str__(self):
        return self.title


class Law(models.Model):
    CATEGORY_CHOICES = [
        ('health_professions_law', _('Health Professions Law')),
        ('medical_liability', _('Medical Liability')),
        ('penal_code', _('Penal Code')),
        ('civil_code', _('Civil Code')),
        ('criminal_procedure', _('Criminal Procedure')),
        ('health_regulations', _('Health Regulations')),
        ('data_protection', _('Data Protection')),
        ('arbitration', _('Arbitration Law')),
    ]
    IMPORT_STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('processing', _('Processing')),
        ('completed', _('Completed')),
        ('failed', _('Failed')),
    ]
    
    title_ar = models.CharField(max_length=500)
    title_en = models.CharField(max_length=500)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    year = models.IntegerField(null=True, blank=True)
    source_file = models.FileField(upload_to='laws/', null=True, blank=True)
    import_status = models.CharField(max_length=20, choices=IMPORT_STATUS_CHOICES, default='pending')
    imported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='imported_laws')
    import_errors = models.TextField(blank=True)
    articles_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-year', 'title_ar']
        verbose_name = _('Law')
        verbose_name_plural = _('Laws')
    
    def __str__(self):
        return f"{self.title_ar} ({self.year})"


class LawArticle(models.Model):
    law = models.ForeignKey(Law, on_delete=models.CASCADE, related_name='articles')
    article_number = models.CharField(max_length=20)
    text_ar = models.TextField()
    text_en = models.TextField(blank=True)
    is_reviewed = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_articles')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['article_number']
        unique_together = ['law', 'article_number']
        verbose_name = _('Law Article')
        verbose_name_plural = _('Law Articles')
    
    def __str__(self):
        return f"{self.law.title_ar} - Article {self.article_number}"


class CaseLawLink(models.Model):
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='law_links')
    law_article = models.ForeignKey(LawArticle, on_delete=models.CASCADE, related_name='case_links')
    linked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['case', 'law_article']
        verbose_name = _('Case Law Link')
        verbose_name_plural = _('Case Law Links')
    
    def __str__(self):
        return f"{self.case.case_number} linked to {self.law_article}"

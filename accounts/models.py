from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('Email is required'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'admin')
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    ROLE_CHOICES = [
        ('client', _('Client')),
        ('lawyer', _('Lawyer')),
        ('arbitrator', _('Arbitrator')),
        ('expert', _('Expert')),
        ('admin', _('Administrator')),
        ('system_admin', _('System Admin')),
    ]
    
    username = None
    email = models.EmailField(_('email address'), unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='client')
    full_name = models.CharField(max_length=255, blank=True)
    full_name_ar = models.CharField(max_length=255, blank=True)
    national_id = models.CharField(max_length=20, blank=True)
    mobile = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=100, blank=True)
    license_number = models.CharField(max_length=50, blank=True)
    specialization = models.CharField(max_length=100, blank=True)
    experience_years = models.IntegerField(null=True, blank=True)
    profile_image_url = models.URLField(blank=True)
    preferred_language = models.CharField(max_length=2, choices=[('en', 'English'), ('ar', 'العربية')], default='en')
    consent_given = models.BooleanField(default=False)
    consent_date = models.DateTimeField(null=True, blank=True)
    google_id = models.CharField(max_length=100, blank=True)
    google_linked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
    objects = UserManager()
    
    def __str__(self):
        return self.email
    
    @property
    def is_system_admin(self):
        return self.role == 'system_admin' or self.is_superuser
    
    @property
    def is_admin(self):
        return self.role in ['admin', 'system_admin'] or self.is_superuser
    
    @property
    def is_arbitrator(self):
        return self.role == 'arbitrator'
    
    @property
    def is_lawyer(self):
        return self.role == 'lawyer'
    
    @property
    def is_client(self):
        return self.role == 'client'
    
    @property
    def is_regular_user(self):
        return self.role == 'client'
    
    @property
    def is_expert(self):
        return self.role == 'expert'
    
    @property
    def is_party(self):
        return self.role == 'client'


class AuditLog(models.Model):
    ACTION_TYPES = [
        ('login', _('User Login')),
        ('logout', _('User Logout')),
        ('case_create', _('Case Created')),
        ('case_edit', _('Case Edited')),
        ('case_assign', _('Case Assigned')),
        ('case_status', _('Case Status Changed')),
        ('document_upload', _('Document Uploaded')),
        ('document_delete', _('Document Deleted')),
        ('legal_doc_create', _('Legal Document Created')),
        ('legal_doc_edit', _('Legal Document Edited')),
        ('legal_doc_version', _('Legal Document Versioned')),
        ('role_change', _('User Role Changed')),
        ('message_sent', _('Message Sent')),
        ('ai_analysis', _('AI Analysis Performed')),
        ('deletion_request', _('Deletion Request')),
        ('arbitration_agreement_upload', _('Arbitration Agreement Uploaded')),
        ('arbitrability_confirmed', _('Arbitrability Confirmed')),
        ('arbitrator_appointed', _('Arbitrator Appointed')),
        ('arbitrator_acceptance', _('Arbitrator Acceptance Signed')),
        ('conflict_disclosure', _('Conflict Disclosure Signed')),
        ('procedural_order', _('Procedural Order Issued')),
        ('expert_appointed', _('Expert Appointed')),
        ('expert_report_uploaded', _('Expert Report Uploaded')),
        ('hearing_scheduled', _('Hearing Scheduled')),
        ('hearing_completed', _('Hearing Completed')),
        ('award_drafted', _('Award Drafted')),
        ('award_signed', _('Award Signed by Arbitrator')),
        ('court_deposit', _('Court Deposit Package Ready')),
        ('legal_opinion_delivered', _('Legal Opinion Delivered')),
        ('admin_case_access', _('Admin Accessed Case Content')),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    action = models.CharField(max_length=50, choices=ACTION_TYPES)
    target_model = models.CharField(max_length=100, blank=True)
    target_id = models.IntegerField(null=True, blank=True)
    details = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Audit Log')
        verbose_name_plural = _('Audit Logs')
    
    def __str__(self):
        return f"{self.user} - {self.action} - {self.created_at}"


class SystemSettings(models.Model):
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    description = models.TextField(blank=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('System Setting')
        verbose_name_plural = _('System Settings')
    
    def __str__(self):
        return self.key


class DeletionRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('approved', _('Approved')),
        ('rejected', _('Rejected')),
        ('completed', _('Completed')),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='deletion_requests')
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_deletions')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('Deletion Request')
        verbose_name_plural = _('Deletion Requests')
    
    def __str__(self):
        return f"Deletion request by {self.user} - {self.status}"


class JoinRequest(models.Model):
    REQUEST_TYPE_CHOICES = [
        ('arbitrator', _('Arbitrator')),
        ('lawyer', _('Lawyer')),
    ]
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('approved', _('Approved')),
        ('rejected', _('Rejected')),
    ]
    
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPE_CHOICES)
    full_name = models.CharField(max_length=255)
    full_name_ar = models.CharField(max_length=255, blank=True)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    license_number = models.CharField(max_length=50, blank=True)
    experience_years = models.IntegerField(null=True, blank=True)
    specialization = models.CharField(max_length=100, blank=True)
    cv_file = models.FileField(upload_to='join_requests/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_join_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Join Request')
        verbose_name_plural = _('Join Requests')
    
    def __str__(self):
        return f"{self.full_name} - {self.request_type} ({self.status})"

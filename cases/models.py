import datetime
import hashlib
import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from PIL import Image
import io
import os


class WorkflowState(models.Model):
    name = models.CharField(max_length=50, unique=True)
    name_ar = models.CharField(max_length=50, blank=True)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['order']
        verbose_name = _('Workflow State')
        verbose_name_plural = _('Workflow States')
    
    def __str__(self):
        return self.name


class WorkflowTransition(models.Model):
    from_state = models.ForeignKey(WorkflowState, on_delete=models.CASCADE, related_name='outgoing_transitions')
    to_state = models.ForeignKey(WorkflowState, on_delete=models.CASCADE, related_name='incoming_transitions')
    allowed_roles = models.JSONField(default=list)
    
    class Meta:
        unique_together = ['from_state', 'to_state']
        verbose_name = _('Workflow Transition')
        verbose_name_plural = _('Workflow Transitions')
    
    def __str__(self):
        return f"{self.from_state} -> {self.to_state}"


class Case(models.Model):
    HARM_TYPE_CHOICES = [
        ('physical', _('Physical Injury')),
        ('psychological', _('Psychological Harm')),
        ('financial', _('Financial Loss')),
        ('wrongful_death', _('Wrongful Death')),
        ('misdiagnosis', _('Misdiagnosis')),
        ('delayed_treatment', _('Delayed Treatment')),
        ('surgical_error', _('Surgical Error')),
        ('medication_error', _('Medication Error')),
        ('other', _('Other')),
    ]
    
    CLAIMANT_ROLE_CHOICES = [
        ('patient', _('Patient')),
        ('family_member', _('Family Member')),
        ('legal_representative', _('Legal Representative')),
    ]
    
    RESPONDENT_TYPE_CHOICES = [
        ('hospital', _('Hospital')),
        ('clinic', _('Clinic')),
        ('private_clinic', _('Private Clinic')),
        ('individual', _('Individual Practitioner')),
    ]
    
    CASE_TYPE_CHOICES = [
        ('consultation', _('Legal Consultation')),
        ('arbitration', _('Formal Arbitration')),
    ]
    
    ARBITRATION_LANGUAGE_CHOICES = [
        ('ar', _('Arabic')),
        ('en', _('English')),
        ('both', _('Bilingual')),
    ]
    
    case_number = models.CharField(max_length=20, unique=True, editable=False)
    case_type = models.CharField(max_length=20, choices=CASE_TYPE_CHOICES, default='consultation')
    claimant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cases')
    arbitrator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_cases')
    assigned_admin = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='admin_cases')
    assigned_lawyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='lawyer_cases')
    status = models.ForeignKey(WorkflowState, on_delete=models.PROTECT, null=True)
    
    # Claimant info
    full_name = models.CharField(max_length=255)
    full_name_ar = models.CharField(max_length=255, blank=True)
    national_id = models.CharField(max_length=20)
    mobile = models.CharField(max_length=20)
    email = models.EmailField()
    city = models.CharField(max_length=100)
    claimant_role = models.CharField(max_length=30, choices=CLAIMANT_ROLE_CHOICES)
    
    # Respondent info
    respondent_name = models.CharField(max_length=255, blank=True)
    respondent_name_ar = models.CharField(max_length=255, blank=True)
    respondent_type = models.CharField(max_length=30, choices=RESPONDENT_TYPE_CHOICES, blank=True)
    respondent_license = models.CharField(max_length=50, blank=True)
    respondent_facility = models.CharField(max_length=255, blank=True)
    
    # Case details
    title_ar = models.CharField(max_length=255, blank=True)
    title_en = models.CharField(max_length=255, blank=True)
    healthcare_provider = models.CharField(max_length=255)
    incident_date = models.DateField()
    incident_location = models.CharField(max_length=255, blank=True)
    harm_type = models.CharField(max_length=30, choices=HARM_TYPE_CHOICES)
    chronology_summary = models.TextField()
    requested_outcome = models.TextField()
    narrative = models.TextField()
    
    # Error details
    error_description_ar = models.TextField(blank=True)
    error_description_en = models.TextField(blank=True)
    damage_description_ar = models.TextField(blank=True)
    damage_description_en = models.TextField(blank=True)
    
    # Compensation
    claim_amount_sar = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    compensation_details_ar = models.TextField(blank=True)
    compensation_details_en = models.TextField(blank=True)
    
    # Admin notes
    missing_documents = models.TextField(blank=True)
    admin_notes = models.TextField(blank=True)
    
    consent_given = models.BooleanField(default=False)
    consent_date = models.DateTimeField(null=True, blank=True)
    
    draft_recommendation = models.TextField(blank=True)
    
    # Saudi Arbitration Compliance Fields
    # Arbitration Agreement (اتفاق التحكيم)
    arbitration_agreement_uploaded = models.BooleanField(default=False)
    arbitration_agreement_file = models.ForeignKey('Evidence', on_delete=models.SET_NULL, null=True, blank=True, related_name='agreement_cases')
    arbitration_agreement_date = models.DateField(null=True, blank=True)
    arbitration_scope_text = models.TextField(blank=True, help_text=_('Scope of arbitration as defined in agreement'))
    arbitration_scope_text_ar = models.TextField(blank=True)
    
    # Arbitrability (قابلية التحكيم)
    arbitrability_confirmed = models.BooleanField(default=False)
    arbitrability_notes = models.TextField(blank=True)
    arbitrability_notes_ar = models.TextField(blank=True)
    arbitrability_confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_arbitrability_cases')
    arbitrability_confirmed_at = models.DateTimeField(null=True, blank=True)
    
    # Seat and Language (مكان ولغة التحكيم)
    seat_place = models.CharField(max_length=255, blank=True, default='Riyadh, Saudi Arabia')
    seat_place_ar = models.CharField(max_length=255, blank=True, default='الرياض، المملكة العربية السعودية')
    arbitration_language = models.CharField(max_length=10, choices=ARBITRATION_LANGUAGE_CHOICES, default='ar')
    
    # Arbitrator Acceptance (قبول المحكم)
    arbitrator_acceptance_signed = models.BooleanField(default=False)
    arbitrator_acceptance_date = models.DateTimeField(null=True, blank=True)
    
    # Conflict Disclosure (الإفصاح عن تعارض المصالح)
    conflict_disclosure_signed = models.BooleanField(default=False)
    conflict_disclosure_text = models.TextField(blank=True)
    conflict_disclosure_date = models.DateTimeField(null=True, blank=True)
    
    # Expert Assignment (تعيين الخبير)
    assigned_expert = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='expert_cases')
    expert_report_file = models.ForeignKey('Evidence', on_delete=models.SET_NULL, null=True, blank=True, related_name='expert_report_cases')
    expert_report_date = models.DateField(null=True, blank=True)
    
    # Award (الحكم التحكيمي)
    award_text_ar = models.TextField(blank=True, help_text=_('Human-written award text in Arabic'))
    award_text_en = models.TextField(blank=True, help_text=_('Human-written award text in English'))
    award_signed_by_arbitrator = models.BooleanField(default=False)
    award_signature_date = models.DateTimeField(null=True, blank=True)
    award_dissenting_opinion = models.TextField(blank=True)
    
    # Procedural Orders (الأوامر الإجرائية)
    procedural_order_issued = models.BooleanField(default=False)
    procedural_order_date = models.DateTimeField(null=True, blank=True)
    
    # Court Deposit (إيداع المحكمة)
    court_deposit_ready = models.BooleanField(default=False)
    court_deposit_date = models.DateTimeField(null=True, blank=True)
    
    # Consultation-specific fields (حقول الاستشارة)
    legal_opinion_text_ar = models.TextField(blank=True)
    legal_opinion_text_en = models.TextField(blank=True)
    legal_opinion_delivery_date = models.DateTimeField(null=True, blank=True)
    
    SLA_STATUS_CHOICES = [
        ('active', _('Active')),
        ('warning', _('Warning')),
        ('breached', _('Breached')),
        ('completed', _('Completed')),
        ('paused', _('Paused')),
    ]

    sla_status = models.CharField(max_length=20, choices=SLA_STATUS_CHOICES, default='active', blank=True)
    sla_priority = models.CharField(max_length=20, default='medium', blank=True)
    current_sla_deadline = models.DateTimeField(null=True, blank=True)
    sla_breached_at = models.DateTimeField(null=True, blank=True)
    sla_warning_sent = models.BooleanField(default=False)
    escalation_level = models.IntegerField(default=0)
    sla_paused_at = models.DateTimeField(null=True, blank=True)
    total_paused_duration = models.DurationField(default=datetime.timedelta)
    pause_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    assigned_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Case')
        verbose_name_plural = _('Cases')
    
    def save(self, *args, **kwargs):
        from django.db import IntegrityError
        if not self.case_number:
            for attempt in range(10):
                self.case_number = self._make_case_number()
                try:
                    super().save(*args, **kwargs)
                    return
                except IntegrityError:
                    if attempt == 9:
                        raise
                    self.pk = None
            return
        super().save(*args, **kwargs)
    
    @staticmethod
    def _make_case_number():
        import datetime
        year = datetime.datetime.now().year
        unique_id = uuid.uuid4().hex[:8].upper()
        return f"ST-{year}-{unique_id}"
    
    def __str__(self):
        return f"{self.case_number} - {self.full_name}"
    
    def is_consultation(self):
        return self.case_type == 'consultation'
    
    def is_arbitration(self):
        return self.case_type == 'arbitration'
    
    def can_proceed_to_arbitration(self):
        if not self.is_arbitration():
            return False, _('This is not an arbitration case.')
        if not self.arbitration_agreement_uploaded:
            return False, _('Arbitration agreement must be uploaded before proceeding.')
        if not self.arbitration_agreement_file:
            return False, _('Arbitration agreement file is required.')
        return True, None
    
    def can_issue_award(self):
        if not self.is_arbitration():
            return False, _('Awards can only be issued in arbitration cases.')
        if not self.arbitration_agreement_uploaded:
            return False, _('No arbitration agreement on file.')
        if not self.arbitrability_confirmed:
            return False, _('Arbitrability has not been confirmed.')
        if not self.arbitrator_acceptance_signed:
            return False, _('Arbitrator has not signed acceptance.')
        if not self.conflict_disclosure_signed:
            return False, _('Conflict disclosure has not been signed.')
        return True, None
    
    def validate_award_signature(self):
        if not self.award_text_ar and not self.award_text_en:
            return False, _('Award text is required.')
        if not self.award_signed_by_arbitrator:
            return False, _('Award must be signed by the arbitrator.')
        return True, None
    
    def set_expert_report(self, evidence, user, report_date=None):
        if not hasattr(user, 'is_expert') or not user.is_expert:
            raise PermissionError(_('Only medical/technical experts can set expert reports. This is a Saudi Arbitration Law requirement.'))
        
        if self.case_type != 'arbitration':
            raise ValueError(_('Expert reports are only applicable to arbitration cases.'))
        
        self.expert_report_file = evidence
        self.expert_report_date = report_date or timezone.now().date()
        return True


class ExpertOnlyFieldMixin:
    
    EXPERT_ONLY_FIELDS = {'expert_report_file', 'expert_report_date'}
    
    @classmethod
    def validate_expert_field_access(cls, field_name, user):
        if field_name in cls.EXPERT_ONLY_FIELDS:
            if not hasattr(user, 'is_expert') or not user.is_expert:
                return False, _('Only experts can modify %(field)s.') % {'field': field_name}
        return True, None


class CaseStatusHistory(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='status_history')
    from_status = models.ForeignKey(WorkflowState, on_delete=models.SET_NULL, null=True, related_name='from_histories')
    to_status = models.ForeignKey(WorkflowState, on_delete=models.SET_NULL, null=True, related_name='to_histories')
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Case Status History')
        verbose_name_plural = _('Case Status Histories')


class CaseNote(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='notes')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    content = models.TextField()
    is_internal = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Case Note')
        verbose_name_plural = _('Case Notes')


def document_upload_path(instance, filename):
    from cases.file_security import generate_secure_filename
    secure_name = generate_secure_filename(filename)
    return f"documents/{instance.case.case_number}/{secure_name}"


def thumbnail_upload_path(instance, filename):
    from cases.file_security import generate_secure_filename
    secure_name = generate_secure_filename(filename)
    return f"thumbnails/{instance.case.case_number}/{secure_name}"


class Evidence(models.Model):
    FILE_TYPES = [
        ('pdf', 'PDF'),
        ('image', 'Image'),
    ]
    
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='evidence')
    file = models.FileField(upload_to=document_upload_path)
    original_filename = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20, choices=FILE_TYPES)
    file_size = models.IntegerField()
    mime_type = models.CharField(max_length=100)
    checksum = models.CharField(max_length=64)
    thumbnail = models.ImageField(upload_to=thumbnail_upload_path, null=True, blank=True)
    extracted_text = models.TextField(blank=True)
    upload_time_ms = models.IntegerField(null=True, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = _('Evidence')
        verbose_name_plural = _('Evidence')
    
    def calculate_checksum(self, file_content):
        return hashlib.sha256(file_content).hexdigest()
    
    def generate_thumbnail(self):
        if self.file_type == 'image':
            try:
                img = Image.open(self.file.path)
                img.thumbnail((200, 200))
                thumb_io = io.BytesIO()
                img.save(thumb_io, format='PNG')
                thumb_filename = f"thumb_{os.path.basename(self.file.name)}.png"
                from django.core.files.base import ContentFile
                self.thumbnail.save(thumb_filename, ContentFile(thumb_io.getvalue()), save=False)
            except Exception:
                pass
    
    def __str__(self):
        return f"{self.original_filename} - {self.case.case_number}"


class Hearing(models.Model):
    STATUS_CHOICES = [
        ('scheduled', _('Scheduled')),
        ('completed', _('Completed')),
        ('cancelled', _('Cancelled')),
    ]
    
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='hearings')
    scheduled_at = models.DateTimeField()
    location = models.CharField(max_length=255)
    location_ar = models.CharField(max_length=255, blank=True)
    is_online = models.BooleanField(default=False)
    online_link = models.URLField(blank=True)
    attendees = models.JSONField(default=list)
    notes = models.TextField(blank=True)
    notes_ar = models.TextField(blank=True)
    minutes = models.TextField(blank=True)
    minutes_ar = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-scheduled_at']
        verbose_name = _('Hearing')
        verbose_name_plural = _('Hearings')
    
    def __str__(self):
        return f"Hearing for {self.case.case_number} on {self.scheduled_at}"


class Award(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='awards')
    is_draft = models.BooleanField(default=True)
    decision_summary_ar = models.TextField()
    decision_summary_en = models.TextField()
    decision_details_ar = models.TextField(blank=True)
    decision_details_en = models.TextField(blank=True)
    awarded_amount_sar = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    legal_basis = models.JSONField(default=list)
    decision_file = models.FileField(upload_to='awards/', null=True, blank=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='issued_awards')
    approved_at = models.DateTimeField(null=True, blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-issued_at']
        verbose_name = _('Award')
        verbose_name_plural = _('Awards')
    
    def __str__(self):
        return f"Award for {self.case.case_number}"


class MedicalResponsibility(models.Model):
    CONDUCT_TYPE_CHOICES = [
        ('positive', _('Positive Action')),
        ('negative', _('Omission/Negative')),
    ]
    INTENT_TYPE_CHOICES = [
        ('intentional', _('Intentional')),
        ('negligent', _('Negligent')),
        ('gross_negligence', _('Gross Negligence')),
    ]
    ERROR_TYPE_CHOICES = [
        ('diagnosis', _('Diagnosis Error')),
        ('treatment', _('Treatment Error')),
        ('surgery', _('Surgical Error')),
        ('medication', _('Medication Error')),
        ('other', _('Other')),
    ]
    SEVERITY_CHOICES = [
        ('minor', _('Minor')),
        ('moderate', _('Moderate')),
        ('severe', _('Severe')),
        ('critical', _('Critical')),
        ('permanent', _('Permanent')),
        ('fatal', _('Fatal')),
    ]
    DAMAGE_TYPE_CHOICES = [
        ('physical', _('Physical')),
        ('psychological', _('Psychological')),
        ('financial', _('Financial')),
        ('mixed', _('Mixed')),
    ]
    CAUSATION_TYPE_CHOICES = [
        ('direct', _('Direct')),
        ('indirect', _('Indirect')),
        ('contributing', _('Contributing')),
    ]
    RESPONSIBILITY_LEVEL_CHOICES = [
        ('none', _('None')),
        ('partial', _('Partial')),
        ('full', _('Full')),
    ]
    
    case = models.OneToOneField(Case, on_delete=models.CASCADE, related_name='medical_responsibility')
    ai_analysis = models.ForeignKey('ai_module.AIAnalysis', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Material element (الركن المادي)
    material_element_ar = models.TextField(blank=True)
    material_element_en = models.TextField(blank=True)
    conduct_type = models.CharField(max_length=20, choices=CONDUCT_TYPE_CHOICES, blank=True)
    conduct_description_ar = models.TextField(blank=True)
    conduct_description_en = models.TextField(blank=True)
    
    # Moral element (الركن المعنوي)
    moral_element_ar = models.TextField(blank=True)
    moral_element_en = models.TextField(blank=True)
    intent_type = models.CharField(max_length=20, choices=INTENT_TYPE_CHOICES, blank=True)
    intent_description_ar = models.TextField(blank=True)
    intent_description_en = models.TextField(blank=True)
    
    # Medical error
    error_established = models.BooleanField(default=False)
    error_type = models.CharField(max_length=20, choices=ERROR_TYPE_CHOICES, blank=True)
    error_severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, blank=True)
    error_details_ar = models.TextField(blank=True)
    error_details_en = models.TextField(blank=True)
    
    # Damage
    damage_established = models.BooleanField(default=False)
    damage_type = models.CharField(max_length=20, choices=DAMAGE_TYPE_CHOICES, blank=True)
    damage_severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, blank=True)
    damage_details_ar = models.TextField(blank=True)
    damage_details_en = models.TextField(blank=True)
    
    # Causation
    causation_established = models.BooleanField(default=False)
    causation_type = models.CharField(max_length=20, choices=CAUSATION_TYPE_CHOICES, blank=True)
    causation_explanation_ar = models.TextField(blank=True)
    causation_explanation_en = models.TextField(blank=True)
    
    # Result
    responsibility_level = models.CharField(max_length=20, choices=RESPONSIBILITY_LEVEL_CHOICES, blank=True)
    responsibility_percentage = models.IntegerField(null=True, blank=True)
    conclusion_ar = models.TextField(blank=True)
    conclusion_en = models.TextField(blank=True)
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Medical Responsibility')
        verbose_name_plural = _('Medical Responsibilities')
    
    def __str__(self):
        return f"Medical Responsibility for {self.case.case_number}"


class DecisionDraft(models.Model):
    STATUS_CHOICES = [
        ('draft', _('Draft')),
        ('reviewed', _('Reviewed')),
        ('approved', _('Approved')),
        ('rejected', _('Rejected')),
        ('superseded', _('Superseded')),
    ]
    
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='decision_drafts')
    ai_analysis = models.ForeignKey('ai_module.AIAnalysis', on_delete=models.SET_NULL, null=True, blank=True)
    version = models.IntegerField(default=1)
    
    preamble_ar = models.TextField(blank=True)
    preamble_en = models.TextField(blank=True)
    facts_summary_ar = models.TextField(blank=True)
    facts_summary_en = models.TextField(blank=True)
    legal_analysis_ar = models.TextField(blank=True)
    legal_analysis_en = models.TextField(blank=True)
    reasoning_ar = models.TextField(blank=True)
    reasoning_en = models.TextField(blank=True)
    decision_text_ar = models.TextField(blank=True)
    decision_text_en = models.TextField(blank=True)
    
    recommended_compensation = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    compensation_breakdown = models.JSONField(default=dict)
    referenced_articles = models.JSONField(default=list)
    referenced_precedents = models.JSONField(default=list)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    rejection_reason = models.TextField(blank=True)
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_decision_drafts')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_decision_drafts')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-version']
        verbose_name = _('Decision Draft')
        verbose_name_plural = _('Decision Drafts')
    
    def __str__(self):
        return f"Decision Draft v{self.version} for {self.case.case_number}"


from cases.models_sla import CaseSLA

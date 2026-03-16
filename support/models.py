from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class ContactRequest(models.Model):
    STATUS_CHOICES = [
        ('new', _('New')),
        ('in_progress', _('In Progress')),
        ('resolved', _('Resolved')),
        ('closed', _('Closed')),
    ]

    name = models.CharField(_('Full Name'), max_length=255)
    case_reference = models.CharField(_('Case Number / Case ID'), max_length=100, blank=True)
    phone = models.CharField(_('Phone Number'), max_length=30)
    email = models.EmailField(_('Email Address'), blank=True)
    message = models.TextField(_('Message'), max_length=2000)
    preferred_contact = models.CharField(
        _('Preferred Contact Method'), max_length=20, blank=True,
        choices=[
            ('phone', _('Phone')),
            ('email', _('Email')),
            ('whatsapp', _('WhatsApp')),
        ]
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='contact_requests'
    )
    status = models.CharField(_('Status'), max_length=20, choices=STATUS_CHOICES, default='new')
    admin_notes = models.TextField(_('Admin Notes'), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Contact Request')
        verbose_name_plural = _('Contact Requests')

    def __str__(self):
        return f"{self.name} - {self.case_reference or 'No case'} ({self.created_at:%Y-%m-%d})"


class JoinUsApplication(models.Model):
    ROLE_CHOICES = [
        ('licensed_lawyer', _('Licensed Lawyer')),
        ('medical_arbitration_lawyer', _('Medical Arbitration Lawyer')),
        ('consulting_doctor', _('Consulting Doctor')),
        ('licensed_medical_arbitrator_doctor', _('Licensed Medical Arbitrator Doctor')),
    ]
    REVIEW_STATUS_CHOICES = [
        ('pending', _('Pending Review')),
        ('under_review', _('Under Review')),
        ('approved', _('Approved')),
        ('rejected', _('Rejected')),
    ]

    full_name = models.CharField(_('Full Name'), max_length=255)
    email = models.EmailField(_('Email Address'))
    phone = models.CharField(_('Phone Number'), max_length=30)
    nationality = models.CharField(_('Nationality'), max_length=100)
    country = models.CharField(_('Country of Residence'), max_length=100)
    professional_title = models.CharField(_('Professional Title'), max_length=255)
    application_role = models.CharField(_('Application Role'), max_length=50, choices=ROLE_CHOICES)
    license_number = models.CharField(_('License / Registration Number'), max_length=100)
    years_of_experience = models.PositiveIntegerField(_('Years of Experience'))
    specialization = models.CharField(_('Area of Specialization'), max_length=255)
    professional_summary = models.TextField(_('Professional Summary'), max_length=2000)
    cv_file = models.FileField(_('CV Upload'), upload_to='join_applications/cv/', blank=True)
    supporting_document = models.FileField(
        _('Supporting Documents'), upload_to='join_applications/docs/', blank=True
    )
    consent_accepted = models.BooleanField(_('Consent Accepted'), default=False)
    notes = models.TextField(_('Additional Notes'), blank=True, max_length=1000)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='join_applications'
    )
    review_status = models.CharField(
        _('Review Status'), max_length=20,
        choices=REVIEW_STATUS_CHOICES, default='pending'
    )
    reviewer_notes = models.TextField(_('Reviewer Notes'), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Join Us Application')
        verbose_name_plural = _('Join Us Applications')

    def __str__(self):
        return f"{self.full_name} - {self.get_application_role_display()} ({self.created_at:%Y-%m-%d})"

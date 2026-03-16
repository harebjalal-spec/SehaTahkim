import re
from django import forms
from django.utils.translation import gettext_lazy as _
from .models import ContactRequest, JoinUsApplication


class ContactRequestForm(forms.ModelForm):
    class Meta:
        model = ContactRequest
        fields = ['name', 'case_reference', 'phone', 'email', 'message', 'preferred_contact']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control', 'placeholder': _('Enter your full name'),
            }),
            'case_reference': forms.TextInput(attrs={
                'class': 'form-control', 'placeholder': _('e.g. ST-2026-A1B2C3D4'),
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control', 'placeholder': _('e.g. +966XXXXXXXXX'),
                'dir': 'ltr',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control', 'placeholder': _('your@email.com'),
                'dir': 'ltr',
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 4,
                'placeholder': _('Describe your issue or inquiry...'),
            }),
            'preferred_contact': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if phone and not re.match(r'^\+?[\d\s\-()]{7,20}$', phone):
            raise forms.ValidationError(_('Enter a valid phone number.'))
        return phone

    def clean_message(self):
        message = self.cleaned_data.get('message', '').strip()
        if len(message) < 10:
            raise forms.ValidationError(_('Message must be at least 10 characters long.'))
        return message


ALLOWED_UPLOAD_EXTENSIONS = {'.pdf', '.doc', '.docx'}
MAX_UPLOAD_SIZE = 10 * 1024 * 1024


def validate_upload_file(file_obj, field_label):
    if not file_obj:
        return
    import os
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise forms.ValidationError(
            _('%(field)s: Only PDF, DOC, and DOCX files are allowed.') % {'field': field_label}
        )
    if file_obj.size > MAX_UPLOAD_SIZE:
        raise forms.ValidationError(
            _('%(field)s: File size must not exceed 10 MB.') % {'field': field_label}
        )


class JoinUsApplicationForm(forms.ModelForm):
    consent_accepted = forms.BooleanField(
        required=True,
        label=_('I consent to the processing of my personal data for this application'),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    class Meta:
        model = JoinUsApplication
        fields = [
            'full_name', 'email', 'phone', 'nationality', 'country',
            'professional_title', 'application_role', 'license_number',
            'years_of_experience', 'specialization', 'professional_summary',
            'cv_file', 'supporting_document', 'consent_accepted', 'notes',
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'dir': 'ltr'}),
            'phone': forms.TextInput(attrs={
                'class': 'form-control', 'placeholder': _('e.g. +966XXXXXXXXX'), 'dir': 'ltr',
            }),
            'nationality': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'professional_title': forms.TextInput(attrs={'class': 'form-control'}),
            'application_role': forms.Select(attrs={'class': 'form-select'}),
            'license_number': forms.TextInput(attrs={'class': 'form-control'}),
            'years_of_experience': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'specialization': forms.TextInput(attrs={'class': 'form-control'}),
            'professional_summary': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'cv_file': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.pdf,.doc,.docx'}),
            'supporting_document': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.pdf,.doc,.docx'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if phone and not re.match(r'^\+?[\d\s\-()]{7,20}$', phone):
            raise forms.ValidationError(_('Enter a valid phone number.'))
        return phone

    def clean_license_number(self):
        val = self.cleaned_data.get('license_number', '').strip()
        if not val:
            raise forms.ValidationError(_('License or registration number is required.'))
        return val

    def clean_cv_file(self):
        f = self.cleaned_data.get('cv_file')
        validate_upload_file(f, _('CV'))
        return f

    def clean_supporting_document(self):
        f = self.cleaned_data.get('supporting_document')
        validate_upload_file(f, _('Supporting Document'))
        return f

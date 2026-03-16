from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Case, CaseNote
from accounts.models import User


class CaseStep1Form(forms.Form):
    full_name = forms.CharField(
        label=_('Full Name'),
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    national_id = forms.CharField(
        label=_('National ID / Iqama'),
        max_length=20,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    mobile = forms.CharField(
        label=_('Mobile'),
        max_length=20,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    email = forms.EmailField(
        label=_('Email'),
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    city = forms.CharField(
        label=_('City'),
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    claimant_role = forms.ChoiceField(
        label=_('Your Role'),
        choices=Case.CLAIMANT_ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class CaseStep2Form(forms.Form):
    healthcare_provider = forms.CharField(
        label=_('Healthcare Provider / Facility'),
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    incident_date = forms.DateField(
        label=_('Incident Date'),
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    harm_type = forms.ChoiceField(
        label=_('Type of Harm'),
        choices=Case.HARM_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    chronology_summary = forms.CharField(
        label=_('Chronology Summary'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4})
    )
    requested_outcome = forms.CharField(
        label=_('Requested Outcome'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )
    narrative = forms.CharField(
        label=_('Detailed Narrative'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 6})
    )


class EvidenceUploadForm(forms.Form):
    file = forms.FileField(
        label=_('Upload Evidence'),
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.jpg,.jpeg,.png'})
    )


class CaseNoteForm(forms.ModelForm):
    class Meta:
        model = CaseNote
        fields = ['content', 'is_internal']
        widgets = {
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'is_internal': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }
        labels = {
            'content': _('Note'),
            'is_internal': _('Internal Note (not visible to claimant)')
        }


class CaseAssignForm(forms.Form):
    arbitrator = forms.ModelChoiceField(
        label=_('Assign to Arbitrator'),
        queryset=User.objects.filter(role='arbitrator', is_active=True),
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class DraftRecommendationForm(forms.ModelForm):
    class Meta:
        model = Case
        fields = ['draft_recommendation']
        widgets = {
            'draft_recommendation': forms.Textarea(attrs={'class': 'form-control', 'rows': 10})
        }
        labels = {
            'draft_recommendation': _('Draft Recommendation')
        }

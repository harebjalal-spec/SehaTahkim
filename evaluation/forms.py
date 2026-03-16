from django import forms
from django.utils.translation import gettext_lazy as _
from .models import SUSResponse


LIKERT_CHOICES = [
    (1, _('Strongly Disagree')),
    (2, _('Disagree')),
    (3, _('Neutral')),
    (4, _('Agree')),
    (5, _('Strongly Agree')),
]


class SUSForm(forms.ModelForm):
    q1 = forms.ChoiceField(
        label=_('I think that I would like to use this system frequently'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q2 = forms.ChoiceField(
        label=_('I found the system unnecessarily complex'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q3 = forms.ChoiceField(
        label=_('I thought the system was easy to use'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q4 = forms.ChoiceField(
        label=_('I think that I would need the support of a technical person to use this system'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q5 = forms.ChoiceField(
        label=_('I found the various functions in this system were well integrated'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q6 = forms.ChoiceField(
        label=_('I thought there was too much inconsistency in this system'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q7 = forms.ChoiceField(
        label=_('I would imagine that most people would learn to use this system very quickly'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q8 = forms.ChoiceField(
        label=_('I found the system very cumbersome to use'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q9 = forms.ChoiceField(
        label=_('I felt very confident using the system'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    q10 = forms.ChoiceField(
        label=_('I needed to learn a lot of things before I could get going with this system'),
        choices=LIKERT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    
    class Meta:
        model = SUSResponse
        fields = ['q1', 'q2', 'q3', 'q4', 'q5', 'q6', 'q7', 'q8', 'q9', 'q10', 'comments']
        widgets = {
            'comments': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('Additional comments (optional)')})
        }
    
    def clean(self):
        cleaned_data = super().clean()
        for i in range(1, 11):
            key = f'q{i}'
            if key in cleaned_data:
                cleaned_data[key] = int(cleaned_data[key])
        return cleaned_data

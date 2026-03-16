from django import forms
from django.utils.translation import gettext_lazy as _


class MessageForm(forms.Form):
    subject = forms.CharField(
        label=_('Subject'),
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    content = forms.CharField(
        label=_('Message'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 5})
    )
    attachment = forms.FileField(
        label=_('Attachment'),
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'})
    )
    is_info_request = forms.BooleanField(
        label=_('Request for Additional Information'),
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

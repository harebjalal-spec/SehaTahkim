from django import forms
from django.utils.translation import gettext_lazy as _
from .models import LegalDocument, HelpfulLink


class LegalDocumentForm(forms.ModelForm):
    content = forms.CharField(
        label=_('Content (English)'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 15}),
        required=False
    )
    content_ar = forms.CharField(
        label=_('Content (Arabic)'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 15, 'dir': 'rtl'}),
        required=False
    )
    file = forms.FileField(
        label=_('Upload PDF/TXT'),
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf,.txt'})
    )
    
    class Meta:
        model = LegalDocument
        fields = ['title', 'title_ar', 'category', 'description', 'description_ar', 'is_enabled']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'title_ar': forms.TextInput(attrs={'class': 'form-control', 'dir': 'rtl'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'description_ar': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'dir': 'rtl'}),
            'is_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class LegalDocumentVersionForm(forms.Form):
    content = forms.CharField(
        label=_('Content'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 15})
    )
    change_reason = forms.CharField(
        label=_('Reason for Change'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        required=False
    )


class HelpfulLinkForm(forms.ModelForm):
    class Meta:
        model = HelpfulLink
        fields = ['title', 'title_ar', 'url', 'description', 'description_ar', 'category', 'order', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'title_ar': forms.TextInput(attrs={'class': 'form-control', 'dir': 'rtl'}),
            'url': forms.URLInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'description_ar': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'dir': 'rtl'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'order': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

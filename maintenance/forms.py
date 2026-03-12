from django import forms
from .models import Asset, ChecklistTemplate, ChecklistItem, ChecklistSubmission, ChecklistResponse


class LoginForm(forms.Form):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'})
    )


class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = ['name', 'asset_tag', 'category', 'location', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'asset_tag': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ChecklistTemplateForm(forms.ModelForm):
    class Meta:
        model = ChecklistTemplate
        fields = ['title', 'category', 'description', 'frequency', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'frequency': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ChecklistItemForm(forms.ModelForm):
    class Meta:
        model = ChecklistItem
        fields = ['description', 'expected_value', 'unit', 'is_critical']
        widgets = {
            'description': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Check voltage on main panel'
            }),
            'expected_value': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. 220-240 V'
            }),
            'unit': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. V, bar, deg C'
            }),
            'is_critical': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class SubmissionStartForm(forms.Form):
    asset = forms.ModelChoiceField(
        queryset=Asset.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text="Select the asset to inspect."
    )
    template = forms.ModelChoiceField(
        queryset=ChecklistTemplate.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text="Select the checklist template to use."
    )


ChecklistResponseFormSet = forms.modelformset_factory(
    ChecklistResponse,
    fields=['is_ok', 'actual_value', 'note'],
    extra=0,
    widgets={
        'is_ok': forms.NullBooleanSelect(attrs={'class': 'form-select form-select-sm'}),
        'actual_value': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
        'note': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
    }
)

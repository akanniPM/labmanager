from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Reagent, TestLog

class UserRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, help_text="Required.")
    last_name = forms.CharField(max_length=30, required=True, help_text="Required.")
    email = forms.EmailField(required=True, help_text="Required a valid email address.")

    class Meta(UserCreationForm.Meta):
        fields = UserCreationForm.Meta.fields + ('first_name', 'last_name', 'email')


class ReagentForm(forms.ModelForm):
    class Meta:
        model = Reagent
        fields = ['name', 'cas_number', 'grade', 'quantity', 'unit', 'expiry_date', 'safety_hazard']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Hydrochloric Acid'}),
            'cas_number': forms.TextInput(attrs={'placeholder': 'e.g. 7647-01-0'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
            'quantity': forms.NumberInput(attrs={'step': '0.01'}),
        }


class TestLogForm(forms.ModelForm):
    # Dynamic parameter fields to make typing user-friendly instead of raw JSON
    param_temperature = forms.FloatField(required=False, label="Temperature (°C)", widget=forms.NumberInput(attrs={'placeholder': 'e.g. 25.0'}))
    param_mobile_phase = forms.CharField(required=False, label="Mobile Phase", widget=forms.TextInput(attrs={'placeholder': 'e.g. Water:Methanol (10:90)'}))
    param_column = forms.CharField(required=False, label="HPLC Column", widget=forms.TextInput(attrs={'placeholder': 'e.g. C18 Hypersil'}))
    param_titrant_volume = forms.FloatField(required=False, label="Titrant Volume (mL)", widget=forms.NumberInput(attrs={'placeholder': 'e.g. 22.45', 'step': '0.01'}))
    param_sample_weight = forms.FloatField(required=False, label="Sample Weight (g)", widget=forms.NumberInput(attrs={'placeholder': 'e.g. 2.15', 'step': '0.001'}))
    param_normality = forms.FloatField(required=False, label="Titrant Normality", widget=forms.NumberInput(attrs={'placeholder': 'e.g. 0.5', 'step': '0.0001'}))

    class Meta:
        model = TestLog
        fields = [
            'sample_name', 'sample_id', 'test_type', 'result_value', 'result_unit', 
            'ref_min', 'ref_max', 'notes'
        ]
        widgets = {
            'sample_name': forms.TextInput(attrs={'placeholder': 'e.g. Ethanol Production Batch A'}),
            'sample_id': forms.TextInput(attrs={'placeholder': 'e.g. SMP-2026-0006'}),
            'result_value': forms.NumberInput(attrs={'step': '0.001'}),
            'result_unit': forms.TextInput(attrs={'placeholder': 'e.g. %, pH, g/mL'}),
            'ref_min': forms.NumberInput(attrs={'step': '0.001', 'placeholder': 'Min Limit (optional)'}),
            'ref_max': forms.NumberInput(attrs={'step': '0.001', 'placeholder': 'Max Limit (optional)'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Enter observations or chemical handling safety instructions...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If editing an existing log, pre-populate parameters fields
        if self.instance and self.instance.pk and self.instance.parameters:
            p = self.instance.parameters
            self.fields['param_temperature'].initial = p.get('temperature_c')
            self.fields['param_mobile_phase'].initial = p.get('mobile_phase')
            self.fields['param_column'].initial = p.get('column')
            self.fields['param_titrant_volume'].initial = p.get('titrant_volume_ml')
            self.fields['param_sample_weight'].initial = p.get('sample_weight_g')
            self.fields['param_normality'].initial = p.get('normality')

    def save(self, commit=True):
        instance = super().save(commit=False)
        # Re-construct parameters JSON from the separate form fields
        params = {}
        if self.cleaned_data.get('param_temperature') is not None:
            params['temperature_c'] = self.cleaned_data.get('param_temperature')
        if self.cleaned_data.get('param_mobile_phase'):
            params['mobile_phase'] = self.cleaned_data.get('param_mobile_phase')
        if self.cleaned_data.get('param_column'):
            params['column'] = self.cleaned_data.get('param_column')
        if self.cleaned_data.get('param_titrant_volume') is not None:
            params['titrant_volume_ml'] = self.cleaned_data.get('param_titrant_volume')
        if self.cleaned_data.get('param_sample_weight') is not None:
            params['sample_weight_g'] = self.cleaned_data.get('param_sample_weight')
        if self.cleaned_data.get('param_normality') is not None:
            params['normality'] = self.cleaned_data.get('param_normality')
        
        instance.parameters = params
        if commit:
            instance.save()
        return instance

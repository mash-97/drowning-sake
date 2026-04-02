from django import forms
from .models import UserProfile, GlobalTwoFactorSettings


class UserProfileForm(forms.ModelForm):
    """Form for editing user basic information."""
    
    first_name = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First Name'
        })
    )
    last_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last Name'
        })
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email'
        })
    )

    class Meta:
        model = UserProfile
        fields = ['phone_number', 'avatar', 'bio']
        widgets = {
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Phone Number (optional)',
                'type': 'tel'
            }),
            'avatar': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Bio (optional)',
                'rows': 4
            })
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        
        user.first_name = self.cleaned_data.get('first_name', '')
        user.last_name = self.cleaned_data.get('last_name', '')
        user.email = self.cleaned_data.get('email', user.email)
        
        if commit:
            user.save()
            profile.save()
        
        return profile


class GlobalTwoFactorSettingsForm(forms.ModelForm):
    """Form for admin to configure global 2FA settings."""
    
    class Meta:
        model = GlobalTwoFactorSettings
        fields = [
            'enforce_2fa_globally',
            'grace_period_days',
            'allow_backup_codes',
            'allow_multiple_devices',
            'max_devices_per_user',
            'require_totp_on_admin',
            'session_timeout_minutes',
            'allow_recovery_codes'
        ]
        widgets = {
            'enforce_2fa_globally': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'grace_period_days': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'placeholder': 'Grace period in days'
            }),
            'allow_backup_codes': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'allow_multiple_devices': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'max_devices_per_user': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Max devices per user'
            }),
            'require_totp_on_admin': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'session_timeout_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Session timeout in minutes'
            }),
            'allow_recovery_codes': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


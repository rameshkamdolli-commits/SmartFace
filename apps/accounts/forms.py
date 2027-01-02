from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from apps.accounts.models import SystemSetting, User


class SmartFaceLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(
            attrs={
                "class": "form-control form-control-lg",
                "placeholder": "Enter username",
                "autofocus": True,
                "autocomplete": "username",
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control form-control-lg",
                "placeholder": "Enter password",
                "autocomplete": "current-password",
            }
        )
    )


class UserCreateForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "phone_number", "role", "is_active"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update({"class": "form-control"})
        self.fields["password2"].widget.attrs.update({"class": "form-control"})


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone_number", "role", "is_active"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class SystemSettingForm(forms.ModelForm):
    class Meta:
        model = SystemSetting
        fields = [
            "institution_name",
            "cosine_threshold",
            "duplicate_match_threshold",
            "attendance_warning_threshold",
            "embedding_retention_days",
            "min_face_captures",
            "max_face_captures",
        ]
        widgets = {
            "institution_name": forms.TextInput(attrs={"class": "form-control"}),
            "cosine_threshold": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.005", "min": "0.20", "max": "0.85"}
            ),
            "duplicate_match_threshold": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0.25", "max": "0.90"}
            ),
            "attendance_warning_threshold": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.5", "min": "0", "max": "100"}
            ),
            "embedding_retention_days": forms.NumberInput(
                attrs={"class": "form-control", "min": "30", "max": "1825"}
            ),
            "min_face_captures": forms.NumberInput(
                attrs={"class": "form-control", "min": "1", "max": "10"}
            ),
            "max_face_captures": forms.NumberInput(
                attrs={"class": "form-control", "min": "1", "max": "10"}
            ),
        }

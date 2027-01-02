from django import forms

from apps.teachers.models import Teacher


class TeacherForm(forms.ModelForm):
    username = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Login username"}),
        help_text="Required when creating a new teacher account.",
    )
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Temporary password (min 8 chars)"}),
        help_text="Required when creating a new teacher account.",
    )

    class Meta:
        model = Teacher
        fields = [
            "employee_id",
            "full_name",
            "email",
            "phone_number",
            "department",
            "designation",
            "joining_date",
            "is_active",
        ]
        widgets = {
            "employee_id": forms.TextInput(attrs={"class": "form-control", "placeholder": "EMP-101"}),
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "department": forms.TextInput(attrs={"class": "form-control", "placeholder": "Computer Applications"}),
            "designation": forms.TextInput(attrs={"class": "form-control"}),
            "joining_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk:
            username = cleaned.get("username", "").strip()
            password = cleaned.get("password", "")
            if not username:
                self.add_error("username", "Username is required for a new teacher.")
            if not password or len(password) < 8:
                self.add_error("password", "Password must be at least 8 characters.")
        return cleaned

from django import forms

from apps.students.models import Student


class StudentForm(forms.ModelForm):
    create_login = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
        help_text="Automatically create a Student login account using the Student ID as username.",
    )
    login_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Min 8 chars (optional if auto-generating)"}
        ),
    )

    class Meta:
        model = Student
        fields = [
            "student_id",
            "full_name",
            "roll_number",
            "email",
            "phone_number",
            "classroom",
            "department",
            "academic_year",
            "profile_photo",
            "status",
        ]
        widgets = {
            "student_id": forms.TextInput(attrs={"class": "form-control", "placeholder": "STU2026001"}),
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "roll_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "01"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "classroom": forms.Select(attrs={"class": "form-select"}),
            "department": forms.TextInput(attrs={"class": "form-control"}),
            "academic_year": forms.Select(attrs={"class": "form-select"}),
            "profile_photo": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }

    def clean(self):
        cleaned = super().clean()
        classroom = cleaned.get("classroom")
        roll_number = cleaned.get("roll_number")
        if classroom and roll_number:
            dup = Student.objects.filter(classroom=classroom, roll_number=roll_number)
            if self.instance.pk:
                dup = dup.exclude(pk=self.instance.pk)
            if dup.exists():
                self.add_error(
                    "roll_number",
                    f"Roll number '{roll_number}' is already assigned in {classroom.code}.",
                )
        if not self.instance.pk and cleaned.get("create_login"):
            pwd = cleaned.get("login_password") or ""
            if pwd and len(pwd) < 8:
                self.add_error("login_password", "Password must be at least 8 characters.")
        return cleaned


class StudentImportForm(forms.Form):
    file = forms.FileField(
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".csv,.xlsx"}),
        help_text=(
            "Upload CSV or Excel (.xlsx) with columns: student_id, full_name, roll_number, "
            "email, phone_number, classroom_code, department"
        ),
    )

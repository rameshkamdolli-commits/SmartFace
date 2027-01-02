from django import forms

from apps.academics.models import AcademicYear, Classroom, Subject


class AcademicYearForm(forms.ModelForm):
    class Meta:
        model = AcademicYear
        fields = ["name", "start_date", "end_date", "is_current", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., 2026-2027"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "is_current": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class ClassroomForm(forms.ModelForm):
    class Meta:
        model = Classroom
        fields = ["name", "code", "department", "semester", "section", "academic_year", "class_teacher", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "BCA Semester 6 - A"}),
            "code": forms.TextInput(attrs={"class": "form-control", "placeholder": "BCA-6A"}),
            "department": forms.TextInput(attrs={"class": "form-control", "placeholder": "Computer Applications"}),
            "semester": forms.NumberInput(attrs={"class": "form-control", "min": "1", "max": "12"}),
            "section": forms.TextInput(attrs={"class": "form-control", "placeholder": "A"}),
            "academic_year": forms.Select(attrs={"class": "form-select"}),
            "class_teacher": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ["name", "code", "classroom", "teacher", "credits", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Artificial Intelligence"}),
            "code": forms.TextInput(attrs={"class": "form-control", "placeholder": "BCA601"}),
            "classroom": forms.Select(attrs={"class": "form-select"}),
            "teacher": forms.Select(attrs={"class": "form-select"}),
            "credits": forms.NumberInput(attrs={"class": "form-control", "min": "1", "max": "10"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

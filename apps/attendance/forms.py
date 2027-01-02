from django import forms
from django.utils import timezone

from apps.academics.models import Classroom, Subject
from apps.attendance.models import AttendanceRecord, AttendanceSession


class AttendanceSessionForm(forms.ModelForm):
    class Meta:
        model = AttendanceSession
        fields = ["classroom", "subject", "session_date", "start_time", "end_time", "topic"]
        widgets = {
            "classroom": forms.Select(attrs={"class": "form-select", "id": "id_classroom"}),
            "subject": forms.Select(attrs={"class": "form-select", "id": "id_subject"}),
            "session_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "start_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "end_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "topic": forms.TextInput(attrs={"class": "form-control", "placeholder": "Lecture topic (optional)"}),
        }

    def __init__(self, *args, classrooms_qs=None, subjects_qs=None, **kwargs):
        super().__init__(*args, **kwargs)
        if classrooms_qs is not None:
            self.fields["classroom"].queryset = classrooms_qs
        else:
            self.fields["classroom"].queryset = Classroom.objects.filter(is_active=True)
        if subjects_qs is not None:
            self.fields["subject"].queryset = subjects_qs
        else:
            self.fields["subject"].queryset = Subject.objects.filter(is_active=True)
        if not self.initial.get("session_date"):
            self.initial["session_date"] = timezone.localdate().isoformat()
        if not self.initial.get("start_time"):
            self.initial["start_time"] = timezone.localtime().strftime("%H:%M")

    def clean(self):
        cleaned = super().clean()
        classroom = cleaned.get("classroom")
        subject = cleaned.get("subject")
        if classroom and subject and subject.classroom_id != classroom.id:
            self.add_error("subject", "Selected subject does not belong to the chosen classroom.")
        return cleaned


class AttendanceCorrectionForm(forms.Form):
    status = forms.ChoiceField(
        choices=AttendanceRecord.Status.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    remarks = forms.CharField(
        min_length=5,
        max_length=255,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Mandatory reason for attendance correction (recorded in Audit Log).",
            }
        ),
    )

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class AttendanceSession(models.Model):
    """Represents a single conducted lecture/lab session for a class and subject."""

    classroom = models.ForeignKey(
        "academics.Classroom",
        on_delete=models.PROTECT,
        related_name="attendance_sessions",
    )
    subject = models.ForeignKey(
        "academics.Subject",
        on_delete=models.PROTECT,
        related_name="attendance_sessions",
    )
    academic_year = models.ForeignKey(
        "academics.AcademicYear",
        on_delete=models.PROTECT,
        related_name="attendance_sessions",
    )
    teacher = models.ForeignKey(
        "teachers.Teacher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_sessions",
    )
    session_date = models.DateField(default=timezone.localdate, db_index=True)
    start_time = models.TimeField(default=timezone.localtime)
    end_time = models.TimeField(null=True, blank=True)
    topic = models.CharField(max_length=200, blank=True)
    is_closed = models.BooleanField(default=False, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_sessions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sf_attendance_sessions"
        ordering = ["-session_date", "-start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["classroom", "subject", "session_date", "start_time"],
                name="uniq_session_class_subject_datetime",
            ),
        ]
        indexes = [
            models.Index(fields=["session_date", "classroom"]),
            models.Index(fields=["teacher", "session_date"]),
        ]

    def clean(self):
        if self.subject_id and self.classroom_id and self.subject.classroom_id != self.classroom_id:
            raise ValidationError({"subject": "Selected subject does not belong to this classroom."})
        if self.end_time and self.start_time and self.end_time <= self.start_time:
            raise ValidationError({"end_time": "End time must be after start time."})

    def save(self, *args, **kwargs):
        if self.classroom_id and not self.academic_year_id:
            self.academic_year = self.classroom.academic_year
        if self.subject_id and not self.teacher_id and self.subject.teacher_id:
            self.teacher = self.subject.teacher
        super().save(*args, **kwargs)

    @property
    def present_count(self) -> int:
        return self.records.filter(
            status__in=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE]
        ).count()

    @property
    def absent_count(self) -> int:
        return self.records.filter(status=AttendanceRecord.Status.ABSENT).count()

    @property
    def total_enrolled(self) -> int:
        return self.classroom.students.filter(status="ACTIVE").count()

    def __str__(self) -> str:
        return f"{self.classroom.code} | {self.subject.code} | {self.session_date} {self.start_time:%H:%M}"


class AttendanceRecord(models.Model):
    """Per-student attendance entry within an AttendanceSession."""

    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        LATE = "LATE", "Late"
        EXCUSED = "EXCUSED", "Excused"

    class RecognitionMethod(models.TextChoices):
        FACE = "FACE", "Face Recognition"
        MANUAL = "MANUAL", "Manual Entry"
        IMPORT = "IMPORT", "Batch Import"

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.PROTECT,
        related_name="attendance_records",
    )
    classroom = models.ForeignKey(
        "academics.Classroom",
        on_delete=models.PROTECT,
        related_name="attendance_records",
    )
    subject = models.ForeignKey(
        "academics.Subject",
        on_delete=models.PROTECT,
        related_name="attendance_records",
    )
    session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.CASCADE,
        related_name="records",
    )
    attendance_date = models.DateField(db_index=True)
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PRESENT,
        db_index=True,
    )
    recognition_method = models.CharField(
        max_length=15,
        choices=RecognitionMethod.choices,
        default=RecognitionMethod.MANUAL,
    )
    recognition_score = models.FloatField(
        null=True,
        blank=True,
        help_text="Cosine similarity score for face-recognized entries (0.0 to 1.0).",
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="marked_attendance",
    )
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "sf_attendance_records"
        ordering = ["-attendance_date", "-timestamp"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "student"],
                name="uniq_attendance_student_per_session",
            ),
        ]
        indexes = [
            models.Index(fields=["attendance_date", "status"]),
            models.Index(fields=["student", "subject", "attendance_date"]),
            models.Index(fields=["classroom", "attendance_date"]),
        ]

    def clean(self):
        if self.session_id:
            if self.classroom_id and self.classroom_id != self.session.classroom_id:
                raise ValidationError({"classroom": "Classroom must match the attendance session."})
            if self.subject_id and self.subject_id != self.session.subject_id:
                raise ValidationError({"subject": "Subject must match the attendance session."})
        if self.student_id and self.classroom_id and self.student.classroom_id != self.classroom_id:
            raise ValidationError({"student": "Student is not enrolled in this classroom."})

    def save(self, *args, **kwargs):
        if self.session_id:
            self.classroom_id = self.session.classroom_id
            self.subject_id = self.session.subject_id
            self.attendance_date = self.session.session_date
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.student.roll_number} - {self.subject.code} ({self.attendance_date}): {self.status}"

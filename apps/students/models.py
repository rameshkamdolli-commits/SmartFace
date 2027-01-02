from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Student(models.Model):
    """Student academic profile. Biometric face embeddings are stored separately."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"
        GRADUATED = "GRADUATED", "Graduated"
        SUSPENDED = "SUSPENDED", "Suspended"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profile",
    )
    student_id = models.CharField(max_length=30, unique=True, db_index=True)
    full_name = models.CharField(max_length=150, db_index=True)
    roll_number = models.CharField(max_length=30, db_index=True)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True)
    classroom = models.ForeignKey(
        "academics.Classroom",
        on_delete=models.PROTECT,
        related_name="students",
    )
    department = models.CharField(max_length=100, db_index=True)
    academic_year = models.ForeignKey(
        "academics.AcademicYear",
        on_delete=models.PROTECT,
        related_name="students",
    )
    profile_photo = models.ImageField(
        upload_to="student_photos/",
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    # Biometric privacy & consent tracking
    biometric_consent = models.BooleanField(default=False)
    consent_given_at = models.DateTimeField(null=True, blank=True)
    consent_recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="consents_recorded",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sf_students"
        ordering = ["classroom", "roll_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["classroom", "roll_number"],
                name="uniq_student_roll_in_classroom",
            ),
        ]
        indexes = [
            models.Index(fields=["classroom", "status"]),
            models.Index(fields=["department", "academic_year"]),
        ]

    @property
    def is_active(self) -> bool:
        return self.status == self.Status.ACTIVE

    @property
    def active_embedding_count(self) -> int:
        return self.face_embeddings.filter(
            is_active=True,
            expires_at__gt=timezone.now(),
        ).count()

    @property
    def is_face_registered(self) -> bool:
        return self.active_embedding_count > 0

    def clean(self):
        if self.classroom_id and self.academic_year_id:
            if self.classroom.academic_year_id != self.academic_year_id:
                raise ValidationError(
                    {"academic_year": "Academic year must match the selected classroom's academic year."}
                )

    def save(self, *args, **kwargs):
        if self.classroom_id and not self.department:
            self.department = self.classroom.department
        if self.classroom_id and not self.academic_year_id:
            self.academic_year = self.classroom.academic_year
        super().save(*args, **kwargs)
        # Keep StudentEnrollment in sync for current classroom & academic year
        if self.classroom_id and self.academic_year_id:
            StudentEnrollment.objects.update_or_create(
                student=self,
                classroom=self.classroom,
                academic_year=self.academic_year,
                defaults={
                    "roll_number": self.roll_number,
                    "is_active": self.status == self.Status.ACTIVE,
                },
            )

    def __str__(self) -> str:
        return f"{self.full_name} ({self.roll_number} - {self.student_id})"


class StudentEnrollment(models.Model):
    """Historical mapping of students to classrooms per academic year."""

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    classroom = models.ForeignKey(
        "academics.Classroom",
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    academic_year = models.ForeignKey(
        "academics.AcademicYear",
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    roll_number = models.CharField(max_length=30)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "sf_student_enrollments"
        ordering = ["-academic_year__start_date", "roll_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "classroom", "academic_year"],
                name="uniq_student_enrollment",
            ),
            models.UniqueConstraint(
                fields=["classroom", "academic_year", "roll_number"],
                name="uniq_enrollment_roll_per_class_year",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.student.full_name} @ {self.classroom.code} ({self.academic_year.name})"

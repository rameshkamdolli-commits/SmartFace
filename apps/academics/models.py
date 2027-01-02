from django.core.exceptions import ValidationError
from django.db import models


class AcademicYear(models.Model):
    """Represents a college academic year, e.g., 2026-2027."""

    name = models.CharField(max_length=32, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sf_academic_years"
        ordering = ["-start_date"]

    def clean(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError({"end_date": "End date must be after start date."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        if self.is_current:
            AcademicYear.objects.exclude(pk=self.pk).filter(is_current=True).update(is_current=False)

    def __str__(self) -> str:
        return self.name


class Classroom(models.Model):
    """Represents a class/section such as BCA Sem 6 - Section A."""

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=30)
    department = models.CharField(max_length=100, db_index=True)
    semester = models.PositiveSmallIntegerField(default=1)
    section = models.CharField(max_length=10, default="A")
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.PROTECT,
        related_name="classrooms",
    )
    class_teacher = models.ForeignKey(
        "teachers.Teacher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="homeroom_classes",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sf_classrooms"
        ordering = ["department", "semester", "section"]
        constraints = [
            models.UniqueConstraint(
                fields=["code", "academic_year"],
                name="uniq_classroom_code_year",
            ),
        ]
        indexes = [
            models.Index(fields=["department", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Subject(models.Model):
    """Represents a course/subject taught in a classroom by a teacher."""

    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30)
    classroom = models.ForeignKey(
        Classroom,
        on_delete=models.CASCADE,
        related_name="subjects",
    )
    teacher = models.ForeignKey(
        "teachers.Teacher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subjects",
    )
    credits = models.PositiveSmallIntegerField(default=4)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sf_subjects"
        ordering = ["code", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["code", "classroom"],
                name="uniq_subject_code_classroom",
            ),
        ]
        indexes = [
            models.Index(fields=["classroom", "is_active"]),
            models.Index(fields=["teacher", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.code} - {self.name} ({self.classroom.code})"

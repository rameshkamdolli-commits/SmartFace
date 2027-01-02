from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    """Custom user model with role-based access control."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        TEACHER = "TEACHER", "Teacher"
        STUDENT = "STUDENT", "Student"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
    )
    phone_number = models.CharField(max_length=20, blank=True)
    email = models.EmailField(unique=True, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sf_users"
        ordering = ["username"]
        indexes = [
            models.Index(fields=["role", "is_active"]),
        ]

    def __str__(self) -> str:
        full = self.get_full_name().strip()
        return f"{full or self.username} ({self.get_role_display()})"

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_teacher_role(self) -> bool:
        return self.role == self.Role.TEACHER

    @property
    def is_student_role(self) -> bool:
        return self.role == self.Role.STUDENT

    def save(self, *args, **kwargs):
        if self.email == "":
            self.email = None
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)


class AuditLog(models.Model):
    """Immutable audit trail for security, biometric, and attendance changes."""

    class Action(models.TextChoices):
        LOGIN = "LOGIN", "User Login"
        LOGOUT = "LOGOUT", "User Logout"
        USER_CREATE = "USER_CREATE", "User Created"
        USER_UPDATE = "USER_UPDATE", "User Updated"
        STUDENT_CREATE = "STUDENT_CREATE", "Student Created"
        STUDENT_UPDATE = "STUDENT_UPDATE", "Student Updated"
        STUDENT_DEACTIVATE = "STUDENT_DEACTIVATE", "Student Deactivated"
        STUDENT_IMPORT = "STUDENT_IMPORT", "Students Imported"
        FACE_ENROLL = "FACE_ENROLL", "Face Registered"
        FACE_REENROLL = "FACE_REENROLL", "Face Re-registered"
        FACE_DELETE = "FACE_DELETE", "Biometric Data Deleted"
        ATTENDANCE_CREATE = "ATTENDANCE_CREATE", "Attendance Marked"
        ATTENDANCE_UPDATE = "ATTENDANCE_UPDATE", "Attendance Corrected"
        SESSION_CREATE = "SESSION_CREATE", "Attendance Session Created"
        SESSION_CLOSE = "SESSION_CLOSE", "Attendance Session Closed"
        SETTINGS_UPDATE = "SETTINGS_UPDATE", "System Settings Updated"
        REPORT_EXPORT = "REPORT_EXPORT", "Report Exported"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=40, choices=Action.choices, db_index=True)
    target_model = models.CharField(max_length=64, blank=True, db_index=True)
    target_id = models.CharField(max_length=64, blank=True)
    description = models.TextField()
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "sf_audit_logs"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["action", "timestamp"]),
            models.Index(fields=["target_model", "target_id"]),
        ]

    def __str__(self) -> str:
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {self.action} by {self.actor or 'System'}"


def log_audit(
    request=None,
    *,
    actor=None,
    action: str,
    description: str,
    target_model: str = "",
    target_id: str | int = "",
    old_value=None,
    new_value=None,
) -> AuditLog:
    """Helper to safely record audit log entries."""
    ip = None
    if request is not None:
        if actor is None and getattr(request, "user", None) and request.user.is_authenticated:
            actor = request.user
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        target_model=target_model,
        target_id=str(target_id) if target_id != "" else "",
        description=description,
        old_value=old_value,
        new_value=new_value,
        ip_address=ip or None,
    )


class SystemSetting(models.Model):
    """Singleton configuration table editable by Admins from the dashboard."""

    institution_name = models.CharField(max_length=150, default="SmartFace College of Technology")
    cosine_threshold = models.FloatField(
        default=0.363,
        help_text="Minimum cosine similarity (0.20–0.85) required to accept a face match.",
    )
    duplicate_match_threshold = models.FloatField(
        default=0.50,
        help_text="Similarity threshold to warn/prevent enrolling the same face under two students.",
    )
    attendance_warning_threshold = models.FloatField(
        default=75.0,
        help_text="Students below this attendance percentage receive a low-attendance warning.",
    )
    embedding_retention_days = models.PositiveIntegerField(
        default=365,
        help_text="Number of days biometric face embeddings are retained before expiration.",
    )
    min_face_captures = models.PositiveSmallIntegerField(default=3)
    max_face_captures = models.PositiveSmallIntegerField(default=5)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="settings_updates",
    )

    class Meta:
        db_table = "sf_system_settings"
        verbose_name = "System Setting"
        verbose_name_plural = "System Settings"

    def clean(self):
        if not (0.20 <= self.cosine_threshold <= 0.85):
            raise ValidationError({"cosine_threshold": "Threshold must be between 0.20 and 0.85."})
        if not (0.25 <= self.duplicate_match_threshold <= 0.90):
            raise ValidationError(
                {"duplicate_match_threshold": "Duplicate threshold must be between 0.25 and 0.90."}
            )
        if not (0.0 <= self.attendance_warning_threshold <= 100.0):
            raise ValidationError(
                {"attendance_warning_threshold": "Warning threshold must be between 0 and 100."}
            )
        if self.min_face_captures < 1 or self.max_face_captures < self.min_face_captures:
            raise ValidationError(
                {"max_face_captures": "Max captures must be >= min captures (at least 1)."}
            )
        if self.embedding_retention_days < 30:
            raise ValidationError(
                {"embedding_retention_days": "Retention days must be at least 30 days."}
            )

    def save(self, *args, **kwargs):
        self.pk = 1
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls) -> "SystemSetting":
        obj, _ = cls.objects.get_or_create(
            pk=1,
            defaults={
                "cosine_threshold": settings.SMARTFACE_COSINE_THRESHOLD,
                "duplicate_match_threshold": settings.SMARTFACE_DUPLICATE_MATCH_THRESHOLD,
                "attendance_warning_threshold": settings.SMARTFACE_ATTENDANCE_WARNING_THRESHOLD,
                "embedding_retention_days": settings.SMARTFACE_EMBEDDING_RETENTION_DAYS,
                "min_face_captures": settings.SMARTFACE_MIN_CAPTURES,
                "max_face_captures": settings.SMARTFACE_MAX_CAPTURES,
            },
        )
        return obj

    def __str__(self) -> str:
        return f"Settings ({self.institution_name})"

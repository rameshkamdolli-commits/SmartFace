from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


def default_expiry():
    return timezone.now() + timedelta(days=settings.SMARTFACE_EMBEDDING_RETENTION_DAYS)


class FaceEmbedding(models.Model):
    """
    Stores numerical face feature vectors (embeddings) separately from student profiles.
    No raw webcam videos or plain face capture images are persisted here.

    Storage note:
    - Vectors are L2-normalized 128-D float32 arrays (512 bytes raw).
    - If SMARTFACE_BIOMETRIC_ENCRYPTION_KEY is configured, vectors are Fernet-encrypted
      before writing to MySQL and decrypted only inside the server-side matcher.
    - Otherwise, vectors are stored as raw binary float32 blobs protected by database
      permissions and strict role-based application access controls.
    """

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="face_embeddings",
    )
    embedding_data = models.BinaryField()
    is_encrypted = models.BooleanField(default=False)
    embedding_dim = models.PositiveSmallIntegerField(default=128)
    model_name = models.CharField(max_length=64, default="SFace-2021dec")
    detection_score = models.FloatField(default=0.0)
    quality_score = models.FloatField(default=0.0)
    consented = models.BooleanField(default=True)
    captured_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="captured_embeddings",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField(default=default_expiry, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "sf_face_embeddings"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["student", "is_active", "expires_at"]),
        ]

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at

    def __str__(self) -> str:
        status = "Active" if (self.is_active and not self.is_expired) else "Inactive/Expired"
        return f"Embedding #{self.pk} for {self.student.student_id} [{self.model_name}, {status}]"

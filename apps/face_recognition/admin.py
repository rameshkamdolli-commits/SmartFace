from django.contrib import admin

from apps.face_recognition.models import FaceEmbedding


@admin.register(FaceEmbedding)
class FaceEmbeddingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "model_name",
        "embedding_dim",
        "detection_score",
        "quality_score",
        "is_encrypted",
        "is_active",
        "expires_at",
    )
    list_filter = ("is_active", "is_encrypted", "model_name")
    search_fields = ("student__student_id", "student__full_name")
    exclude = ("embedding_data",)  # Never render raw biometric vector in admin UI

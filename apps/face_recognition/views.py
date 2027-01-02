from datetime import timedelta

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import AuditLog, SystemSetting, log_audit
from apps.accounts.permissions import (
    get_teacher_profile,
    teacher_can_access_classroom,
    teacher_or_admin_required,
)
from apps.face_recognition.engine import models_available
from apps.face_recognition.models import FaceEmbedding
from apps.students.models import Student


@teacher_or_admin_required
def registration_hub(request):
    """Overview of face registration status and biometric retention controls."""
    qs = Student.objects.select_related("classroom", "academic_year").filter(status="ACTIVE").annotate(
        embed_count=Count(
            "face_embeddings",
            filter=Q(face_embeddings__is_active=True, face_embeddings__expires_at__gt=timezone.now()),
        )
    )
    if request.user.role == "TEACHER" and not request.user.is_superuser:
        teacher = get_teacher_profile(request.user)
        qs = (
            qs.filter(Q(classroom__class_teacher=teacher) | Q(classroom__subjects__teacher=teacher)).distinct()
            if teacher
            else qs.none()
        )

    status_filter = request.GET.get("filter", "").strip()
    if status_filter == "registered":
        qs = qs.filter(embed_count__gt=0)
    elif status_filter == "pending":
        qs = qs.filter(embed_count=0)

    ai_status = models_available()
    cfg = SystemSetting.get_solo()
    return render(
        request,
        "attendance/face_registration_hub.html",
        {
            "students": qs,
            "ai_status": ai_status,
            "cfg": cfg,
            "selected_filter": status_filter,
        },
    )


@teacher_or_admin_required
def register_student_face(request, student_id):
    """Dedicated webcam face registration page for a specific student."""
    student = get_object_or_404(Student.objects.select_related("classroom", "academic_year"), pk=student_id)
    if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, student.classroom):
        messages.error(request, "You do not have permission to register faces for this class.")
        return redirect("face_recognition:hub")

    cfg = SystemSetting.get_solo()
    ai_status = models_available()
    active_count = student.active_embedding_count
    embeddings = student.face_embeddings.filter(is_active=True).order_by("-created_at")

    return render(
        request,
        "attendance/face_register.html",
        {
            "student": student,
            "cfg": cfg,
            "ai_status": ai_status,
            "active_count": active_count,
            "embeddings": embeddings,
        },
    )


@teacher_or_admin_required
def delete_student_biometrics(request, student_id):
    """Permanently delete a student's biometric embeddings (GDPR / privacy right to erasure)."""
    student = get_object_or_404(Student, pk=student_id)
    if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, student.classroom):
        messages.error(request, "You do not have permission to delete biometric data for this student.")
        return redirect("face_recognition:hub")

    if request.method == "POST":
        count, _ = student.face_embeddings.all().delete()
        student.biometric_consent = False
        student.consent_given_at = None
        student.consent_recorded_by = None
        student.save(update_fields=["biometric_consent", "consent_given_at", "consent_recorded_by", "updated_at"])
        log_audit(
            request,
            action=AuditLog.Action.FACE_DELETE,
            target_model="Student",
            target_id=student.pk,
            description=f"Deleted {count} biometric face embedding(s) for {student.full_name} ({student.student_id}).",
        )
        messages.warning(
            request,
            f"Deleted {count} biometric record(s) and revoked enrollment consent for {student.full_name}.",
        )
    return redirect("face_recognition:register", student_id=student.pk)

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from apps.accounts.models import AuditLog, log_audit
from apps.accounts.permissions import (
    IsAdminOrTeacher,
    get_student_profile,
    get_teacher_profile,
)
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.attendance.serializers import AttendanceRecordSerializer, AttendanceSessionSerializer


class AttendanceSessionViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceSessionSerializer
    permission_classes = [IsAdminOrTeacher]
    filterset_fields = ["classroom", "subject", "session_date", "is_closed"]
    search_fields = ["classroom__code", "subject__code", "topic"]

    def get_queryset(self):
        qs = AttendanceSession.objects.select_related("classroom", "subject", "teacher", "academic_year")
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        user = self.request.user
        if user.role == "TEACHER" and not user.is_superuser:
            teacher = get_teacher_profile(user)
            if not teacher:
                return qs.none()
            return qs.filter(Q(classroom__class_teacher=teacher) | Q(subject__teacher=teacher)).distinct()
        return qs

    def perform_create(self, serializer):
        cls = serializer.validated_data["classroom"]
        session = serializer.save(academic_year=cls.academic_year, created_by=self.request.user)
        log_audit(
            self.request,
            action=AuditLog.Action.SESSION_CREATE,
            target_model="AttendanceSession",
            target_id=session.pk,
            description=f"API created session {session}.",
        )


class AttendanceRecordViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceRecordSerializer
    filterset_fields = ["classroom", "subject", "session", "attendance_date", "status", "recognition_method"]
    search_fields = ["student__student_id", "student__full_name", "student__roll_number"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [IsAdminOrTeacher()]

    def get_queryset(self):
        qs = AttendanceRecord.objects.select_related("student", "classroom", "subject", "session")
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        user = self.request.user
        if user.is_superuser or user.role == "ADMIN":
            return qs
        if user.role == "TEACHER":
            teacher = get_teacher_profile(user)
            if not teacher:
                return qs.none()
            return qs.filter(Q(classroom__class_teacher=teacher) | Q(subject__teacher=teacher)).distinct()
        # Students strictly see ONLY their own records!
        student = get_student_profile(user)
        return qs.filter(student=student) if student else qs.none()

    def perform_create(self, serializer):
        session = serializer.validated_data["session"]
        record = serializer.save(
            classroom=session.classroom,
            subject=session.subject,
            attendance_date=session.session_date,
            marked_by=self.request.user,
        )
        log_audit(
            self.request,
            action=AuditLog.Action.ATTENDANCE_CREATE,
            target_model="AttendanceRecord",
            target_id=record.pk,
            description=f"API marked {record.student.student_id} as {record.status}.",
        )

    def perform_update(self, serializer):
        old_status = self.get_object().status
        record = serializer.save(marked_by=self.request.user)
        log_audit(
            self.request,
            action=AuditLog.Action.ATTENDANCE_UPDATE,
            target_model="AttendanceRecord",
            target_id=record.pk,
            description=f"API corrected {record.student.student_id}: {old_status} -> {record.status}.",
            old_value={"status": old_status},
            new_value={"status": record.status, "remarks": record.remarks},
        )

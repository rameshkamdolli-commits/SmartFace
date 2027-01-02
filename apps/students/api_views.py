from django.db.models import Q
from rest_framework import viewsets

from apps.accounts.permissions import (
    IsAdminOrTeacher,
    IsAdminRole,
    get_student_profile,
    get_teacher_profile,
)
from apps.students.models import Student
from apps.students.serializers import StudentSerializer


class StudentViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSerializer
    filterset_fields = ["classroom", "department", "academic_year", "status", "biometric_consent"]
    search_fields = ["student_id", "full_name", "roll_number", "email"]
    ordering_fields = ["roll_number", "full_name", "created_at"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAdminRole()]
        return [IsAdminOrTeacher()]

    def get_queryset(self):
        qs = Student.objects.select_related("classroom", "academic_year")
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        user = self.request.user
        if user.is_superuser or user.role == "ADMIN":
            return qs
        if user.role == "TEACHER":
            teacher = get_teacher_profile(user)
            if not teacher:
                return qs.none()
            return qs.filter(
                Q(classroom__class_teacher=teacher) | Q(classroom__subjects__teacher=teacher)
            ).distinct()
        student = get_student_profile(user)
        return qs.filter(pk=student.pk) if student else qs.none()

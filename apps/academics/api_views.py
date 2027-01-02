from django.db.models import Count, Q
from rest_framework import viewsets

from apps.academics.models import AcademicYear, Classroom, Subject
from apps.academics.serializers import (
    AcademicYearSerializer,
    ClassroomSerializer,
    SubjectSerializer,
)
from apps.accounts.permissions import IsAdminOrTeacher, IsAdminRole, get_teacher_profile


class AcademicYearViewSet(viewsets.ModelViewSet):
    queryset = AcademicYear.objects.all()
    serializer_class = AcademicYearSerializer
    filterset_fields = ["is_current", "is_active"]
    search_fields = ["name"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAdminOrTeacher()]
        return [IsAdminRole()]


class ClassroomViewSet(viewsets.ModelViewSet):
    serializer_class = ClassroomSerializer
    filterset_fields = ["department", "academic_year", "is_active"]
    search_fields = ["name", "code", "department"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAdminOrTeacher()]
        return [IsAdminRole()]

    def get_queryset(self):
        qs = Classroom.objects.select_related("academic_year", "class_teacher").annotate(
            student_count=Count("students", filter=Q(students__status="ACTIVE"))
        )
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        user = self.request.user
        if user.role == "TEACHER" and not user.is_superuser:
            teacher = get_teacher_profile(user)
            if teacher:
                return qs.filter(Q(class_teacher=teacher) | Q(subjects__teacher=teacher)).distinct()
            return qs.none()
        return qs


class SubjectViewSet(viewsets.ModelViewSet):
    serializer_class = SubjectSerializer
    filterset_fields = ["classroom", "teacher", "is_active"]
    search_fields = ["name", "code"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAdminOrTeacher()]
        return [IsAdminRole()]

    def get_queryset(self):
        qs = Subject.objects.select_related("classroom", "teacher")
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        user = self.request.user
        if user.role == "TEACHER" and not user.is_superuser:
            teacher = get_teacher_profile(user)
            if teacher:
                return qs.filter(Q(teacher=teacher) | Q(classroom__class_teacher=teacher)).distinct()
            return qs.none()
        return qs

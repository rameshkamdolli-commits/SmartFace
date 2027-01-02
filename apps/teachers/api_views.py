from rest_framework import viewsets

from apps.accounts.permissions import IsAdminOrTeacher, IsAdminRole
from apps.teachers.models import Teacher
from apps.teachers.serializers import TeacherSerializer


class TeacherViewSet(viewsets.ModelViewSet):
    queryset = Teacher.objects.select_related("user").all()
    serializer_class = TeacherSerializer
    filterset_fields = ["department", "is_active"]
    search_fields = ["employee_id", "full_name", "email", "department"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAdminOrTeacher()]
        return [IsAdminRole()]

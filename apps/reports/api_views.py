from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Classroom
from apps.accounts.permissions import IsAdminOrTeacher, get_teacher_profile
from apps.reports.services import build_report_data, resolve_date_range


class AttendanceReportAPIView(APIView):
    permission_classes = [IsAdminOrTeacher]

    @extend_schema(responses={200: dict})
    def get(self, request):
        classrooms = Classroom.objects.filter(is_active=True)
        if request.user.role == "TEACHER" and not request.user.is_superuser:
            teacher = get_teacher_profile(request.user)
            classrooms = (
                classrooms.filter(Q(class_teacher=teacher) | Q(subjects__teacher=teacher)).distinct()
                if teacher
                else classrooms.none()
            )
        report_type = request.GET.get("type", "monthly")
        start_date, end_date = resolve_date_range(
            report_type,
            request.GET.get("start_date", ""),
            request.GET.get("end_date", ""),
        )
        data = build_report_data(
            report_type=report_type,
            start_date=start_date,
            end_date=end_date,
            classroom_id=request.GET.get("classroom") or None,
            subject_id=request.GET.get("subject") or None,
            student_id=request.GET.get("student") or None,
            status_filter=request.GET.get("status", ""),
            allowed_classrooms=classrooms,
        )
        return Response(
            {
                "success": True,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "summary": data["summary"],
                "student_summary": data["student_summary"],
                "low_attendance_students": data["low_attendance_students"],
                "subject_summary": data["subject_summary"],
            }
        )

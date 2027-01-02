from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Classroom
from apps.accounts.permissions import IsAdminRole, get_student_profile, get_teacher_profile
from apps.attendance.models import AttendanceRecord
from apps.attendance.services import calculate_percentage, get_student_attendance_summary
from apps.students.models import Student


class AdminChartsAPIView(APIView):
    """Real database chart series for Admin Dashboard Chart.js widgets."""

    permission_classes = [IsAdminRole]

    @extend_schema(responses={200: dict})
    def get(self, request):
        today = timezone.localdate()

        # 1. Daily attendance trend (last 14 days)
        start_daily = today - timedelta(days=13)
        daily_rows = (
            AttendanceRecord.objects.filter(attendance_date__gte=start_daily)
            .values("attendance_date")
            .annotate(
                present=Count("id", filter=Q(status__in=["PRESENT", "LATE"])),
                absent=Count("id", filter=Q(status="ABSENT")),
            )
            .order_by("attendance_date")
        )
        daily_map = {r["attendance_date"]: r for r in daily_rows}
        daily_labels, daily_present, daily_absent = [], [], []
        for i in range(14):
            d = start_daily + timedelta(days=i)
            daily_labels.append(d.strftime("%d %b"))
            row = daily_map.get(d)
            daily_present.append(row["present"] if row else 0)
            daily_absent.append(row["absent"] if row else 0)

        # 2. Monthly trend (last 6 months)
        monthly_rows = (
            AttendanceRecord.objects.annotate(month=TruncMonth("attendance_date"))
            .values("month")
            .annotate(
                total=Count("id"),
                present=Count("id", filter=Q(status__in=["PRESENT", "LATE"])),
            )
            .order_by("month")
        )
        monthly_labels = [r["month"].strftime("%b %Y") for r in monthly_rows if r["month"]]
        monthly_pct = [calculate_percentage(r["present"], r["total"]) for r in monthly_rows if r["month"]]

        # 3. Class-wise comparison
        class_rows = (
            Classroom.objects.filter(is_active=True)
            .annotate(
                total=Count("attendance_records"),
                present=Count(
                    "attendance_records",
                    filter=Q(attendance_records__status__in=["PRESENT", "LATE"]),
                ),
            )
            .order_by("code")
        )
        class_labels = [c.code for c in class_rows]
        class_pct = [calculate_percentage(c.present, c.total) for c in class_rows]

        # 4. Attendance percentage distribution buckets
        buckets = {"90-100%": 0, "75-89%": 0, "50-74%": 0, "Below 50%": 0}
        stud_stats = Student.objects.filter(status="ACTIVE").annotate(
            total=Count("attendance_records"),
            present=Count(
                "attendance_records",
                filter=Q(attendance_records__status__in=["PRESENT", "LATE"]),
            ),
        )
        for st in stud_stats:
            if st.total == 0:
                continue
            p = calculate_percentage(st.present, st.total)
            if p >= 90:
                buckets["90-100%"] += 1
            elif p >= 75:
                buckets["75-89%"] += 1
            elif p >= 50:
                buckets["50-74%"] += 1
            else:
                buckets["Below 50%"] += 1

        return Response(
            {
                "daily": {
                    "labels": daily_labels,
                    "present": daily_present,
                    "absent": daily_absent,
                },
                "monthly": {
                    "labels": monthly_labels,
                    "percentages": monthly_pct,
                },
                "classwise": {
                    "labels": class_labels,
                    "percentages": class_pct,
                },
                "distribution": {
                    "labels": list(buckets.keys()),
                    "counts": list(buckets.values()),
                },
            }
        )


class StudentChartsAPIView(APIView):
    """Real database chart series scoped strictly to the logged-in student."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: dict})
    def get(self, request):
        student = get_student_profile(request.user)
        if not student:
            return Response({"subjects": {"labels": [], "percentages": []}, "monthly": {"labels": [], "present": [], "absent": []}})

        summary = get_student_attendance_summary(student)
        monthly_rows = (
            AttendanceRecord.objects.filter(student=student)
            .annotate(month=TruncMonth("attendance_date"))
            .values("month")
            .annotate(
                present=Count("id", filter=Q(status__in=["PRESENT", "LATE"])),
                absent=Count("id", filter=Q(status="ABSENT")),
            )
            .order_by("month")
        )
        return Response(
            {
                "subjects": {
                    "labels": [s["subject_code"] for s in summary["subject_breakdown"]],
                    "percentages": [s["percentage"] for s in summary["subject_breakdown"]],
                },
                "monthly": {
                    "labels": [r["month"].strftime("%b %Y") for r in monthly_rows if r["month"]],
                    "present": [r["present"] for r in monthly_rows if r["month"]],
                    "absent": [r["absent"] for r in monthly_rows if r["month"]],
                },
            }
        )

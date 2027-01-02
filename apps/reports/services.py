"""Real database query services for SmartFace attendance reports."""
from __future__ import annotations

from datetime import date, timedelta

from django.db.models import Count, Q
from django.utils import timezone

from apps.accounts.models import SystemSetting
from apps.attendance.models import AttendanceRecord
from apps.attendance.services import calculate_percentage
from apps.students.models import Student


def resolve_date_range(report_type: str, start_str: str = "", end_str: str = ""):
    today = timezone.localdate()
    if start_str and end_str:
        try:
            return date.fromisoformat(start_str), date.fromisoformat(end_str)
        except ValueError:
            pass
    if report_type == "daily":
        d = date.fromisoformat(start_str) if start_str else today
        return d, d
    if report_type == "weekly":
        return today - timedelta(days=6), today
    if report_type == "monthly":
        return today.replace(day=1), today
    return today - timedelta(days=29), today


def build_report_data(
    *,
    report_type: str = "date_range",
    start_date=None,
    end_date=None,
    classroom_id=None,
    subject_id=None,
    student_id=None,
    status_filter: str = "",
    allowed_classrooms=None,
) -> dict:
    """Return structured report rows, student percentage summary, and KPI totals."""
    qs = AttendanceRecord.objects.select_related(
        "student", "classroom", "subject", "session", "marked_by"
    )
    if allowed_classrooms is not None:
        qs = qs.filter(classroom__in=allowed_classrooms)
    if start_date:
        qs = qs.filter(attendance_date__gte=start_date)
    if end_date:
        qs = qs.filter(attendance_date__lte=end_date)
    if classroom_id:
        qs = qs.filter(classroom_id=classroom_id)
    if subject_id:
        qs = qs.filter(subject_id=subject_id)
    if student_id:
        qs = qs.filter(student_id=student_id)
    if status_filter:
        qs = qs.filter(status=status_filter)

    qs = qs.order_by("-attendance_date", "classroom__code", "student__roll_number")

    total_records = qs.count()
    present_count = qs.filter(status="PRESENT").count()
    late_count = qs.filter(status="LATE").count()
    absent_count = qs.filter(status="ABSENT").count()
    excused_count = qs.filter(status="EXCUSED").count()

    warning_threshold = SystemSetting.get_solo().attendance_warning_threshold

    # Student-wise aggregated percentages over the filtered scope
    student_agg = (
        qs.values(
            "student__id",
            "student__student_id",
            "student__roll_number",
            "student__full_name",
            "classroom__code",
        )
        .annotate(
            total=Count("id"),
            present=Count("id", filter=Q(status__in=["PRESENT", "LATE"])),
            absent=Count("id", filter=Q(status="ABSENT")),
            late=Count("id", filter=Q(status="LATE")),
            excused=Count("id", filter=Q(status="EXCUSED")),
        )
        .order_by("classroom__code", "student__roll_number")
    )

    student_summary = []
    low_attendance_students = []
    for row in student_agg:
        pct = calculate_percentage(row["present"], row["total"])
        entry = {
            "student_pk": row["student__id"],
            "student_id": row["student__student_id"],
            "roll_number": row["student__roll_number"],
            "full_name": row["student__full_name"],
            "classroom_code": row["classroom__code"],
            "total": row["total"],
            "present": row["present"],
            "absent": row["absent"],
            "late": row["late"],
            "excused": row["excused"],
            "percentage": pct,
            "is_low": row["total"] > 0 and pct < warning_threshold,
        }
        student_summary.append(entry)
        if entry["is_low"]:
            low_attendance_students.append(entry)

    # Subject-wise aggregated summary
    subject_agg = (
        qs.values("subject__code", "subject__name", "classroom__code")
        .annotate(
            total=Count("id"),
            present=Count("id", filter=Q(status__in=["PRESENT", "LATE"])),
            absent=Count("id", filter=Q(status="ABSENT")),
        )
        .order_by("classroom__code", "subject__code")
    )
    subject_summary = [
        {
            "subject_code": r["subject__code"],
            "subject_name": r["subject__name"],
            "classroom_code": r["classroom__code"],
            "total": r["total"],
            "present": r["present"],
            "absent": r["absent"],
            "percentage": calculate_percentage(r["present"], r["total"]),
        }
        for r in subject_agg
    ]

    return {
        "records": qs,
        "summary": {
            "total": total_records,
            "present": present_count,
            "late": late_count,
            "absent": absent_count,
            "excused": excused_count,
            "percentage": calculate_percentage(present_count + late_count, total_records),
            "warning_threshold": warning_threshold,
        },
        "student_summary": student_summary,
        "low_attendance_students": low_attendance_students,
        "subject_summary": subject_summary,
    }

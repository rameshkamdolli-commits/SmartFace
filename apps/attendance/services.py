"""Reusable attendance calculation and session services."""
from __future__ import annotations

from django.db.models import Count, Q

from apps.accounts.models import SystemSetting
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.students.models import Student


def calculate_percentage(present_count: int, total_count: int) -> float:
    """
    Official formula:
    Attendance Percentage = (Present Sessions / Total Conducted Sessions) * 100
    """
    if total_count <= 0:
        return 0.0
    return round((present_count / total_count) * 100.0, 2)


def get_student_attendance_summary(student: Student, start_date=None, end_date=None) -> dict:
    """Calculate overall and subject-wise real attendance stats for a student."""
    qs = AttendanceRecord.objects.filter(student=student)
    if start_date:
        qs = qs.filter(attendance_date__gte=start_date)
    if end_date:
        qs = qs.filter(attendance_date__lte=end_date)

    total = qs.count()
    present = qs.filter(status=AttendanceRecord.Status.PRESENT).count()
    late = qs.filter(status=AttendanceRecord.Status.LATE).count()
    absent = qs.filter(status=AttendanceRecord.Status.ABSENT).count()
    excused = qs.filter(status=AttendanceRecord.Status.EXCUSED).count()

    effective_present = present + late
    pct = calculate_percentage(effective_present, total)
    warning_threshold = SystemSetting.get_solo().attendance_warning_threshold

    # Subject-wise breakdown
    subj_rows = (
        qs.values("subject__id", "subject__code", "subject__name")
        .annotate(
            total=Count("id"),
            present=Count("id", filter=Q(status__in=["PRESENT", "LATE"])),
            absent=Count("id", filter=Q(status="ABSENT")),
            late=Count("id", filter=Q(status="LATE")),
        )
        .order_by("subject__code")
    )
    subject_breakdown = []
    for row in subj_rows:
        spct = calculate_percentage(row["present"], row["total"])
        subject_breakdown.append(
            {
                "subject_id": row["subject__id"],
                "subject_code": row["subject__code"],
                "subject_name": row["subject__name"],
                "total": row["total"],
                "present": row["present"],
                "absent": row["absent"],
                "late": row["late"],
                "percentage": spct,
                "low_attendance": row["total"] > 0 and spct < warning_threshold,
            }
        )

    return {
        "total": total,
        "present": present,
        "late": late,
        "absent": absent,
        "excused": excused,
        "effective_present": effective_present,
        "percentage": pct,
        "warning_threshold": warning_threshold,
        "low_attendance": total > 0 and pct < warning_threshold,
        "subject_breakdown": subject_breakdown,
    }


def finalize_session_absences(session: AttendanceSession, marked_by=None) -> int:
    """
    When closing a session, mark any active classroom students who do not yet
    have a record for this session as ABSENT.
    """
    existing_ids = set(session.records.values_list("student_id", flat=True))
    missing_students = session.classroom.students.filter(status="ACTIVE").exclude(id__in=existing_ids)
    created = 0
    for student in missing_students:
        _, was_created = AttendanceRecord.objects.get_or_create(
            session=session,
            student=student,
            defaults={
                "classroom": session.classroom,
                "subject": session.subject,
                "attendance_date": session.session_date,
                "status": AttendanceRecord.Status.ABSENT,
                "recognition_method": AttendanceRecord.RecognitionMethod.MANUAL,
                "marked_by": marked_by,
                "remarks": "Marked absent upon session close",
            },
        )
        if was_created:
            created += 1
    return created

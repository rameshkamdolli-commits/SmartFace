from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.utils import timezone

from apps.academics.models import Classroom, Subject
from apps.accounts.models import AuditLog, SystemSetting
from apps.accounts.permissions import get_student_profile, get_teacher_profile
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.attendance.services import calculate_percentage, get_student_attendance_summary
from apps.face_recognition.engine import models_available
from apps.students.models import Student
from apps.teachers.models import Teacher


@login_required
def dashboard_home(request):
    user = request.user
    if user.is_superuser or user.role == "ADMIN":
        return admin_dashboard(request)
    if user.role == "TEACHER":
        return teacher_dashboard(request)
    return student_dashboard(request)


def admin_dashboard(request):
    today = timezone.localdate()
    total_students = Student.objects.filter(status="ACTIVE").count()
    total_teachers = Teacher.objects.filter(is_active=True).count()
    total_classes = Classroom.objects.filter(is_active=True).count()
    registered_faces = (
        Student.objects.filter(
            status="ACTIVE",
            face_embeddings__is_active=True,
            face_embeddings__expires_at__gt=timezone.now(),
        )
        .distinct()
        .count()
    )

    today_records = AttendanceRecord.objects.filter(attendance_date=today)
    today_present = today_records.filter(status__in=["PRESENT", "LATE"]).count()
    today_absent = today_records.filter(status="ABSENT").count()
    today_total = today_records.count()
    today_pct = calculate_percentage(today_present, today_total)

    recent_sessions = AttendanceSession.objects.select_related("classroom", "subject", "teacher").order_by(
        "-session_date", "-start_time"
    )[:6]
    recent_logs = AuditLog.objects.select_related("actor").order_by("-timestamp")[:8]
    ai_status = models_available()

    return render(
        request,
        "admin_panel/dashboard.html",
        {
            "today": today,
            "total_students": total_students,
            "total_teachers": total_teachers,
            "total_classes": total_classes,
            "registered_faces": registered_faces,
            "today_present": today_present,
            "today_absent": today_absent,
            "today_total": today_total,
            "today_pct": today_pct,
            "recent_sessions": recent_sessions,
            "recent_logs": recent_logs,
            "ai_status": ai_status,
        },
    )


def teacher_dashboard(request):
    teacher = get_teacher_profile(request.user)
    today = timezone.localdate()
    if teacher:
        classrooms = Classroom.objects.filter(
            Q(class_teacher=teacher) | Q(subjects__teacher=teacher),
            is_active=True,
        ).distinct()
        subjects = Subject.objects.filter(
            Q(teacher=teacher) | Q(classroom__class_teacher=teacher),
            is_active=True,
        ).select_related("classroom").distinct()
        sessions = AttendanceSession.objects.filter(
            classroom__in=classrooms
        ).select_related("classroom", "subject").order_by("-session_date", "-start_time")
        today_records = AttendanceRecord.objects.filter(classroom__in=classrooms, attendance_date=today)
        total_students = Student.objects.filter(classroom__in=classrooms, status="ACTIVE").count()
    else:
        classrooms = Classroom.objects.none()
        subjects = Subject.objects.none()
        sessions = AttendanceSession.objects.none()
        today_records = AttendanceRecord.objects.none()
        total_students = 0

    return render(
        request,
        "teacher/dashboard.html",
        {
            "teacher": teacher,
            "today": today,
            "classrooms": classrooms,
            "subjects": subjects,
            "recent_sessions": sessions[:8],
            "total_students": total_students,
            "today_present": today_records.filter(status__in=["PRESENT", "LATE"]).count(),
            "today_absent": today_records.filter(status="ABSENT").count(),
            "today_sessions": sessions.filter(session_date=today).count(),
            "ai_status": models_available(),
        },
    )


def student_dashboard(request):
    student = get_student_profile(request.user)
    if not student:
        return render(request, "student/dashboard.html", {"student": None})

    summary = get_student_attendance_summary(student)
    recent_records = (
        AttendanceRecord.objects.filter(student=student)
        .select_related("subject", "session")
        .order_by("-attendance_date", "-timestamp")[:20]
    )
    absent_dates = (
        AttendanceRecord.objects.filter(student=student, status="ABSENT")
        .select_related("subject")
        .order_by("-attendance_date")[:15]
    )

    return render(
        request,
        "student/dashboard.html",
        {
            "student": student,
            "summary": summary,
            "recent_records": recent_records,
            "absent_dates": absent_dates,
            "is_face_registered": student.is_face_registered,
        },
    )

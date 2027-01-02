from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import redirect, render

from apps.academics.models import Classroom, Subject
from apps.accounts.models import AuditLog, log_audit
from apps.accounts.permissions import get_student_profile, get_teacher_profile, teacher_or_admin_required
from apps.reports.exporters import export_report_excel, export_report_pdf
from apps.reports.services import build_report_data, resolve_date_range
from apps.students.models import Student


def _get_filter_scope(request):
    user = request.user
    classrooms = Classroom.objects.filter(is_active=True)
    subjects = Subject.objects.filter(is_active=True).select_related("classroom")
    students = Student.objects.filter(status="ACTIVE")

    if user.role == "TEACHER" and not user.is_superuser:
        teacher = get_teacher_profile(user)
        if teacher:
            classrooms = classrooms.filter(Q(class_teacher=teacher) | Q(subjects__teacher=teacher)).distinct()
            subjects = subjects.filter(Q(teacher=teacher) | Q(classroom__class_teacher=teacher)).distinct()
            students = students.filter(classroom__in=classrooms)
        else:
            classrooms = classrooms.none()
            subjects = subjects.none()
            students = students.none()

    return classrooms, subjects, students


def _extract_params(request):
    report_type = request.GET.get("type", "monthly")
    start_str = request.GET.get("start_date", "")
    end_str = request.GET.get("end_date", "")
    start_date, end_date = resolve_date_range(report_type, start_str, end_str)
    return {
        "report_type": report_type,
        "start_date": start_date,
        "end_date": end_date,
        "classroom_id": request.GET.get("classroom") or None,
        "subject_id": request.GET.get("subject") or None,
        "student_id": request.GET.get("student") or None,
        "status_filter": request.GET.get("status", ""),
    }


@teacher_or_admin_required
def report_index(request):
    classrooms, subjects, students = _get_filter_scope(request)
    params = _extract_params(request)
    data = build_report_data(allowed_classrooms=classrooms, **params)

    return render(
        request,
        "reports/report_index.html",
        {
            "classrooms": classrooms,
            "subjects": subjects,
            "students": students,
            "params": params,
            "summary": data["summary"],
            "student_summary": data["student_summary"],
            "low_attendance_students": data["low_attendance_students"],
            "subject_summary": data["subject_summary"],
            "records": data["records"][:150],
        },
    )


@teacher_or_admin_required
def report_export_excel_view(request):
    classrooms, _, _ = _get_filter_scope(request)
    params = _extract_params(request)
    data = build_report_data(allowed_classrooms=classrooms, **params)
    subtitle = f"Period: {params['start_date']} to {params['end_date']}"
    log_audit(
        request,
        action=AuditLog.Action.REPORT_EXPORT,
        target_model="AttendanceReport",
        description=f"Exported Excel attendance report ({subtitle}).",
    )
    return export_report_excel(
        data,
        title="SmartFace – Attendance Report",
        subtitle=subtitle,
        filename=f"smartface_attendance_{params['start_date']}_to_{params['end_date']}.xlsx",
    )


@teacher_or_admin_required
def report_export_pdf_view(request):
    classrooms, _, _ = _get_filter_scope(request)
    params = _extract_params(request)
    data = build_report_data(allowed_classrooms=classrooms, **params)
    subtitle = f"Period: {params['start_date']} to {params['end_date']}"
    log_audit(
        request,
        action=AuditLog.Action.REPORT_EXPORT,
        target_model="AttendanceReport",
        description=f"Exported PDF attendance report ({subtitle}).",
    )
    return export_report_pdf(
        data,
        title="SmartFace – Attendance Report",
        subtitle=subtitle,
        filename=f"smartface_attendance_{params['start_date']}_to_{params['end_date']}.pdf",
    )


@login_required
def my_attendance_export(request, fmt: str):
    """Allow a student to download ONLY their own personal attendance report."""
    student = get_student_profile(request.user)
    if not student:
        return redirect("reports:index")
    data = build_report_data(student_id=student.pk)
    title = f"SmartFace – Personal Attendance Report ({student.full_name})"
    subtitle = f"ID: {student.student_id} | Roll: {student.roll_number} | Class: {student.classroom.code}"
    if fmt == "pdf":
        return export_report_pdf(data, title=title, subtitle=subtitle, filename=f"{student.student_id}_attendance.pdf")
    return export_report_excel(data, title=title, subtitle=subtitle, filename=f"{student.student_id}_attendance.xlsx")

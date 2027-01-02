from django.contrib import messages
from django.db import IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.academics.models import Classroom, Subject
from apps.accounts.models import AuditLog, SystemSetting, log_audit
from apps.accounts.permissions import (
    get_teacher_profile,
    teacher_can_access_classroom,
    teacher_or_admin_required,
)
from apps.attendance.forms import AttendanceCorrectionForm, AttendanceSessionForm
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.attendance.services import finalize_session_absences
from apps.face_recognition.engine import models_available
from apps.students.models import Student


def _teacher_scoped_academics(user):
    classrooms = Classroom.objects.filter(is_active=True)
    subjects = Subject.objects.filter(is_active=True).select_related("classroom")
    if user.role == "TEACHER" and not user.is_superuser:
        teacher = get_teacher_profile(user)
        if not teacher:
            return classrooms.none(), subjects.none()
        classrooms = classrooms.filter(Q(class_teacher=teacher) | Q(subjects__teacher=teacher)).distinct()
        subjects = subjects.filter(Q(teacher=teacher) | Q(classroom__class_teacher=teacher)).distinct()
    return classrooms, subjects


@teacher_or_admin_required
def session_list(request):
    classrooms, subjects = _teacher_scoped_academics(request.user)
    sessions = AttendanceSession.objects.select_related(
        "classroom", "subject", "teacher", "academic_year"
    ).filter(classroom__in=classrooms)

    cls_filter = request.GET.get("classroom", "")
    date_filter = request.GET.get("date", "")
    if cls_filter:
        sessions = sessions.filter(classroom_id=cls_filter)
    if date_filter:
        sessions = sessions.filter(session_date=date_filter)

    return render(
        request,
        "attendance/session_list.html",
        {
            "sessions": sessions[:100],
            "classrooms": classrooms,
            "selected_classroom": cls_filter,
            "selected_date": date_filter,
        },
    )


@teacher_or_admin_required
def session_create(request):
    classrooms, subjects = _teacher_scoped_academics(request.user)
    form = AttendanceSessionForm(
        request.POST or None,
        classrooms_qs=classrooms,
        subjects_qs=subjects,
    )
    if request.method == "POST" and form.is_valid():
        try:
            session = form.save(commit=False)
            session.academic_year = session.classroom.academic_year
            session.created_by = request.user
            if not session.teacher_id:
                session.teacher = session.subject.teacher or get_teacher_profile(request.user)
            session.save()
        except IntegrityError:
            messages.error(request, "An attendance session already exists for that class, subject, date, and time.")
            return render(
                request,
                "attendance/session_form.html",
                {"form": form, "title": "Start Attendance Session"},
            )
        log_audit(
            request,
            action=AuditLog.Action.SESSION_CREATE,
            target_model="AttendanceSession",
            target_id=session.pk,
            description=f"Created attendance session for {session.classroom.code} - {session.subject.code} on {session.session_date}.",
        )
        messages.success(request, "Attendance session created. Ready for live face recognition or manual marking.")
        if request.POST.get("mode") == "manual":
            return redirect("attendance:manual_mark", session_id=session.pk)
        return redirect("attendance:live", session_id=session.pk)

    return render(
        request,
        "attendance/session_form.html",
        {"form": form, "title": "Start New Attendance Session", "subjects": subjects},
    )


@teacher_or_admin_required
def live_attendance_view(request, session_id):
    """Dedicated live webcam face recognition attendance page."""
    session = get_object_or_404(
        AttendanceSession.objects.select_related("classroom", "subject", "teacher", "academic_year"),
        pk=session_id,
    )
    if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, session.classroom):
        messages.error(request, "You do not have access to this class session.")
        return redirect("attendance:session_list")

    records = session.records.select_related("student").order_by("-timestamp")
    enrolled_count = session.classroom.students.filter(status="ACTIVE").count()
    registered_count = (
        session.classroom.students.filter(
            status="ACTIVE",
            face_embeddings__is_active=True,
            face_embeddings__expires_at__gt=timezone.now(),
        )
        .distinct()
        .count()
    )
    cfg = SystemSetting.get_solo()
    ai_status = models_available()

    return render(
        request,
        "attendance/live_attendance.html",
        {
            "session": session,
            "records": records,
            "enrolled_count": enrolled_count,
            "registered_count": registered_count,
            "present_count": session.present_count,
            "cfg": cfg,
            "ai_status": ai_status,
        },
    )


@teacher_or_admin_required
def manual_attendance_view(request, session_id):
    """Manual roster attendance marking & correction for authorized teachers/admin."""
    session = get_object_or_404(
        AttendanceSession.objects.select_related("classroom", "subject", "teacher"),
        pk=session_id,
    )
    if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, session.classroom):
        messages.error(request, "You do not have access to this class session.")
        return redirect("attendance:session_list")

    students = session.classroom.students.filter(status="ACTIVE").order_by("roll_number")
    existing_map = {r.student_id: r for r in session.records.all()}

    if request.method == "POST":
        updated = 0
        for student in students:
            new_status = request.POST.get(f"status_{student.pk}")
            remarks = request.POST.get(f"remarks_{student.pk}", "").strip()
            if new_status not in dict(AttendanceRecord.Status.choices):
                continue
            existing = existing_map.get(student.pk)
            if existing is None:
                rec = AttendanceRecord.objects.create(
                    session=session,
                    student=student,
                    classroom=session.classroom,
                    subject=session.subject,
                    attendance_date=session.session_date,
                    status=new_status,
                    recognition_method=AttendanceRecord.RecognitionMethod.MANUAL,
                    marked_by=request.user,
                    remarks=remarks,
                )
                log_audit(
                    request,
                    action=AuditLog.Action.ATTENDANCE_CREATE,
                    target_model="AttendanceRecord",
                    target_id=rec.pk,
                    description=f"Manually marked {student.full_name} as {new_status} ({session.subject.code}).",
                )
                updated += 1
            elif existing.status != new_status or (remarks and existing.remarks != remarks):
                old_status = existing.status
                existing.status = new_status
                existing.remarks = remarks or existing.remarks
                existing.marked_by = request.user
                existing.save()
                log_audit(
                    request,
                    action=AuditLog.Action.ATTENDANCE_UPDATE,
                    target_model="AttendanceRecord",
                    target_id=existing.pk,
                    description=f"Corrected {student.full_name}: {old_status} -> {new_status} ({remarks or 'No reason specified'}).",
                    old_value={"status": old_status},
                    new_value={"status": new_status, "remarks": existing.remarks},
                )
                updated += 1
        messages.success(request, f"Saved attendance for {updated} student(s).")
        return redirect("attendance:manual_mark", session_id=session.pk)

    roster = [{"student": s, "record": existing_map.get(s.pk)} for s in students]
    return render(
        request,
        "attendance/manual_attendance.html",
        {
            "session": session,
            "roster": roster,
            "status_choices": AttendanceRecord.Status.choices,
        },
    )


@teacher_or_admin_required
def close_session_view(request, session_id):
    session = get_object_or_404(AttendanceSession, pk=session_id)
    if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, session.classroom):
        messages.error(request, "Not authorized.")
        return redirect("attendance:session_list")
    if request.method == "POST":
        absences = finalize_session_absences(session, marked_by=request.user)
        session.is_closed = True
        session.end_time = session.end_time or timezone.localtime().time()
        session.save(update_fields=["is_closed", "end_time"])
        log_audit(
            request,
            action=AuditLog.Action.SESSION_CLOSE,
            target_model="AttendanceSession",
            target_id=session.pk,
            description=f"Closed session {session}. Auto-marked {absences} absent student(s).",
        )
        messages.success(request, f"Session closed. {absences} unmarked student(s) recorded as Absent.")
    return redirect("attendance:manual_mark", session_id=session.pk)


@teacher_or_admin_required
def correct_record_view(request, record_id):
    record = get_object_or_404(
        AttendanceRecord.objects.select_related("student", "classroom", "subject", "session"),
        pk=record_id,
    )
    if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, record.classroom):
        messages.error(request, "Not authorized to modify this attendance record.")
        return redirect("attendance:session_list")

    form = AttendanceCorrectionForm(request.POST or None, initial={"status": record.status, "remarks": record.remarks})
    if request.method == "POST" and form.is_valid():
        old_status = record.status
        record.status = form.cleaned_data["status"]
        record.remarks = form.cleaned_data["remarks"]
        record.marked_by = request.user
        record.save()
        log_audit(
            request,
            action=AuditLog.Action.ATTENDANCE_UPDATE,
            target_model="AttendanceRecord",
            target_id=record.pk,
            description=(
                f"Corrected attendance for {record.student.full_name} ({record.attendance_date}) "
                f"from {old_status} to {record.status}. Reason: {record.remarks}"
            ),
            old_value={"status": old_status},
            new_value={"status": record.status, "remarks": record.remarks},
        )
        messages.success(request, "Attendance corrected and logged in Audit Trail.")
        return redirect("attendance:manual_mark", session_id=record.session_id)

    return render(
        request,
        "attendance/correct_record.html",
        {"form": form, "record": record},
    )

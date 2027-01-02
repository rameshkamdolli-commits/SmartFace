import csv
import io
import secrets

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from apps.academics.models import Classroom
from apps.accounts.models import AuditLog, User, log_audit
from apps.accounts.permissions import (
    admin_required,
    get_teacher_profile,
    teacher_can_access_classroom,
    teacher_or_admin_required,
)
from apps.students.forms import StudentForm, StudentImportForm
from apps.students.models import Student


def _get_accessible_students(user):
    qs = Student.objects.select_related("classroom", "academic_year").annotate(
        embed_count=Count(
            "face_embeddings",
            filter=Q(face_embeddings__is_active=True, face_embeddings__expires_at__gt=timezone.now()),
        )
    )
    if user.role == "TEACHER" and not user.is_superuser:
        teacher = get_teacher_profile(user)
        if not teacher:
            return qs.none()
        return qs.filter(
            Q(classroom__class_teacher=teacher) | Q(classroom__subjects__teacher=teacher)
        ).distinct()
    return qs


@teacher_or_admin_required
def student_list(request):
    q = request.GET.get("q", "").strip()
    classroom_id = request.GET.get("classroom", "").strip()
    status_filter = request.GET.get("status", "").strip()
    face_filter = request.GET.get("face", "").strip()

    students = _get_accessible_students(request.user)
    if q:
        students = students.filter(
            Q(student_id__icontains=q)
            | Q(full_name__icontains=q)
            | Q(roll_number__icontains=q)
            | Q(email__icontains=q)
        )
    if classroom_id:
        students = students.filter(classroom_id=classroom_id)
    if status_filter:
        students = students.filter(status=status_filter)
    if face_filter == "registered":
        students = students.filter(embed_count__gt=0)
    elif face_filter == "unregistered":
        students = students.filter(embed_count=0)

    classrooms = Classroom.objects.filter(is_active=True)
    if request.user.role == "TEACHER" and not request.user.is_superuser:
        teacher = get_teacher_profile(request.user)
        classrooms = (
            classrooms.filter(Q(class_teacher=teacher) | Q(subjects__teacher=teacher)).distinct()
            if teacher
            else classrooms.none()
        )

    return render(
        request,
        "admin_panel/student_list.html",
        {
            "students": students,
            "classrooms": classrooms,
            "q": q,
            "selected_classroom": classroom_id,
            "selected_status": status_filter,
            "selected_face": face_filter,
            "statuses": Student.Status.choices,
        },
    )


@admin_required
def student_create(request):
    form = StudentForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            student = form.save(commit=False)
            generated_password = None
            if form.cleaned_data.get("create_login"):
                username = student.student_id.lower()
                if not User.objects.filter(username=username).exists():
                    pwd = form.cleaned_data.get("login_password") or secrets.token_urlsafe(8)
                    generated_password = pwd if not form.cleaned_data.get("login_password") else None
                    names = student.full_name.strip().split(" ", 1)
                    user = User.objects.create_user(
                        username=username,
                        password=pwd,
                        email=student.email,
                        first_name=names[0],
                        last_name=names[1] if len(names) > 1 else "",
                        phone_number=student.phone_number,
                        role=User.Role.STUDENT,
                    )
                    student.user = user
            student.save()
            log_audit(
                request,
                action=AuditLog.Action.STUDENT_CREATE,
                target_model="Student",
                target_id=student.pk,
                description=f"Created student {student.full_name} ({student.student_id}) in {student.classroom.code}.",
            )
        msg = f"Student '{student.full_name}' added successfully."
        if generated_password:
            msg += f" Auto-generated login: username='{student.user.username}', password='{generated_password}' (copy now; not shown again)."
        messages.success(request, msg)
        return redirect("students:list")
    return render(request, "admin_panel/student_form.html", {"form": form, "title": "Add Student"})


@admin_required
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, request.FILES or None, instance=student)
    if request.method == "POST" and form.is_valid():
        student = form.save()
        if student.user:
            student.user.is_active = student.status == Student.Status.ACTIVE
            student.user.save(update_fields=["is_active"])
        log_audit(
            request,
            action=AuditLog.Action.STUDENT_UPDATE,
            target_model="Student",
            target_id=student.pk,
            description=f"Updated student {student.full_name} ({student.student_id}).",
        )
        messages.success(request, f"Student '{student.full_name}' updated.")
        return redirect("students:detail", pk=student.pk)
    return render(
        request,
        "admin_panel/student_form.html",
        {"form": form, "title": f"Edit Student: {student.full_name}", "student": student},
    )


@teacher_or_admin_required
def student_detail(request, pk):
    student = get_object_or_404(
        Student.objects.select_related("classroom", "academic_year", "user"),
        pk=pk,
    )
    if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, student.classroom):
        messages.error(request, "You do not have access to this student's class.")
        return redirect("students:list")

    embeddings = student.face_embeddings.all()
    records = student.attendance_records.select_related("subject", "session").order_by("-attendance_date")[:25]
    total = student.attendance_records.count()
    present = student.attendance_records.filter(status__in=["PRESENT", "LATE"]).count()
    percentage = round((present / total) * 100, 1) if total else 0.0
    return render(
        request,
        "admin_panel/student_detail.html",
        {
            "student": student,
            "embeddings": embeddings,
            "active_embeddings": student.active_embedding_count,
            "records": records,
            "total_sessions": total,
            "present_sessions": present,
            "attendance_percentage": percentage,
        },
    )


@admin_required
def student_deactivate(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == "POST":
        student.status = Student.Status.INACTIVE
        student.save(update_fields=["status", "updated_at"])
        if student.user:
            student.user.is_active = False
            student.user.save(update_fields=["is_active"])
        log_audit(
            request,
            action=AuditLog.Action.STUDENT_DEACTIVATE,
            target_model="Student",
            target_id=student.pk,
            description=f"Deactivated student {student.full_name} ({student.student_id}).",
        )
        messages.warning(request, f"Student '{student.full_name}' has been deactivated.")
    return redirect("students:list")


@admin_required
def student_import(request):
    form = StudentImportForm(request.POST or None, request.FILES or None)
    results = None
    if request.method == "POST" and form.is_valid():
        uploaded = form.cleaned_data["file"]
        ext = uploaded.name.lower().rsplit(".", 1)[-1]
        rows = []
        try:
            if ext == "csv":
                content = uploaded.read().decode("utf-8-sig")
                rows = list(csv.DictReader(io.StringIO(content)))
            elif ext == "xlsx":
                wb = load_workbook(uploaded, data_only=True)
                ws = wb.active
                headers = [str(cell.value or "").strip().lower() for cell in ws[1]]
                for row in ws.iter_rows(min_row=2, values_only=True):
                    if any(v is not None and str(v).strip() for v in row):
                        rows.append({headers[i]: ("" if v is None else str(v).strip()) for i, v in enumerate(row)})
            else:
                messages.error(request, "Unsupported file type. Upload .csv or .xlsx.")
                return redirect("students:import")
        except Exception as exc:
            messages.error(request, f"Could not parse file: {exc}")
            return redirect("students:import")

        created_count = 0
        errors = []
        for idx, row in enumerate(rows, start=2):
            sid = (row.get("student_id") or "").strip()
            name = (row.get("full_name") or "").strip()
            roll = (row.get("roll_number") or "").strip()
            email = (row.get("email") or "").strip()
            phone = (row.get("phone_number") or "").strip()
            cls_code = (row.get("classroom_code") or "").strip()
            dept = (row.get("department") or "").strip()

            if not (sid and name and roll and email and cls_code):
                errors.append(f"Row {idx}: Missing required field(s).")
                continue
            classroom = Classroom.objects.filter(code__iexact=cls_code, is_active=True).first()
            if not classroom:
                errors.append(f"Row {idx}: Classroom code '{cls_code}' not found.")
                continue
            if Student.objects.filter(Q(student_id=sid) | Q(email=email)).exists():
                errors.append(f"Row {idx}: Student ID '{sid}' or email '{email}' already exists.")
                continue
            if Student.objects.filter(classroom=classroom, roll_number=roll).exists():
                errors.append(f"Row {idx}: Roll '{roll}' already exists in {classroom.code}.")
                continue
            Student.objects.create(
                student_id=sid,
                full_name=name,
                roll_number=roll,
                email=email,
                phone_number=phone,
                classroom=classroom,
                department=dept or classroom.department,
                academic_year=classroom.academic_year,
            )
            created_count += 1

        log_audit(
            request,
            action=AuditLog.Action.STUDENT_IMPORT,
            target_model="Student",
            description=f"Imported {created_count} student(s) with {len(errors)} error(s).",
        )
        results = {"created": created_count, "errors": errors, "total": len(rows)}
        if created_count:
            messages.success(request, f"Successfully imported {created_count} student(s).")

    return render(request, "admin_panel/student_import.html", {"form": form, "results": results})


@teacher_or_admin_required
def student_export_excel(request):
    students = _get_accessible_students(request.user).order_by("classroom__code", "roll_number")
    wb = Workbook()
    ws = wb.active
    ws.title = "Students"

    headers = [
        "Student ID",
        "Roll No",
        "Full Name",
        "Email",
        "Phone",
        "Classroom",
        "Department",
        "Academic Year",
        "Status",
        "Face Registered",
    ]
    ws.append(headers)
    header_fill = PatternFill(start_color="0F2B5B", end_color="0F2B5B", fill_type="solid")
    for cell in ws[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = header_fill

    for s in students:
        ws.append([
            s.student_id,
            s.roll_number,
            s.full_name,
            s.email,
            s.phone_number,
            s.classroom.code,
            s.department,
            s.academic_year.name,
            s.get_status_display(),
            "Yes" if s.embed_count > 0 else "No",
        ])

    for col in ws.columns:
        width = max(len(str(cell.value or "")) for cell in col) + 4
        ws.column_dimensions[col[0].column_letter].width = min(width, 40)

    log_audit(
        request,
        action=AuditLog.Action.REPORT_EXPORT,
        target_model="Student",
        description=f"Exported {students.count()} student records to Excel.",
    )
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="smartface_students.xlsx"'
    wb.save(response)
    return response

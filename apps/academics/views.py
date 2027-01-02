from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.academics.forms import AcademicYearForm, ClassroomForm, SubjectForm
from apps.academics.models import AcademicYear, Classroom, Subject
from apps.accounts.permissions import admin_required, get_teacher_profile, teacher_or_admin_required


# --- Academic Years ---
@admin_required
def academic_year_list(request):
    years = AcademicYear.objects.annotate(class_count=Count("classrooms")).order_by("-start_date")
    return render(request, "admin_panel/academic_year_list.html", {"years": years})


@admin_required
def academic_year_create(request):
    form = AcademicYearForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        yr = form.save()
        messages.success(request, f"Academic year '{yr.name}' created.")
        return redirect("academics:year_list")
    return render(
        request,
        "admin_panel/generic_form.html",
        {"form": form, "title": "Add Academic Year", "back_url": "academics:year_list"},
    )


@admin_required
def academic_year_edit(request, pk):
    yr = get_object_or_404(AcademicYear, pk=pk)
    form = AcademicYearForm(request.POST or None, instance=yr)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Academic year '{yr.name}' updated.")
        return redirect("academics:year_list")
    return render(
        request,
        "admin_panel/generic_form.html",
        {"form": form, "title": f"Edit Academic Year: {yr.name}", "back_url": "academics:year_list"},
    )


# --- Classrooms ---
@teacher_or_admin_required
def classroom_list(request):
    qs = Classroom.objects.select_related("academic_year", "class_teacher").annotate(
        student_count=Count("students", filter=Q(students__status="ACTIVE")),
        subject_count=Count("subjects", filter=Q(subjects__is_active=True)),
    )
    if request.user.role == "TEACHER" and not request.user.is_superuser:
        teacher = get_teacher_profile(request.user)
        if teacher:
            qs = qs.filter(Q(class_teacher=teacher) | Q(subjects__teacher=teacher)).distinct()
        else:
            qs = qs.none()
    return render(request, "admin_panel/classroom_list.html", {"classrooms": qs})


@admin_required
def classroom_create(request):
    form = ClassroomForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cls = form.save()
        messages.success(request, f"Classroom '{cls.code}' created.")
        return redirect("academics:classroom_list")
    return render(
        request,
        "admin_panel/generic_form.html",
        {"form": form, "title": "Add Classroom", "back_url": "academics:classroom_list"},
    )


@admin_required
def classroom_edit(request, pk):
    cls = get_object_or_404(Classroom, pk=pk)
    form = ClassroomForm(request.POST or None, instance=cls)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Classroom '{cls.code}' updated.")
        return redirect("academics:classroom_list")
    return render(
        request,
        "admin_panel/generic_form.html",
        {"form": form, "title": f"Edit Classroom: {cls.code}", "back_url": "academics:classroom_list"},
    )


# --- Subjects ---
@teacher_or_admin_required
def subject_list(request):
    classroom_id = request.GET.get("classroom", "")
    qs = Subject.objects.select_related("classroom", "teacher", "classroom__academic_year")
    if request.user.role == "TEACHER" and not request.user.is_superuser:
        teacher = get_teacher_profile(request.user)
        if teacher:
            qs = qs.filter(Q(teacher=teacher) | Q(classroom__class_teacher=teacher)).distinct()
        else:
            qs = qs.none()
    if classroom_id:
        qs = qs.filter(classroom_id=classroom_id)
    classrooms = Classroom.objects.filter(is_active=True)
    return render(
        request,
        "admin_panel/subject_list.html",
        {"subjects": qs, "classrooms": classrooms, "selected_classroom": classroom_id},
    )


@admin_required
def subject_create(request):
    form = SubjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        sub = form.save()
        messages.success(request, f"Subject '{sub.code}' created.")
        return redirect("academics:subject_list")
    return render(
        request,
        "admin_panel/generic_form.html",
        {"form": form, "title": "Add Subject", "back_url": "academics:subject_list"},
    )


@admin_required
def subject_edit(request, pk):
    sub = get_object_or_404(Subject, pk=pk)
    form = SubjectForm(request.POST or None, instance=sub)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Subject '{sub.code}' updated.")
        return redirect("academics:subject_list")
    return render(
        request,
        "admin_panel/generic_form.html",
        {"form": form, "title": f"Edit Subject: {sub.code}", "back_url": "academics:subject_list"},
    )

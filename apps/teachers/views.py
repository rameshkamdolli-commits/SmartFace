from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import AuditLog, User, log_audit
from apps.accounts.permissions import admin_required
from apps.teachers.forms import TeacherForm
from apps.teachers.models import Teacher


@admin_required
def teacher_list(request):
    q = request.GET.get("q", "").strip()
    qs = Teacher.objects.select_related("user").annotate(
        subject_count=Count("subjects", filter=Q(subjects__is_active=True)),
        class_count=Count("homeroom_classes", filter=Q(homeroom_classes__is_active=True)),
    )
    if q:
        qs = qs.filter(
            Q(full_name__icontains=q)
            | Q(employee_id__icontains=q)
            | Q(email__icontains=q)
            | Q(department__icontains=q)
        )
    return render(request, "admin_panel/teacher_list.html", {"teachers": qs, "q": q})


@admin_required
def teacher_create(request):
    form = TeacherForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        username = form.cleaned_data["username"].strip()
        if User.objects.filter(username=username).exists():
            form.add_error("username", "That username is already taken.")
        else:
            with transaction.atomic():
                names = form.cleaned_data["full_name"].strip().split(" ", 1)
                user = User.objects.create_user(
                    username=username,
                    password=form.cleaned_data["password"],
                    email=form.cleaned_data["email"],
                    first_name=names[0],
                    last_name=names[1] if len(names) > 1 else "",
                    phone_number=form.cleaned_data["phone_number"],
                    role=User.Role.TEACHER,
                )
                teacher = form.save(commit=False)
                teacher.user = user
                teacher.save()
                log_audit(
                    request,
                    action=AuditLog.Action.USER_CREATE,
                    target_model="Teacher",
                    target_id=teacher.pk,
                    description=f"Added teacher {teacher.full_name} ({teacher.employee_id}).",
                )
            messages.success(request, f"Teacher '{teacher.full_name}' added with login '{username}'.")
            return redirect("teachers:list")
    return render(request, "admin_panel/teacher_form.html", {"form": form, "title": "Add Teacher"})


@admin_required
def teacher_edit(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    form = TeacherForm(request.POST or None, instance=teacher)
    if request.method == "POST" and form.is_valid():
        teacher = form.save()
        if teacher.user:
            teacher.user.is_active = teacher.is_active
            teacher.user.email = teacher.email
            teacher.user.save(update_fields=["is_active", "email"])
        log_audit(
            request,
            action=AuditLog.Action.USER_UPDATE,
            target_model="Teacher",
            target_id=teacher.pk,
            description=f"Updated teacher {teacher.full_name} ({teacher.employee_id}).",
        )
        messages.success(request, f"Teacher '{teacher.full_name}' updated.")
        return redirect("teachers:list")
    return render(
        request,
        "admin_panel/teacher_form.html",
        {"form": form, "title": f"Edit Teacher: {teacher.full_name}", "teacher": teacher},
    )

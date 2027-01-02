from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from apps.accounts.forms import (
    SmartFaceLoginForm,
    SystemSettingForm,
    UserCreateForm,
    UserUpdateForm,
)
from apps.accounts.models import AuditLog, SystemSetting, User, log_audit
from apps.accounts.permissions import admin_required


class SmartFaceLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = SmartFaceLoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        log_audit(
            self.request,
            actor=self.request.user,
            action=AuditLog.Action.LOGIN,
            target_model="User",
            target_id=self.request.user.pk,
            description=f"{self.request.user.username} logged in as {self.request.user.get_role_display()}.",
        )
        messages.success(self.request, f"Welcome back, {self.request.user.get_full_name() or self.request.user.username}!")
        return response


@login_required
def logout_view(request):
    if request.method == "POST":
        user = request.user
        log_audit(
            request,
            actor=user,
            action=AuditLog.Action.LOGOUT,
            target_model="User",
            target_id=user.pk,
            description=f"{user.username} logged out.",
        )
        logout(request)
        messages.info(request, "You have been signed out safely.")
        return redirect("accounts:login")
    return redirect("dashboard:home")


@login_required
def profile_view(request):
    user = request.user
    student = getattr(user, "student_profile", None)
    teacher = getattr(user, "teacher_profile", None)
    return render(
        request,
        "accounts/profile.html",
        {"profile_user": user, "student": student, "teacher": teacher},
    )


@admin_required
def user_list_view(request):
    q = request.GET.get("q", "").strip()
    role = request.GET.get("role", "").strip()
    users = User.objects.all().order_by("-date_joined")
    if q:
        users = users.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
        )
    if role:
        users = users.filter(role=role)
    return render(
        request,
        "accounts/user_list.html",
        {"users": users, "q": q, "selected_role": role, "roles": User.Role.choices},
    )


@admin_required
def user_create_view(request):
    if request.method == "POST":
        form = UserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            log_audit(
                request,
                action=AuditLog.Action.USER_CREATE,
                target_model="User",
                target_id=user.pk,
                description=f"Created user account {user.username} ({user.role}).",
            )
            messages.success(request, f"User '{user.username}' created successfully.")
            return redirect("accounts:user_list")
    else:
        form = UserCreateForm()
    return render(request, "accounts/user_form.html", {"form": form, "title": "Create User Account"})


@admin_required
def user_edit_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = UserUpdateForm(request.POST, instance=user_obj)
        if form.is_valid():
            old_role = user_obj.role
            user_obj = form.save()
            log_audit(
                request,
                action=AuditLog.Action.USER_UPDATE,
                target_model="User",
                target_id=user_obj.pk,
                description=f"Updated user account {user_obj.username}.",
                old_value={"role": old_role},
                new_value={"role": user_obj.role, "is_active": user_obj.is_active},
            )
            messages.success(request, f"User '{user_obj.username}' updated.")
            return redirect("accounts:user_list")
    else:
        form = UserUpdateForm(instance=user_obj)
    return render(
        request,
        "accounts/user_form.html",
        {"form": form, "title": f"Edit User: {user_obj.username}", "edit_user": user_obj},
    )


@admin_required
def system_settings_view(request):
    cfg = SystemSetting.get_solo()
    if request.method == "POST":
        old_data = {
            "cosine_threshold": cfg.cosine_threshold,
            "duplicate_match_threshold": cfg.duplicate_match_threshold,
            "attendance_warning_threshold": cfg.attendance_warning_threshold,
            "embedding_retention_days": cfg.embedding_retention_days,
        }
        form = SystemSettingForm(request.POST, instance=cfg)
        if form.is_valid():
            cfg = form.save(commit=False)
            cfg.updated_by = request.user
            cfg.save()
            log_audit(
                request,
                action=AuditLog.Action.SETTINGS_UPDATE,
                target_model="SystemSetting",
                target_id=cfg.pk,
                description="Updated SmartFace system settings.",
                old_value=old_data,
                new_value={
                    "cosine_threshold": cfg.cosine_threshold,
                    "duplicate_match_threshold": cfg.duplicate_match_threshold,
                    "attendance_warning_threshold": cfg.attendance_warning_threshold,
                    "embedding_retention_days": cfg.embedding_retention_days,
                },
            )
            messages.success(request, "System settings saved successfully.")
            return redirect("accounts:settings")
    else:
        form = SystemSettingForm(instance=cfg)
    return render(request, "accounts/settings.html", {"form": form, "cfg": cfg})


@admin_required
def audit_log_view(request):
    action = request.GET.get("action", "").strip()
    q = request.GET.get("q", "").strip()
    logs = AuditLog.objects.select_related("actor").all()[:200]
    if action:
        logs = AuditLog.objects.select_related("actor").filter(action=action)[:200]
    if q:
        logs = AuditLog.objects.select_related("actor").filter(
            Q(description__icontains=q) | Q(actor__username__icontains=q) | Q(target_id__icontains=q)
        )[:200]
    return render(
        request,
        "accounts/audit_logs.html",
        {"logs": logs, "selected_action": action, "q": q, "actions": AuditLog.Action.choices},
    )

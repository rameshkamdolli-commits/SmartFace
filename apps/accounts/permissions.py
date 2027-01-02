from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from rest_framework.permissions import BasePermission


def role_required(*allowed_roles):
    """View decorator enforcing one of the allowed User.Role values."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if user.is_superuser or user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, "You do not have permission to access that page.")
            return redirect("dashboard:home")

        return _wrapped

    return decorator


def admin_required(view_func):
    return role_required("ADMIN")(view_func)


def teacher_or_admin_required(view_func):
    return role_required("ADMIN", "TEACHER")(view_func)


def student_required(view_func):
    return role_required("STUDENT")(view_func)


def get_teacher_profile(user):
    """Safely return Teacher profile for a teacher user, else None."""
    if not user or not user.is_authenticated:
        return None
    return getattr(user, "teacher_profile", None)


def get_student_profile(user):
    """Safely return Student profile for a student user, else None."""
    if not user or not user.is_authenticated:
        return None
    return getattr(user, "student_profile", None)


def teacher_can_access_classroom(user, classroom) -> bool:
    if user.is_superuser or user.role == "ADMIN":
        return True
    if user.role != "TEACHER":
        return False
    teacher = get_teacher_profile(user)
    if not teacher:
        return False
    return (
        classroom.class_teacher_id == teacher.id
        or classroom.subjects.filter(teacher=teacher, is_active=True).exists()
    )


def teacher_can_access_subject(user, subject) -> bool:
    if user.is_superuser or user.role == "ADMIN":
        return True
    if user.role != "TEACHER":
        return False
    teacher = get_teacher_profile(user)
    if not teacher:
        return False
    return (
        subject.teacher_id == teacher.id
        or subject.classroom.class_teacher_id == teacher.id
    )


# --- DRF Permission Classes ---


class IsAdminRole(BasePermission):
    message = "Administrator privileges are required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superuser or request.user.role == "ADMIN")
        )


class IsAdminOrTeacher(BasePermission):
    message = "Administrator or Teacher privileges are required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superuser or request.user.role in ("ADMIN", "TEACHER"))
        )


class IsStudentRole(BasePermission):
    message = "Student account is required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "STUDENT"
        )

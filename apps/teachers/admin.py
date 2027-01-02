from django.contrib import admin

from apps.teachers.models import Teacher


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("employee_id", "full_name", "email", "department", "designation", "is_active")
    list_filter = ("department", "is_active")
    search_fields = ("employee_id", "full_name", "email")

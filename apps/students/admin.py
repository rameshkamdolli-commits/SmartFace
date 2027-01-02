from django.contrib import admin

from apps.students.models import Student, StudentEnrollment


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "student_id",
        "roll_number",
        "full_name",
        "classroom",
        "department",
        "status",
        "biometric_consent",
    )
    list_filter = ("classroom", "department", "status", "biometric_consent")
    search_fields = ("student_id", "full_name", "roll_number", "email")


@admin.register(StudentEnrollment)
class StudentEnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "classroom", "academic_year", "roll_number", "is_active")
    list_filter = ("academic_year", "classroom", "is_active")

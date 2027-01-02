from django.contrib import admin

from apps.academics.models import AcademicYear, Classroom, Subject


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "is_current", "is_active")
    list_filter = ("is_current", "is_active")


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "department", "semester", "academic_year", "class_teacher", "is_active")
    list_filter = ("department", "academic_year", "is_active")
    search_fields = ("name", "code")


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "classroom", "teacher", "credits", "is_active")
    list_filter = ("classroom", "is_active")
    search_fields = ("name", "code")

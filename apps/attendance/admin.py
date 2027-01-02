from django.contrib import admin

from apps.attendance.models import AttendanceRecord, AttendanceSession


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ("classroom", "subject", "session_date", "start_time", "teacher", "is_closed")
    list_filter = ("session_date", "classroom", "is_closed")
    search_fields = ("classroom__code", "subject__code", "topic")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "classroom",
        "subject",
        "attendance_date",
        "status",
        "recognition_method",
        "recognition_score",
        "marked_by",
    )
    list_filter = ("status", "recognition_method", "attendance_date", "classroom")
    search_fields = ("student__student_id", "student__full_name", "student__roll_number")

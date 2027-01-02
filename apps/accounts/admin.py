from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import AuditLog, SystemSetting, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "is_active")
    list_filter = ("role", "is_active", "is_staff")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("SmartFace Role", {"fields": ("role", "phone_number")}),
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "actor", "action", "target_model", "target_id", "ip_address")
    list_filter = ("action", "target_model")
    search_fields = ("description", "actor__username", "target_id")
    readonly_fields = [f.name for f in AuditLog._meta.fields]


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = (
        "institution_name",
        "cosine_threshold",
        "attendance_warning_threshold",
        "embedding_retention_days",
        "updated_at",
    )

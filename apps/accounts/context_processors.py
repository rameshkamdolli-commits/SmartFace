from django.db.utils import OperationalError, ProgrammingError

from apps.accounts.models import SystemSetting


def smartface_context(request):
    """Provide global institution & settings metadata to templates safely."""
    institution_name = "SmartFace College"
    warning_threshold = 75.0
    try:
        sys_cfg = SystemSetting.get_solo()
        institution_name = sys_cfg.institution_name
        warning_threshold = sys_cfg.attendance_warning_threshold
    except (OperationalError, ProgrammingError):
        # Migrations may not have run yet
        pass

    return {
        "APP_NAME": "SmartFace",
        "INSTITUTION_NAME": institution_name,
        "WARNING_THRESHOLD": warning_threshold,
    }

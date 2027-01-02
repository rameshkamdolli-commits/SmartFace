from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Return consistent JSON error envelopes across all DRF endpoints."""
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        message = "Request failed."
        if isinstance(detail, dict):
            if "detail" in detail:
                message = str(detail["detail"])
            else:
                first_key = next(iter(detail), None)
                if first_key is not None:
                    val = detail[first_key]
                    if isinstance(val, list) and val:
                        message = f"{first_key}: {val[0]}"
                    else:
                        message = f"{first_key}: {val}"
        elif isinstance(detail, list) and detail:
            message = str(detail[0])

        response.data = {
            "success": False,
            "status_code": response.status_code,
            "message": message,
            "errors": detail,
        }
    return response

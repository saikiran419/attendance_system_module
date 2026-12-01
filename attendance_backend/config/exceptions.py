from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler

CODE_BY_STATUS = {
    status.HTTP_400_BAD_REQUEST: "validation_error",
    status.HTTP_401_UNAUTHORIZED: "not_authenticated",
    status.HTTP_403_FORBIDDEN: "permission_denied",
    status.HTTP_404_NOT_FOUND: "not_found",
    status.HTTP_409_CONFLICT: "conflict",
    status.HTTP_405_METHOD_NOT_ALLOWED: "method_not_allowed",
    status.HTTP_429_TOO_MANY_REQUESTS: "throttled",
}


def custom_exception_handler(exc, context):
    """Wrap every API error in one consistent JSON envelope."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    if isinstance(detail, dict) and "detail" in detail:
        message = str(detail.pop("detail"))
        details = detail or None
    else:
        message = "Request failed validation."
        details = detail

    code = CODE_BY_STATUS.get(response.status_code, "error")
    if isinstance(exc, APIException) and getattr(exc, "default_code", None):
        code = exc.default_code

    response.data = {
        "success": False,
        "error": {"code": code, "message": message, "details": details},
    }
    return response

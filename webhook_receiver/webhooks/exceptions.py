from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Custom exception handler for DRF. Normalizes responses to { message, errors }."""
    response = exception_handler(exc, context)

    if response is not None and isinstance(response.data, dict):
        if "message" in response.data and "errors" in response.data:
            return response
        response.data = {
            "message": "Validation failed" if response.status_code == 400 else "An error occurred",
            "errors": response.data,
        }
    return response

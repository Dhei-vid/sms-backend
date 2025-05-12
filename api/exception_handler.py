from rest_framework.views import exception_handler
from rest_framework import status
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken, TokenError
from django.core.exceptions import ValidationError
from .helpers import ApiResponse


def custom_exception_handler(exc, context):
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)

    # If response is None, there was an unhandled exception
    if response is None:
        if isinstance(exc, ValidationError):
            return ApiResponse.error(
                error=str(exc),
                http_status=status.HTTP_400_BAD_REQUEST
            )
        return ApiResponse.error(
            error=str(exc),
            http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    # Handle JWT specific errors
    if isinstance(exc, (AuthenticationFailed, InvalidToken, TokenError)):
        return ApiResponse.error(
            error=str(exc),
            http_status=status.HTTP_401_UNAUTHORIZED
        )

    # Handle any other DRF exceptions
    error_message = response.data
    if isinstance(error_message, dict):
        # Handle dictionary type errors (like validation errors)
        if 'detail' in error_message:
            error_message = error_message['detail']
        elif 'non_field_errors' in error_message:
            error_message = error_message['non_field_errors'][0]

    return ApiResponse.error(
        error=error_message,
        http_status=response.status_code
    )

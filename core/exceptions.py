"""
Custom Exception Handler and Exception Classes

Provides consistent error handling across the API.
"""
from rest_framework.views import exception_handler
from rest_framework.exceptions import APIException
from rest_framework import status
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404


# Custom Exception Classes

class BaseAPIException(APIException):
    """Base exception class with error code support."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "An error occurred"
    error_code = "API_ERROR"

    def __init__(self, detail=None, code=None):
        if detail is None:
            detail = self.default_detail
        super().__init__(detail, code)


class ValidationError(BaseAPIException):
    """Validation error exception."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Invalid input data"
    error_code = "VALIDATION_ERROR"


class AuthenticationError(BaseAPIException):
    """Authentication failed exception."""
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Authentication failed"
    error_code = "AUTHENTICATION_ERROR"


class PermissionDeniedError(BaseAPIException):
    """Permission denied exception."""
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "You do not have permission to perform this action"
    error_code = "PERMISSION_DENIED"


class NotFoundError(BaseAPIException):
    """Resource not found exception."""
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Resource not found"
    error_code = "NOT_FOUND"


class ConflictError(BaseAPIException):
    """Resource conflict exception."""
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Resource already exists"
    error_code = "CONFLICT"


class RateLimitError(BaseAPIException):
    """Rate limit exceeded exception."""
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Too many requests. Please try again later"
    error_code = "RATE_LIMITED"


# Authentication specific exceptions

class EmailNotVerifiedError(BaseAPIException):
    """Email not verified exception."""
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Please verify your email address first"
    error_code = "EMAIL_NOT_VERIFIED"


class InvalidCredentialsError(AuthenticationError):
    """Invalid login credentials exception."""
    default_detail = "Invalid email or password"
    error_code = "INVALID_CREDENTIALS"


class AccountDisabledError(AuthenticationError):
    """Account disabled exception."""
    default_detail = "This account has been disabled"
    error_code = "ACCOUNT_DISABLED"


class TokenExpiredError(AuthenticationError):
    """Token expired exception."""
    default_detail = "Token has expired"
    error_code = "TOKEN_EXPIRED"


class TokenInvalidError(AuthenticationError):
    """Token invalid exception."""
    default_detail = "Invalid token"
    error_code = "TOKEN_INVALID"


# OTP specific exceptions

class OTPExpiredError(BaseAPIException):
    """OTP expired exception."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "OTP has expired. Please request a new one"
    error_code = "OTP_EXPIRED"


class OTPInvalidError(BaseAPIException):
    """OTP invalid exception."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Invalid OTP code"
    error_code = "OTP_INVALID"


class OTPAlreadySentError(BaseAPIException):
    """OTP already sent exception."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "OTP was recently sent. Please wait before requesting again"
    error_code = "OTP_ALREADY_SENT"


# Custom Exception Handler

def custom_exception_handler(exc, context):
    """
    Custom exception handler for consistent error responses.

    Response Format:
    {
        "success": false,
        "message": "Error message",
        "errors": {...} or null,
        "error_code": "ERROR_CODE",
        "meta": {
            "timestamp": "...",
            "status_code": 400,
            "path": "/api/...",
            "method": "POST"
        }
    }
    """
    # Get the request from context
    request = context.get('request')

    # Handle Django ValidationError
    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(detail=exc.messages if hasattr(exc, 'messages') else str(exc))

    # Handle Django Http404
    if isinstance(exc, Http404):
        exc = NotFoundError()

    # Call REST framework's default exception handler
    response = exception_handler(exc, context)

    if response is not None:
        # Get error code
        error_code = getattr(exc, 'error_code', 'API_ERROR')

        # Handle different error formats
        if isinstance(response.data, dict):
            if 'detail' in response.data:
                message = str(response.data['detail'])
                errors = None
            else:
                message = "Validation failed"
                errors = response.data
        elif isinstance(response.data, list):
            message = response.data[0] if response.data else "Error occurred"
            errors = None
        else:
            message = str(response.data)
            errors = None

        # Build custom response
        custom_response = {
            "success": False,
            "message": message,
            "errors": errors,
            "error_code": error_code,
            "meta": {
                "timestamp": timezone.now().isoformat(),
                "status_code": response.status_code,
            }
        }

        if request:
            custom_response["meta"]["path"] = request.path
            custom_response["meta"]["method"] = request.method

        response.data = custom_response

    return response

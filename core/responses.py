"""
Standardized API Response Classes

Provides consistent response structure for all API endpoints.
"""
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone


class APIResponse:
    """
    Standardized API response wrapper.

    Success Response Format:
    {
        "success": true,
        "message": "Operation successful",
        "data": {...},
        "meta": {
            "timestamp": "2024-01-15T10:30:00Z",
            "path": "/api/v1/users/",
            "method": "POST"
        }
    }

    Error Response Format:
    {
        "success": false,
        "message": "Validation failed",
        "errors": {...},
        "error_code": "VALIDATION_ERROR",
        "meta": {...}
    }
    """

    @staticmethod
    def success(
        data=None,
        message="Success",
        status_code=status.HTTP_200_OK,
        request=None,
        **kwargs
    ):
        """Return a success response with consistent structure."""
        meta = {
            "timestamp": timezone.now().isoformat(),
        }

        if request:
            meta["path"] = request.path
            meta["method"] = request.method

        meta.update(kwargs.get("meta", {}))

        response_data = {
            "success": True,
            "message": message,
            "data": data,
            "meta": meta,
        }

        return Response(response_data, status=status_code)

    @staticmethod
    def created(data=None, message="Created successfully", request=None, **kwargs):
        """Shorthand for 201 Created response."""
        return APIResponse.success(
            data=data,
            message=message,
            status_code=status.HTTP_201_CREATED,
            request=request,
            **kwargs
        )

    @staticmethod
    def no_content(message="Deleted successfully", request=None):
        """Shorthand for 204 No Content response."""
        return APIResponse.success(
            data=None,
            message=message,
            status_code=status.HTTP_204_NO_CONTENT,
            request=request
        )

    @staticmethod
    def error(
        message="Error",
        errors=None,
        error_code=None,
        status_code=status.HTTP_400_BAD_REQUEST,
        request=None,
        **kwargs
    ):
        """Return an error response with consistent structure."""
        meta = {
            "timestamp": timezone.now().isoformat(),
            "status_code": status_code,
        }

        if request:
            meta["path"] = request.path
            meta["method"] = request.method

        meta.update(kwargs.get("meta", {}))

        response_data = {
            "success": False,
            "message": message,
            "errors": errors,
            "error_code": error_code or "API_ERROR",
            "meta": meta,
        }

        return Response(response_data, status=status_code)

    @staticmethod
    def not_found(message="Resource not found", request=None):
        """Shorthand for 404 Not Found response."""
        return APIResponse.error(
            message=message,
            error_code="NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            request=request
        )

    @staticmethod
    def unauthorized(message="Authentication required", request=None):
        """Shorthand for 401 Unauthorized response."""
        return APIResponse.error(
            message=message,
            error_code="UNAUTHORIZED",
            status_code=status.HTTP_401_UNAUTHORIZED,
            request=request
        )

    @staticmethod
    def forbidden(message="Permission denied", request=None):
        """Shorthand for 403 Forbidden response."""
        return APIResponse.error(
            message=message,
            error_code="FORBIDDEN",
            status_code=status.HTTP_403_FORBIDDEN,
            request=request
        )

    @staticmethod
    def validation_error(errors, message="Validation failed", request=None):
        """Shorthand for validation error response."""
        return APIResponse.error(
            message=message,
            errors=errors,
            error_code="VALIDATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
            request=request
        )

    @staticmethod
    def rate_limited(message="Too many requests", retry_after=None, request=None):
        """Shorthand for 429 Too Many Requests response."""
        meta = {}
        if retry_after:
            meta["retry_after"] = retry_after

        return APIResponse.error(
            message=message,
            error_code="RATE_LIMITED",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            request=request,
            meta=meta
        )


class PaginatedAPIResponse:
    """
    Paginated response wrapper for list endpoints.

    Response Format:
    {
        "success": true,
        "message": "Data retrieved successfully",
        "data": [...],
        "meta": {...},
        "pagination": {
            "count": 100,
            "page": 1,
            "page_size": 20,
            "total_pages": 5,
            "next": "/api/v1/users/?page=2",
            "previous": null
        }
    }
    """

    @staticmethod
    def create(
        data,
        count,
        page,
        page_size,
        total_pages,
        next_link=None,
        previous_link=None,
        message="Data retrieved successfully",
        request=None,
    ):
        """Create a paginated response."""
        meta = {
            "timestamp": timezone.now().isoformat(),
        }

        if request:
            meta["path"] = request.path
            meta["method"] = request.method

        response_data = {
            "success": True,
            "message": message,
            "data": data,
            "meta": meta,
            "pagination": {
                "count": count,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages,
                "next": next_link,
                "previous": previous_link,
            }
        }

        return Response(response_data, status=status.HTTP_200_OK)

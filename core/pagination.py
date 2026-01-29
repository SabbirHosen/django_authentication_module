"""
Custom Pagination Classes

Provides consistent pagination with standardized response format.
"""
from rest_framework.pagination import PageNumberPagination, CursorPagination as BaseCursorPagination
from rest_framework.response import Response
from django.utils import timezone


class StandardPagination(PageNumberPagination):
    """
    Standard page number pagination with consistent response format.

    Query Parameters:
        - page: Page number (default: 1)
        - page_size: Items per page (default: 20, max: 100)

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
            "next": "http://api.example.com/users/?page=2",
            "previous": null
        }
    }
    """
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({
            "success": True,
            "message": "Data retrieved successfully",
            "data": data,
            "meta": {
                "timestamp": timezone.now().isoformat(),
                "path": self.request.path if self.request else None,
                "method": self.request.method if self.request else None,
            },
            "pagination": {
                "count": self.page.paginator.count,
                "page": self.page.number,
                "page_size": self.get_page_size(self.request),
                "total_pages": self.page.paginator.num_pages,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
            }
        })

    def get_paginated_response_schema(self, schema):
        """OpenAPI schema for paginated response."""
        return {
            "type": "object",
            "properties": {
                "success": {"type": "boolean", "example": True},
                "message": {"type": "string", "example": "Data retrieved successfully"},
                "data": schema,
                "meta": {
                    "type": "object",
                    "properties": {
                        "timestamp": {"type": "string", "format": "date-time"},
                        "path": {"type": "string"},
                        "method": {"type": "string"},
                    }
                },
                "pagination": {
                    "type": "object",
                    "properties": {
                        "count": {"type": "integer", "example": 100},
                        "page": {"type": "integer", "example": 1},
                        "page_size": {"type": "integer", "example": 20},
                        "total_pages": {"type": "integer", "example": 5},
                        "next": {"type": "string", "nullable": True},
                        "previous": {"type": "string", "nullable": True},
                    }
                }
            }
        }


class LargeResultsPagination(StandardPagination):
    """Pagination for endpoints that may return large datasets."""
    page_size = 50
    max_page_size = 500


class SmallResultsPagination(StandardPagination):
    """Pagination for endpoints with smaller result sets."""
    page_size = 10
    max_page_size = 50


class CursorPagination(BaseCursorPagination):
    """
    Cursor-based pagination for large datasets.

    Better performance for large datasets and real-time data.
    Does not allow jumping to arbitrary pages.

    Query Parameters:
        - cursor: Opaque cursor string
        - page_size: Items per page (default: 20, max: 100)
    """
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
    ordering = '-created_at'
    cursor_query_param = 'cursor'

    def get_paginated_response(self, data):
        return Response({
            "success": True,
            "message": "Data retrieved successfully",
            "data": data,
            "meta": {
                "timestamp": timezone.now().isoformat(),
                "path": self.request.path if self.request else None,
                "method": self.request.method if self.request else None,
            },
            "pagination": {
                "page_size": self.get_page_size(self.request),
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
            }
        })

"""
View Mixins

Provides reusable view functionality.
"""
from rest_framework import status
from core.responses import APIResponse, PaginatedAPIResponse
from core.pagination import StandardPagination


class APIResponseMixin:
    """
    Mixin that provides standardized API response methods for views.

    Usage:
        class MyView(APIResponseMixin, APIView):
            def get(self, request):
                data = {"key": "value"}
                return self.success_response(data, message="Data retrieved")
    """

    def success_response(self, data=None, message="Success", status_code=status.HTTP_200_OK, **kwargs):
        """Return a success response."""
        return APIResponse.success(
            data=data,
            message=message,
            status_code=status_code,
            request=self.request,
            **kwargs
        )

    def created_response(self, data=None, message="Created successfully", **kwargs):
        """Return a 201 Created response."""
        return APIResponse.created(data=data, message=message, request=self.request, **kwargs)

    def error_response(
        self,
        message="Error",
        errors=None,
        error_code=None,
        status_code=status.HTTP_400_BAD_REQUEST,
        **kwargs
    ):
        """Return an error response."""
        return APIResponse.error(
            message=message,
            errors=errors,
            error_code=error_code,
            status_code=status_code,
            request=self.request,
            **kwargs
        )

    def validation_error_response(self, errors, message="Validation failed"):
        """Return a validation error response."""
        return APIResponse.validation_error(errors=errors, message=message, request=self.request)

    def not_found_response(self, message="Resource not found"):
        """Return a 404 Not Found response."""
        return APIResponse.not_found(message=message, request=self.request)

    def unauthorized_response(self, message="Authentication required"):
        """Return a 401 Unauthorized response."""
        return APIResponse.unauthorized(message=message, request=self.request)

    def forbidden_response(self, message="Permission denied"):
        """Return a 403 Forbidden response."""
        return APIResponse.forbidden(message=message, request=self.request)


class SoftDeleteMixin:
    """
    Mixin for views that handle soft-deletable models.

    Provides soft delete and restore functionality.

    Usage:
        class MyViewSet(SoftDeleteMixin, ModelViewSet):
            queryset = MyModel.objects.all()
            serializer_class = MySerializer

    Endpoints added:
        - DELETE /{id}/ - Soft delete
        - POST /{id}/restore/ - Restore soft-deleted
        - DELETE /{id}/hard-delete/ - Permanent delete (if ALLOW_HARD_DELETE)
    """
    ALLOW_HARD_DELETE = False  # Override in subclass to enable

    def perform_destroy(self, instance):
        """Soft delete instead of hard delete."""
        instance.delete()

    def get_queryset(self):
        """
        Override to optionally include deleted items.

        Query params:
            - include_deleted=true: Include soft-deleted items
            - deleted_only=true: Only show soft-deleted items
        """
        queryset = super().get_queryset()

        include_deleted = self.request.query_params.get('include_deleted', '').lower() == 'true'
        deleted_only = self.request.query_params.get('deleted_only', '').lower() == 'true'

        if deleted_only and hasattr(queryset, 'deleted_only'):
            return queryset.model.objects.deleted_only()
        elif include_deleted and hasattr(queryset, 'with_deleted'):
            return queryset.model.objects.with_deleted()

        return queryset


class MultiSerializerMixin:
    """
    Mixin that allows different serializers for different actions.

    Usage:
        class MyViewSet(MultiSerializerMixin, ModelViewSet):
            queryset = MyModel.objects.all()
            serializer_class = MySerializer  # Default

            serializer_classes = {
                'list': MyListSerializer,
                'create': MyCreateSerializer,
                'retrieve': MyDetailSerializer,
            }
    """
    serializer_classes = {}

    def get_serializer_class(self):
        """Return serializer based on action."""
        return self.serializer_classes.get(
            self.action,
            super().get_serializer_class()
        )


class OwnerFilterMixin:
    """
    Mixin that filters queryset to only show objects owned by the current user.

    Expects the model to have a 'user' or 'owner' field.

    Usage:
        class MyViewSet(OwnerFilterMixin, ModelViewSet):
            queryset = MyModel.objects.all()
            serializer_class = MySerializer
            owner_field = 'user'  # Default, can override
    """
    owner_field = 'user'

    def get_queryset(self):
        """Filter queryset to only show user's own objects."""
        queryset = super().get_queryset()

        if self.request.user.is_authenticated:
            filter_kwargs = {self.owner_field: self.request.user}
            return queryset.filter(**filter_kwargs)

        return queryset.none()

    def perform_create(self, serializer):
        """Automatically set owner field on create."""
        save_kwargs = {self.owner_field: self.request.user}
        serializer.save(**save_kwargs)

"""
Custom Permission Classes

Provides role-based and custom permission checking.
"""
from rest_framework.permissions import BasePermission
from functools import wraps
from .exceptions import PermissionDeniedError, EmailNotVerifiedError


class IsEmailVerified(BasePermission):
    """
    Permission class that only allows access to users with verified email.
    """
    message = "Email verification required."

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return getattr(request.user, 'is_email_verified', False)


class IsActiveUser(BasePermission):
    """
    Permission class that only allows access to active users.
    """
    message = "Your account is not active."

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.is_active


class IsOwner(BasePermission):
    """
    Permission class that only allows owners to access their own objects.
    Expects the object to have a 'user' or 'owner' attribute.
    """
    message = "You can only access your own resources."

    def has_object_permission(self, request, view, obj):
        if not request.user.is_authenticated:
            return False

        # Check for 'user' or 'owner' attribute
        owner = getattr(obj, 'user', None) or getattr(obj, 'owner', None)
        if owner is None:
            return False

        return owner == request.user


class IsOwnerOrReadOnly(BasePermission):
    """
    Permission that allows read access to anyone, but write access only to owners.
    """
    message = "You can only modify your own resources."

    def has_object_permission(self, request, view, obj):
        # Read permissions for any request
        if request.method in ('GET', 'HEAD', 'OPTIONS'):
            return True

        # Write permissions only for owner
        owner = getattr(obj, 'user', None) or getattr(obj, 'owner', None)
        if owner is None:
            return False

        return owner == request.user


class HasRole(BasePermission):
    """
    Permission class to check if user has a specific role.

    Usage in views:
        permission_classes = [IsAuthenticated, HasRole]
        required_roles = ['admin', 'moderator']
    """
    message = "You do not have the required role to perform this action."

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        # Get required roles from view
        required_roles = getattr(view, 'required_roles', [])
        if not required_roles:
            return True

        # Check if user has role
        user_role = getattr(request.user, 'role', None)
        if user_role is None:
            return False

        return user_role.name in required_roles


class IsSuperUser(BasePermission):
    """
    Permission class that only allows superusers.
    """
    message = "Superuser access required."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_superuser


class IsStaff(BasePermission):
    """
    Permission class that only allows staff users.
    """
    message = "Staff access required."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_staff


# Decorators

def role_required(roles):
    """
    Decorator to check user roles on function-based views.

    Usage:
        @api_view(['GET'])
        @role_required(['admin', 'moderator'])
        def my_view(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise PermissionDeniedError("Authentication required")

            user_role = getattr(request.user, 'role', None)
            if user_role is None or user_role.name not in roles:
                raise PermissionDeniedError(f"Required role: {', '.join(roles)}")

            return view_func(request, *args, **kwargs)
        return wrapped_view
    return decorator


def email_verified_required(view_func):
    """
    Decorator to require email verification on function-based views.

    Usage:
        @api_view(['GET'])
        @email_verified_required
        def my_view(request):
            ...
    """
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDeniedError("Authentication required")

        if not getattr(request.user, 'is_email_verified', False):
            raise EmailNotVerifiedError()

        return view_func(request, *args, **kwargs)
    return wrapped_view

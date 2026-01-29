"""
Custom User Manager

Provides user creation and management functionality.
"""
from django.contrib.auth.models import BaseUserManager


class CustomUserManager(BaseUserManager):
    """
    Custom user manager for email-based authentication.
    """

    def create_user(self, email, password=None, **extra_fields):
        """
        Create and save a regular user.

        Args:
            email: User's email address
            password: User's password (optional for OAuth users)
            **extra_fields: Additional user fields

        Returns:
            User instance

        Raises:
            ValueError: If email is not provided
        """
        if not email:
            raise ValueError('Email address is required')

        email = self.normalize_email(email)

        # Set default values
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)

        user = self.model(email=email, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and save a superuser.

        Args:
            email: User's email address
            password: User's password

        Returns:
            User instance
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_email_verified', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True')

        return self.create_user(email, password, **extra_fields)

    def create_oauth_user(self, email, provider, provider_id, **extra_fields):
        """
        Create a user from OAuth provider.

        Args:
            email: User's email from OAuth provider
            provider: OAuth provider name (e.g., 'google')
            provider_id: User ID from OAuth provider
            **extra_fields: Additional user fields

        Returns:
            User instance
        """
        extra_fields.setdefault('is_email_verified', True)
        extra_fields.setdefault('auth_provider', provider)

        if provider == 'google':
            extra_fields['google_id'] = provider_id

        return self.create_user(email=email, password=None, **extra_fields)

    def get_by_natural_key(self, email):
        """Get user by email (case-insensitive)."""
        return self.get(email__iexact=email)

    def active(self):
        """Return only active users."""
        return self.filter(is_active=True, is_deleted=False)

    def verified(self):
        """Return only verified users."""
        return self.filter(is_email_verified=True, is_active=True, is_deleted=False)

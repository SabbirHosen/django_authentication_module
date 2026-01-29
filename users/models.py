"""
User Models

Defines the custom user model with UUID, extended profile fields,
role-based permissions, and OTP management.
"""
import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.conf import settings

from core.mixins.models import SoftDeleteMixin, SoftDeleteManager, AllObjectsManager
from core.storage import upload_to_path, delete_file
from .managers import CustomUserManager


class Role(models.Model):
    """
    User roles for permission management.

    Roles can have associated permissions stored as a JSON list.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    name = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Role name (e.g., 'admin', 'moderator', 'user')"
    )
    description = models.TextField(
        blank=True,
        help_text="Role description"
    )
    permissions = models.JSONField(
        default=list,
        help_text="List of permission strings"
    )
    is_default = models.BooleanField(
        default=False,
        help_text="If true, new users get this role automatically"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'roles'
        ordering = ['name']
        verbose_name = 'Role'
        verbose_name_plural = 'Roles'

    def __str__(self):
        return self.name

    def has_permission(self, permission):
        """Check if role has a specific permission."""
        return permission in self.permissions

    @classmethod
    def get_default_role(cls):
        """Get the default role for new users."""
        return cls.objects.filter(is_default=True).first()


class UserManager(CustomUserManager, SoftDeleteManager):
    """Combined manager with soft delete support."""
    pass


class User(AbstractBaseUser, PermissionsMixin, SoftDeleteMixin):
    """
    Custom User model with:
    - UUID primary key
    - Email-based authentication
    - Extended profile fields
    - Soft delete support
    - Role-based permissions
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique user identifier"
    )

    # Authentication fields
    email = models.EmailField(
        unique=True,
        db_index=True,
        help_text="Email address (used for login)"
    )
    password = models.CharField(
        max_length=128,
        blank=True,
        null=True,
        help_text="Hashed password (null for OAuth-only users)"
    )

    # Profile fields
    first_name = models.CharField(
        max_length=150,
        blank=True,
        help_text="First name"
    )
    last_name = models.CharField(
        max_length=150,
        blank=True,
        help_text="Last name"
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        db_index=True,
        help_text="Phone number"
    )
    avatar = models.ImageField(
        upload_to=upload_to_path('avatars'),
        blank=True,
        null=True,
        help_text="Avatar image"
    )
    bio = models.TextField(
        blank=True,
        null=True,
        max_length=500,
        help_text="Short biography"
    )
    date_of_birth = models.DateField(
        blank=True,
        null=True,
        help_text="Date of birth"
    )

    # Status flags
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether the user account is active"
    )
    is_staff = models.BooleanField(
        default=False,
        help_text="Whether the user can access admin site"
    )
    is_email_verified = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Whether the email has been verified"
    )

    # Role and permissions
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        help_text="User role for permissions"
    )

    # OAuth fields
    google_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        unique=True,
        db_index=True,
        help_text="Google OAuth ID"
    )
    auth_provider = models.CharField(
        max_length=50,
        default='email',
        db_index=True,
        help_text="Authentication provider (email, google, etc.)"
    )

    # Metadata
    last_login_ip = models.GenericIPAddressField(
        blank=True,
        null=True,
        help_text="IP address of last login"
    )
    last_login_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="Timestamp of last login"
    )
    date_joined = models.DateTimeField(
        default=timezone.now,
        help_text="Date when user registered"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Record creation timestamp"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Record update timestamp"
    )

    objects = UserManager()
    all_objects = AllObjectsManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users'
        ordering = ['-created_at']
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        indexes = [
            models.Index(fields=['email', 'is_active']),
            models.Index(fields=['is_email_verified', 'is_active']),
            models.Index(fields=['auth_provider', 'is_active']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        """Return the user's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name or self.last_name or self.email

    def get_short_name(self):
        """Return the short name for the user."""
        return self.first_name or self.email.split('@')[0]

    def has_role(self, role_name):
        """Check if user has a specific role."""
        return self.role and self.role.name == role_name

    def has_any_role(self, role_names):
        """Check if user has any of the specified roles."""
        return self.role and self.role.name in role_names

    def has_permission_string(self, permission):
        """Check if user has a specific permission through their role."""
        if self.is_superuser:
            return True
        return self.role and self.role.has_permission(permission)

    def update_last_login(self, ip_address=None):
        """Update last login timestamp and IP."""
        self.last_login_at = timezone.now()
        if ip_address:
            self.last_login_ip = ip_address
        self.save(update_fields=['last_login_at', 'last_login_ip'])

    @property
    def avatar_url(self):
        """Get avatar URL or None."""
        if self.avatar and hasattr(self.avatar, 'url'):
            return self.avatar.url
        return None

    def delete_avatar(self):
        """Delete the current avatar file."""
        if self.avatar:
            delete_file(self.avatar)
            self.avatar = None
            self.save(update_fields=['avatar'])


class OTP(models.Model):
    """
    One-Time Password model for email verification and passwordless login.

    Stores OTP codes with expiration tracking.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='otp',
        help_text="User this OTP belongs to"
    )
    code = models.CharField(
        max_length=10,
        help_text="OTP code"
    )
    purpose = models.CharField(
        max_length=50,
        default='verification',
        db_index=True,
        help_text="Purpose: verification, login, password_reset"
    )
    attempts = models.PositiveSmallIntegerField(
        default=0,
        help_text="Number of failed verification attempts"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="When OTP was created"
    )
    expires_at = models.DateTimeField(
        help_text="When OTP expires"
    )

    class Meta:
        db_table = 'user_otps'
        verbose_name = 'OTP'
        verbose_name_plural = 'OTPs'
        indexes = [
            models.Index(fields=['user', 'purpose']),
            models.Index(fields=['expires_at']),
        ]

    def __str__(self):
        return f"OTP for {self.user.email} ({self.purpose})"

    def save(self, *args, **kwargs):
        # Set expiration time if not set
        if not self.expires_at:
            expiration_minutes = getattr(settings, 'OTP_EXPIRATION_MINUTES', 5)
            self.expires_at = timezone.now() + timezone.timedelta(minutes=expiration_minutes)
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        """Check if OTP has expired."""
        return timezone.now() > self.expires_at

    @property
    def is_valid(self):
        """Check if OTP is still valid (not expired and not too many attempts)."""
        max_attempts = getattr(settings, 'OTP_MAX_ATTEMPTS', 3)
        return not self.is_expired and self.attempts < max_attempts

    def verify(self, code):
        """
        Verify the OTP code.

        Args:
            code: The OTP code to verify

        Returns:
            True if valid, False otherwise
        """
        if not self.is_valid:
            return False

        if self.code == code:
            return True

        # Increment failed attempts
        self.attempts += 1
        self.save(update_fields=['attempts'])
        return False

    @classmethod
    def create_for_user(cls, user, purpose='verification'):
        """
        Create a new OTP for a user, replacing any existing one.

        Args:
            user: User instance
            purpose: OTP purpose (verification, login, password_reset)

        Returns:
            OTP instance
        """
        from core.utils import generate_otp

        # Delete existing OTP for this user/purpose
        cls.objects.filter(user=user).delete()

        otp_length = getattr(settings, 'OTP_LENGTH', 6)
        code = generate_otp(otp_length)

        return cls.objects.create(
            user=user,
            code=code,
            purpose=purpose
        )


class UserSession(models.Model):
    """
    Track user sessions for security and analytics.

    Useful for "logout from all devices" functionality.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sessions',
        help_text="User this session belongs to"
    )
    token_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="JWT token ID (jti)"
    )
    device_info = models.CharField(
        max_length=500,
        blank=True,
        null=True,
        help_text="User agent string"
    )
    ip_address = models.GenericIPAddressField(
        blank=True,
        null=True,
        help_text="IP address"
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether session is active"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Session creation time"
    )
    last_activity = models.DateTimeField(
        auto_now=True,
        help_text="Last activity timestamp"
    )
    expires_at = models.DateTimeField(
        help_text="Session expiration time"
    )

    class Meta:
        db_table = 'user_sessions'
        ordering = ['-created_at']
        verbose_name = 'User Session'
        verbose_name_plural = 'User Sessions'
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['token_id']),
            models.Index(fields=['expires_at']),
        ]

    def __str__(self):
        return f"Session for {self.user.email}"

    def invalidate(self):
        """Invalidate this session."""
        self.is_active = False
        self.save(update_fields=['is_active'])

    @classmethod
    def invalidate_all_for_user(cls, user):
        """Invalidate all sessions for a user."""
        cls.objects.filter(user=user, is_active=True).update(is_active=False)

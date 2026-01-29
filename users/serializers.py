"""
User Serializers

Provides serializers for user-related API endpoints.
"""
from rest_framework import serializers
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.validators import EmailValidator
from django.core.exceptions import ValidationError as DjangoValidationError

from .models import User, Role


class RoleSerializer(serializers.ModelSerializer):
    """Serializer for Role model."""

    class Meta:
        model = Role
        fields = ['id', 'name', 'description', 'permissions']
        read_only_fields = ['id']


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model.
    Used for user profile and listings.
    """
    role = RoleSerializer(read_only=True)
    full_name = serializers.CharField(read_only=True)
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'full_name',
            'phone', 'avatar_url', 'bio', 'date_of_birth',
            'is_email_verified', 'role', 'auth_provider',
            'date_joined', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'email', 'is_email_verified', 'auth_provider',
            'date_joined', 'created_at', 'updated_at'
        ]

    def get_avatar_url(self, obj) -> str | None:
        """Return full absolute avatar URL."""
        if obj.avatar and hasattr(obj.avatar, 'url'):
            url = obj.avatar.url
            # S3 returns absolute URL, local storage returns relative
            if url.startswith('http'):
                return url
            # Build absolute URL for local storage
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(url)
            return url
        return None


class UserListSerializer(serializers.ModelSerializer):
    """Minimal serializer for user listings."""
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'avatar_url', 'is_email_verified']

    def get_avatar_url(self, obj) -> str | None:
        """Return full absolute avatar URL."""
        if obj.avatar and hasattr(obj.avatar, 'url'):
            url = obj.avatar.url
            # S3 returns absolute URL, local storage returns relative
            if url.startswith('http'):
                return url
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(url)
            return url
        return None


class RegisterSerializer(serializers.Serializer):
    """Serializer for user registration."""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)

    def validate_email(self, value):
        """Validate email format and uniqueness."""
        # Validate email format
        validator = EmailValidator()
        try:
            validator(value)
        except DjangoValidationError:
            raise serializers.ValidationError("Enter a valid email address.")

        # Check uniqueness
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def validate_password(self, value):
        """Validate password strength."""
        validate_password(value)
        return value

    def validate(self, data):
        """Validate passwords match."""
        if data.get('password') != data.get('password_confirm'):
            raise serializers.ValidationError({
                'password_confirm': "Passwords do not match."
            })
        return data


class LoginSerializer(serializers.Serializer):
    """Serializer for login."""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class TokenResponseSerializer(serializers.Serializer):
    """Serializer for token response."""
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserSerializer()


class RefreshTokenSerializer(serializers.Serializer):
    """Serializer for token refresh."""
    refresh = serializers.CharField()


class VerifyEmailSerializer(serializers.Serializer):
    """Serializer for email verification with OTP."""
    email = serializers.EmailField()
    otp = serializers.CharField(min_length=4, max_length=10)


class ResendVerificationSerializer(serializers.Serializer):
    """Serializer for resending verification email."""
    email = serializers.EmailField()

    def validate_email(self, value):
        """Validate user exists and is not already verified."""
        try:
            user = User.objects.get(email__iexact=value)
            if user.is_email_verified:
                raise serializers.ValidationError("Email is already verified.")
        except User.DoesNotExist:
            raise serializers.ValidationError("User not found.")
        return value.lower()


class OTPRequestSerializer(serializers.Serializer):
    """Serializer for OTP request (login/verification)."""
    email = serializers.EmailField()


class OTPLoginSerializer(serializers.Serializer):
    """Serializer for OTP-based login."""
    email = serializers.EmailField()
    otp = serializers.CharField(min_length=4, max_length=10)


class PasswordResetRequestSerializer(serializers.Serializer):
    """Serializer for password reset request."""
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer for password reset confirmation."""
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    def validate_password(self, value):
        """Validate password strength."""
        validate_password(value)
        return value

    def validate(self, data):
        """Validate passwords match."""
        if data.get('password') != data.get('password_confirm'):
            raise serializers.ValidationError({
                'password_confirm': "Passwords do not match."
            })
        return data


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for password change."""
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        """Validate password strength."""
        validate_password(value)
        return value

    def validate(self, data):
        """Validate passwords match."""
        if data.get('new_password') != data.get('new_password_confirm'):
            raise serializers.ValidationError({
                'new_password_confirm': "Passwords do not match."
            })
        return data


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile."""

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone', 'avatar', 'bio', 'date_of_birth']

    def validate_phone(self, value):
        """Basic phone validation."""
        if value:
            # Remove common formatting characters
            cleaned = ''.join(c for c in value if c.isdigit() or c == '+')
            if len(cleaned) < 10:
                raise serializers.ValidationError("Phone number is too short.")
        return value


class GoogleAuthSerializer(serializers.Serializer):
    """Serializer for Google OAuth."""
    token = serializers.CharField(help_text="Google OAuth ID token")


class LogoutSerializer(serializers.Serializer):
    """Serializer for logout."""
    refresh = serializers.CharField(required=False, help_text="Refresh token to blacklist")


class AvatarUploadSerializer(serializers.Serializer):
    """Serializer for avatar upload."""
    avatar = serializers.ImageField(
        help_text="Avatar image file (JPG, PNG, GIF, WebP). Max size: 2MB"
    )

    def validate_avatar(self, value):
        """Validate avatar file."""
        from django.conf import settings
        from core.storage import ALLOWED_IMAGE_EXTENSIONS, validate_file_extension, get_file_size_mb

        # Validate file extension
        if not validate_file_extension(value.name, ALLOWED_IMAGE_EXTENSIONS):
            raise serializers.ValidationError(
                f"Invalid file type. Allowed: {', '.join(ALLOWED_IMAGE_EXTENSIONS)}"
            )

        # Validate file size
        max_size_mb = getattr(settings, 'MAX_AVATAR_SIZE_MB', 2.0)
        file_size_mb = get_file_size_mb(value)
        if file_size_mb > max_size_mb:
            raise serializers.ValidationError(
                f"File too large. Maximum size: {max_size_mb}MB"
            )

        return value

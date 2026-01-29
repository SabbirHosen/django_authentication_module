"""
Authentication Service

Handles authentication business logic.
"""
import logging
from django.conf import settings
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from core.exceptions import (
    ValidationError,
    AuthenticationError,
    InvalidCredentialsError,
    AccountDisabledError,
    EmailNotVerifiedError,
    OTPExpiredError,
    OTPInvalidError,
    OTPAlreadySentError,
    NotFoundError,
    TokenInvalidError,
)
from core.utils import decode_uid, get_client_ip
from users.models import User, OTP, Role
from users.tokens import account_activation_token, password_reset_token
from .email import EmailService

logger = logging.getLogger('users')


class AuthService:
    """
    Service for handling authentication operations.
    """

    @staticmethod
    def register_user(email, password, request=None, **extra_fields):
        """
        Register a new user.

        Args:
            email: User's email
            password: User's password
            request: HTTP request object
            **extra_fields: Additional user fields

        Returns:
            User instance

        Raises:
            ValidationError: If email already exists
        """
        # Check if email exists
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email already exists")

        # Get default role
        default_role = Role.get_default_role()

        # Create user
        user = User.objects.create_user(
            email=email,
            password=password,
            role=default_role,
            **extra_fields
        )

        # Determine verification method
        verification_method = getattr(settings, 'EMAIL_VERIFICATION_METHOD', 'link')
        email_verification_enabled = getattr(settings, 'ACCOUNT_EMAIL_VERIFICATION', 'mandatory') != 'none'

        if email_verification_enabled:
            if verification_method == 'otp':
                # Send OTP
                AuthService.send_verification_otp(user, request)
            else:
                # Send verification link
                EmailService.send_verification_email(user, request)

        logger.info(f"User registered: {email}")
        return user

    @staticmethod
    def login_user(email, password, request=None):
        """
        Authenticate user with email and password.

        Args:
            email: User's email
            password: User's password
            request: HTTP request object

        Returns:
            dict with 'user', 'access', 'refresh' tokens

        Raises:
            InvalidCredentialsError: If credentials are invalid
            AccountDisabledError: If account is disabled
            EmailNotVerifiedError: If email not verified (when required)
        """
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise InvalidCredentialsError()

        if not user.check_password(password):
            raise InvalidCredentialsError()

        if not user.is_active:
            raise AccountDisabledError()

        # Check email verification if required
        verification_required = getattr(settings, 'ACCOUNT_EMAIL_VERIFICATION', 'mandatory') == 'mandatory'
        if verification_required and not user.is_email_verified:
            raise EmailNotVerifiedError()

        # Update last login
        ip_address = get_client_ip(request) if request else None
        user.update_last_login(ip_address)

        # Generate tokens
        refresh = RefreshToken.for_user(user)

        # Add custom claims
        refresh['email'] = user.email
        if user.role:
            refresh['role'] = user.role.name

        logger.info(f"User logged in: {email}")

        return {
            'user': user,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }

    @staticmethod
    def login_with_otp(email, otp_code, request=None):
        """
        Authenticate user with OTP (passwordless login).

        Args:
            email: User's email
            otp_code: OTP code
            request: HTTP request object

        Returns:
            dict with 'user', 'access', 'refresh' tokens

        Raises:
            NotFoundError: If user not found
            OTPInvalidError: If OTP is invalid
            OTPExpiredError: If OTP has expired
        """
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise NotFoundError("User not found")

        try:
            otp = OTP.objects.get(user=user, purpose='login')
        except OTP.DoesNotExist:
            raise OTPInvalidError("No OTP found. Please request a new one")

        if otp.is_expired:
            otp.delete()
            raise OTPExpiredError()

        if not otp.verify(otp_code):
            if otp.attempts >= getattr(settings, 'OTP_MAX_ATTEMPTS', 3):
                otp.delete()
                raise OTPInvalidError("Too many failed attempts. Please request a new OTP")
            raise OTPInvalidError()

        # OTP is valid - delete it and log in user
        otp.delete()

        # Activate user if not already
        if not user.is_active:
            user.is_active = True
        if not user.is_email_verified:
            user.is_email_verified = True
        user.save(update_fields=['is_active', 'is_email_verified'])

        # Update last login
        ip_address = get_client_ip(request) if request else None
        user.update_last_login(ip_address)

        # Generate tokens
        refresh = RefreshToken.for_user(user)
        refresh['email'] = user.email
        if user.role:
            refresh['role'] = user.role.name

        logger.info(f"User logged in via OTP: {email}")

        return {
            'user': user,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }

    @staticmethod
    def send_login_otp(email, request=None):
        """
        Send OTP for passwordless login.

        Args:
            email: User's email
            request: HTTP request object

        Returns:
            User instance

        Raises:
            NotFoundError: If user not found
            OTPAlreadySentError: If OTP was recently sent
        """
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise NotFoundError("User not found")

        # Check for existing valid OTP
        try:
            existing_otp = OTP.objects.get(user=user, purpose='login')
            if existing_otp.is_valid:
                # OTP still valid - don't send new one
                remaining = (existing_otp.expires_at - timezone.now()).seconds
                raise OTPAlreadySentError(
                    f"OTP already sent. Please wait {remaining} seconds before requesting a new one"
                )
            # OTP expired - delete it
            existing_otp.delete()
        except OTP.DoesNotExist:
            pass

        # Create new OTP
        otp = OTP.create_for_user(user, purpose='login')

        # Send email
        EmailService.send_otp_email(user, otp.code, purpose='login', request=request)

        logger.info(f"Login OTP sent to: {email}")
        return user

    @staticmethod
    def send_verification_otp(user, request=None):
        """
        Send OTP for email verification.

        Args:
            user: User instance
            request: HTTP request object

        Returns:
            OTP instance
        """
        # Delete any existing verification OTP
        OTP.objects.filter(user=user, purpose='verification').delete()

        # Create new OTP
        otp = OTP.create_for_user(user, purpose='verification')

        # Send email
        EmailService.send_otp_email(user, otp.code, purpose='verification', request=request)

        logger.info(f"Verification OTP sent to: {user.email}")
        return otp

    @staticmethod
    def verify_email_with_token(uidb64, token):
        """
        Verify email using token from verification link.

        Args:
            uidb64: Base64 encoded user ID
            token: Verification token

        Returns:
            User instance

        Raises:
            TokenInvalidError: If token is invalid
        """
        uid = decode_uid(uidb64)
        if not uid:
            raise TokenInvalidError("Invalid verification link")

        try:
            user = User.objects.get(pk=uid)
        except (User.DoesNotExist, ValueError):
            raise TokenInvalidError("Invalid verification link")

        if not account_activation_token.check_token(user, token):
            raise TokenInvalidError("Verification link has expired or is invalid")

        # Verify the email
        user.is_email_verified = True
        user.is_active = True
        user.save(update_fields=['is_email_verified', 'is_active'])

        logger.info(f"Email verified: {user.email}")
        return user

    @staticmethod
    def verify_email_with_otp(email, otp_code):
        """
        Verify email using OTP.

        Args:
            email: User's email
            otp_code: OTP code

        Returns:
            User instance

        Raises:
            NotFoundError: If user not found
            OTPInvalidError: If OTP is invalid
            OTPExpiredError: If OTP has expired
        """
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise NotFoundError("User not found")

        try:
            otp = OTP.objects.get(user=user, purpose='verification')
        except OTP.DoesNotExist:
            raise OTPInvalidError("No OTP found. Please request a new one")

        if otp.is_expired:
            otp.delete()
            raise OTPExpiredError()

        if not otp.verify(otp_code):
            if otp.attempts >= getattr(settings, 'OTP_MAX_ATTEMPTS', 3):
                otp.delete()
                raise OTPInvalidError("Too many failed attempts. Please request a new OTP")
            raise OTPInvalidError()

        # OTP is valid
        otp.delete()

        # Verify email
        user.is_email_verified = True
        user.is_active = True
        user.save(update_fields=['is_email_verified', 'is_active'])

        logger.info(f"Email verified via OTP: {user.email}")
        return user

    @staticmethod
    def request_password_reset(email, request=None):
        """
        Send password reset email.

        Args:
            email: User's email
            request: HTTP request object

        Returns:
            bool: True (always, to prevent email enumeration)
        """
        try:
            user = User.objects.get(email__iexact=email, is_active=True)
            EmailService.send_password_reset_email(user, request)
            logger.info(f"Password reset email sent to: {email}")
        except User.DoesNotExist:
            # Don't reveal if email exists
            pass

        return True

    @staticmethod
    def reset_password(uidb64, token, new_password):
        """
        Reset password using token from email.

        Args:
            uidb64: Base64 encoded user ID
            token: Reset token
            new_password: New password

        Returns:
            User instance

        Raises:
            TokenInvalidError: If token is invalid
        """
        uid = decode_uid(uidb64)
        if not uid:
            raise TokenInvalidError("Invalid reset link")

        try:
            user = User.objects.get(pk=uid)
        except (User.DoesNotExist, ValueError):
            raise TokenInvalidError("Invalid reset link")

        if not password_reset_token.check_token(user, token):
            raise TokenInvalidError("Reset link has expired or is invalid")

        # Set new password
        user.set_password(new_password)
        user.save()

        logger.info(f"Password reset for: {user.email}")
        return user

    @staticmethod
    def change_password(user, current_password, new_password):
        """
        Change user's password.

        Args:
            user: User instance
            current_password: Current password
            new_password: New password

        Returns:
            User instance

        Raises:
            ValidationError: If current password is incorrect
        """
        if not user.check_password(current_password):
            raise ValidationError("Current password is incorrect")

        user.set_password(new_password)
        user.save()

        logger.info(f"Password changed for: {user.email}")
        return user

    @staticmethod
    def logout(refresh_token):
        """
        Logout by blacklisting the refresh token.

        Args:
            refresh_token: Refresh token string

        Returns:
            bool: True if successful
        """
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return True
        except Exception as e:
            logger.warning(f"Logout failed: {str(e)}")
            return False

    @staticmethod
    def logout_all_devices(user):
        """
        Logout from all devices by blacklisting all tokens.

        Args:
            user: User instance

        Returns:
            int: Number of tokens blacklisted
        """
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken

        tokens = OutstandingToken.objects.filter(user=user)
        count = 0

        for token in tokens:
            try:
                BlacklistedToken.objects.get_or_create(token=token)
                count += 1
            except Exception:
                pass

        logger.info(f"Logged out all devices for: {user.email} ({count} tokens)")
        return count

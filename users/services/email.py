"""
Email Service

Handles all email-related operations for authentication.
"""
import logging
from django.conf import settings
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.contrib.sites.shortcuts import get_current_site

from core.utils import encode_uid
from users.tokens import account_activation_token, password_reset_token

logger = logging.getLogger('users')


class EmailService:
    """
    Service for sending authentication-related emails.
    """

    @staticmethod
    def get_email_context(request, user, token_generator, url_name):
        """
        Build common email context.

        Args:
            request: HTTP request object
            user: User instance
            token_generator: Token generator to use
            url_name: URL name for the verification link

        Returns:
            Dictionary with email context
        """
        if request:
            current_site = get_current_site(request)
            domain = current_site.domain
            protocol = 'https' if request.is_secure() else 'http'
        else:
            domain = getattr(settings, 'SITE_DOMAIN', 'localhost:8000')
            protocol = 'https' if getattr(settings, 'USE_HTTPS', False) else 'http'

        uid = encode_uid(user.pk)
        token = token_generator.make_token(user)

        # Build verification URL
        frontend_url = getattr(settings, 'FRONTEND_URL', None)
        if frontend_url:
            # Use frontend URL for SPA applications
            verification_url = f"{frontend_url}/auth/{url_name}?uid={uid}&token={token}"
        else:
            # Use backend URL
            verification_url = f"{protocol}://{domain}/api/v1/auth/{url_name}/{uid}/{token}/"

        return {
            'user': user,
            'domain': domain,
            'protocol': protocol,
            'uid': uid,
            'token': token,
            'verification_url': verification_url,
            'site_name': getattr(settings, 'SITE_NAME', 'Django API'),
        }

    @classmethod
    def send_verification_email(cls, user, request=None):
        """
        Send email verification link.

        Args:
            user: User instance
            request: HTTP request object (optional)

        Returns:
            bool: True if email sent successfully
        """
        context = cls.get_email_context(
            request=request,
            user=user,
            token_generator=account_activation_token,
            url_name='verify-email'
        )

        subject = f"Verify your email - {context['site_name']}"

        try:
            html_message = render_to_string('users/emails/verification_email.html', context)

            send_mail(
                subject=subject,
                message=f"Click this link to verify your email: {context['verification_url']}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )

            logger.info(f"Verification email sent to {user.email}")
            return True

        except Exception as e:
            logger.error(f"Failed to send verification email to {user.email}: {str(e)}")
            return False

    @classmethod
    def send_otp_email(cls, user, otp_code, purpose='verification', request=None):
        """
        Send OTP code via email.

        Args:
            user: User instance
            otp_code: The OTP code to send
            purpose: Purpose of OTP (verification, login, password_reset)
            request: HTTP request object (optional)

        Returns:
            bool: True if email sent successfully
        """
        site_name = getattr(settings, 'SITE_NAME', 'Django API')
        expiration_minutes = getattr(settings, 'OTP_EXPIRATION_MINUTES', 5)

        purpose_messages = {
            'verification': 'verify your email',
            'login': 'log in to your account',
            'password_reset': 'reset your password',
        }

        context = {
            'user': user,
            'otp_code': otp_code,
            'purpose': purpose_messages.get(purpose, 'complete your action'),
            'expiration_minutes': expiration_minutes,
            'site_name': site_name,
        }

        subject = f"Your verification code - {site_name}"

        try:
            html_message = render_to_string('users/emails/otp_email.html', context)

            send_mail(
                subject=subject,
                message=f"Your verification code is: {otp_code}. It expires in {expiration_minutes} minutes.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )

            logger.info(f"OTP email sent to {user.email} for {purpose}")
            return True

        except Exception as e:
            logger.error(f"Failed to send OTP email to {user.email}: {str(e)}")
            return False

    @classmethod
    def send_password_reset_email(cls, user, request=None):
        """
        Send password reset link.

        Args:
            user: User instance
            request: HTTP request object (optional)

        Returns:
            bool: True if email sent successfully
        """
        context = cls.get_email_context(
            request=request,
            user=user,
            token_generator=password_reset_token,
            url_name='password-reset-confirm'
        )

        subject = f"Reset your password - {context['site_name']}"

        try:
            html_message = render_to_string('users/emails/password_reset_email.html', context)

            send_mail(
                subject=subject,
                message=f"Click this link to reset your password: {context['verification_url']}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )

            logger.info(f"Password reset email sent to {user.email}")
            return True

        except Exception as e:
            logger.error(f"Failed to send password reset email to {user.email}: {str(e)}")
            return False

    @classmethod
    def send_welcome_email(cls, user, request=None):
        """
        Send welcome email after successful registration.

        Args:
            user: User instance
            request: HTTP request object (optional)

        Returns:
            bool: True if email sent successfully
        """
        site_name = getattr(settings, 'SITE_NAME', 'Django API')

        context = {
            'user': user,
            'site_name': site_name,
            'login_url': getattr(settings, 'FRONTEND_URL', '') + '/login',
        }

        subject = f"Welcome to {site_name}!"

        try:
            html_message = render_to_string('users/emails/welcome_email.html', context)

            send_mail(
                subject=subject,
                message=f"Welcome to {site_name}, {user.get_short_name()}!",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=False,
            )

            logger.info(f"Welcome email sent to {user.email}")
            return True

        except Exception as e:
            logger.error(f"Failed to send welcome email to {user.email}: {str(e)}")
            return False

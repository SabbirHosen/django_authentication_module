"""
Google OAuth Service

Handles Google OAuth authentication.
"""
import logging
from django.conf import settings
from google.oauth2 import id_token
from google.auth.transport import requests

from core.exceptions import AuthenticationError, ValidationError
from users.models import User, Role
from rest_framework_simplejwt.tokens import RefreshToken

logger = logging.getLogger('users')


class GoogleOAuthService:
    """
    Service for handling Google OAuth authentication.
    """

    @staticmethod
    def verify_google_token(token):
        """
        Verify Google OAuth ID token.

        Args:
            token: Google OAuth ID token

        Returns:
            dict with user info from Google

        Raises:
            AuthenticationError: If token is invalid
        """
        client_id = settings.GOOGLE_OAUTH_CLIENT_ID

        if not client_id:
            raise ValidationError("Google OAuth is not configured")

        try:
            # Verify the token
            idinfo = id_token.verify_oauth2_token(
                token,
                requests.Request(),
                client_id
            )

            # Verify the issuer
            if idinfo['iss'] not in ['accounts.google.com', 'https://accounts.google.com']:
                raise AuthenticationError("Invalid token issuer")

            # Verify email is present and verified
            if not idinfo.get('email_verified', False):
                raise AuthenticationError("Google email is not verified")

            return {
                'google_id': idinfo['sub'],
                'email': idinfo['email'],
                'first_name': idinfo.get('given_name', ''),
                'last_name': idinfo.get('family_name', ''),
                'avatar': idinfo.get('picture', ''),
            }

        except ValueError as e:
            logger.warning(f"Invalid Google token: {str(e)}")
            raise AuthenticationError("Invalid Google token")

    @classmethod
    def authenticate(cls, token, request=None):
        """
        Authenticate user with Google OAuth token.

        Creates a new user if one doesn't exist.

        Args:
            token: Google OAuth ID token
            request: HTTP request object

        Returns:
            dict with 'user', 'access', 'refresh', 'is_new_user'

        Raises:
            AuthenticationError: If authentication fails
        """
        # Verify the token
        google_data = cls.verify_google_token(token)

        # Check if user exists by Google ID
        user = User.objects.filter(google_id=google_data['google_id']).first()

        is_new_user = False

        if not user:
            # Check if user exists by email
            user = User.objects.filter(email__iexact=google_data['email']).first()

            if user:
                # Link existing account to Google
                if user.google_id and user.google_id != google_data['google_id']:
                    raise AuthenticationError(
                        "This email is already linked to a different Google account"
                    )

                user.google_id = google_data['google_id']
                if not user.avatar:
                    user.avatar = google_data['avatar']
                user.save(update_fields=['google_id', 'avatar'])

                logger.info(f"Linked Google account to existing user: {user.email}")

            else:
                # Create new user
                is_new_user = True
                default_role = Role.get_default_role()

                user = User.objects.create_oauth_user(
                    email=google_data['email'],
                    provider='google',
                    provider_id=google_data['google_id'],
                    first_name=google_data['first_name'],
                    last_name=google_data['last_name'],
                    avatar=google_data['avatar'],
                    role=default_role,
                )

                logger.info(f"Created new user from Google OAuth: {user.email}")

        # Ensure user is active
        if not user.is_active:
            raise AuthenticationError("This account has been disabled")

        # Update last login
        from core.utils import get_client_ip
        ip_address = get_client_ip(request) if request else None
        user.update_last_login(ip_address)

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        refresh['email'] = user.email
        if user.role:
            refresh['role'] = user.role.name

        return {
            'user': user,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'is_new_user': is_new_user,
        }

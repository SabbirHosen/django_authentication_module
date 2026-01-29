"""
Token Generation Utilities

Provides token generation for email verification and password reset.
"""
from django.contrib.auth.tokens import PasswordResetTokenGenerator
import six


class AccountActivationTokenGenerator(PasswordResetTokenGenerator):
    """
    Token generator for email verification.

    Generates unique tokens based on:
    - User's primary key
    - Timestamp
    - User's active status
    - User's email verification status
    """

    def _make_hash_value(self, user, timestamp):
        """Generate hash value for the token."""
        return (
            six.text_type(user.pk) +
            six.text_type(timestamp) +
            six.text_type(user.is_active) +
            six.text_type(user.is_email_verified)
        )


class PasswordResetTokenGenerator(PasswordResetTokenGenerator):
    """
    Token generator for password reset.

    Generates unique tokens based on:
    - User's primary key
    - Timestamp
    - User's password (invalidates token after password change)
    - User's last login
    """

    def _make_hash_value(self, user, timestamp):
        """Generate hash value for the token."""
        login_timestamp = '' if user.last_login is None else user.last_login.replace(microsecond=0, tzinfo=None)
        return (
            six.text_type(user.pk) +
            six.text_type(timestamp) +
            six.text_type(user.password) +
            six.text_type(login_timestamp)
        )


# Token generator instances
account_activation_token = AccountActivationTokenGenerator()
password_reset_token = PasswordResetTokenGenerator()

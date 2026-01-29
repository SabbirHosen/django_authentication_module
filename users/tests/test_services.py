"""
Tests for User services.
"""
from django.test import TestCase, override_settings
from django.core import mail

from users.models import User, Role
from users.services import AuthService, EmailService
from core.exceptions import (
    ValidationError,
    InvalidCredentialsError,
    AccountDisabledError,
    EmailNotVerifiedError,
    OTPExpiredError,
    OTPInvalidError,
    TokenInvalidError,
)


class AuthServiceTest(TestCase):
    """Tests for AuthService."""

    def setUp(self):
        """Set up test data."""
        self.user_data = {
            'email': 'test@example.com',
            'password': 'TestPass123!',
        }

    def test_register_user_success(self):
        """Test successful user registration."""
        user = AuthService.register_user(**self.user_data)

        self.assertEqual(user.email, 'test@example.com')
        self.assertTrue(user.check_password('TestPass123!'))
        self.assertFalse(user.is_email_verified)

    def test_register_user_duplicate_email(self):
        """Test registration with duplicate email."""
        User.objects.create_user(**self.user_data)

        with self.assertRaises(ValidationError):
            AuthService.register_user(**self.user_data)

    def test_register_user_with_default_role(self):
        """Test user gets default role on registration."""
        role = Role.objects.create(name='user', is_default=True)
        user = AuthService.register_user(**self.user_data)

        self.assertEqual(user.role, role)

    @override_settings(ACCOUNT_EMAIL_VERIFICATION='none')
    def test_login_user_success(self):
        """Test successful login."""
        user = User.objects.create_user(**self.user_data)
        user.is_email_verified = True
        user.save()

        result = AuthService.login_user(
            email='test@example.com',
            password='TestPass123!'
        )

        self.assertEqual(result['user'], user)
        self.assertIn('access', result)
        self.assertIn('refresh', result)

    def test_login_user_wrong_password(self):
        """Test login with wrong password."""
        User.objects.create_user(**self.user_data)

        with self.assertRaises(InvalidCredentialsError):
            AuthService.login_user(
                email='test@example.com',
                password='WrongPassword!'
            )

    def test_login_user_not_found(self):
        """Test login with non-existent user."""
        with self.assertRaises(InvalidCredentialsError):
            AuthService.login_user(
                email='nonexistent@example.com',
                password='TestPass123!'
            )

    @override_settings(ACCOUNT_EMAIL_VERIFICATION='none')
    def test_login_user_inactive(self):
        """Test login with inactive user."""
        user = User.objects.create_user(**self.user_data)
        user.is_active = False
        user.is_email_verified = True
        user.save()

        with self.assertRaises(AccountDisabledError):
            AuthService.login_user(
                email='test@example.com',
                password='TestPass123!'
            )

    @override_settings(ACCOUNT_EMAIL_VERIFICATION='mandatory')
    def test_login_user_email_not_verified(self):
        """Test login with unverified email when verification is mandatory."""
        User.objects.create_user(**self.user_data)

        with self.assertRaises(EmailNotVerifiedError):
            AuthService.login_user(
                email='test@example.com',
                password='TestPass123!'
            )

    def test_verify_email_with_otp_success(self):
        """Test successful email verification with OTP."""
        user = User.objects.create_user(**self.user_data)
        from users.models import OTP
        otp = OTP.create_for_user(user, purpose='verification')

        verified_user = AuthService.verify_email_with_otp(
            email='test@example.com',
            otp_code=otp.code
        )

        self.assertTrue(verified_user.is_email_verified)
        self.assertTrue(verified_user.is_active)

    def test_verify_email_with_otp_invalid(self):
        """Test email verification with invalid OTP."""
        user = User.objects.create_user(**self.user_data)
        from users.models import OTP
        OTP.create_for_user(user, purpose='verification')

        with self.assertRaises(OTPInvalidError):
            AuthService.verify_email_with_otp(
                email='test@example.com',
                otp_code='000000'
            )

    def test_change_password_success(self):
        """Test successful password change."""
        user = User.objects.create_user(**self.user_data)

        AuthService.change_password(
            user=user,
            current_password='TestPass123!',
            new_password='NewTestPass123!'
        )

        user.refresh_from_db()
        self.assertTrue(user.check_password('NewTestPass123!'))

    def test_change_password_wrong_current(self):
        """Test password change with wrong current password."""
        user = User.objects.create_user(**self.user_data)

        with self.assertRaises(ValidationError):
            AuthService.change_password(
                user=user,
                current_password='WrongPassword!',
                new_password='NewTestPass123!'
            )

    def test_logout_success(self):
        """Test successful logout."""
        user = User.objects.create_user(**self.user_data)
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)

        result = AuthService.logout(str(refresh))

        self.assertTrue(result)

    def test_logout_all_devices(self):
        """Test logout from all devices."""
        user = User.objects.create_user(**self.user_data)
        from rest_framework_simplejwt.tokens import RefreshToken

        # Create multiple tokens
        RefreshToken.for_user(user)
        RefreshToken.for_user(user)
        RefreshToken.for_user(user)

        count = AuthService.logout_all_devices(user)

        self.assertEqual(count, 3)


class EmailServiceTest(TestCase):
    """Tests for EmailService."""

    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='TestPass123!'
        )

    def test_send_verification_email(self):
        """Test sending verification email."""
        result = EmailService.send_verification_email(self.user)

        self.assertTrue(result)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Verify', mail.outbox[0].subject)

    def test_send_otp_email(self):
        """Test sending OTP email."""
        result = EmailService.send_otp_email(
            self.user,
            otp_code='123456',
            purpose='verification'
        )

        self.assertTrue(result)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('verification code', mail.outbox[0].subject)

    def test_send_password_reset_email(self):
        """Test sending password reset email."""
        result = EmailService.send_password_reset_email(self.user)

        self.assertTrue(result)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Reset', mail.outbox[0].subject)

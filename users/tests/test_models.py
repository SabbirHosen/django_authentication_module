"""
Tests for User models.
"""
from django.test import TestCase
from django.utils import timezone
from datetime import timedelta

from users.models import User, Role, OTP


class RoleModelTest(TestCase):
    """Tests for Role model."""

    def test_create_role(self):
        """Test creating a role."""
        role = Role.objects.create(
            name='admin',
            description='Administrator role',
            permissions=['user:read', 'user:write', 'user:delete']
        )

        self.assertEqual(role.name, 'admin')
        self.assertEqual(len(role.permissions), 3)
        self.assertTrue(role.has_permission('user:read'))
        self.assertFalse(role.has_permission('unknown:permission'))

    def test_default_role(self):
        """Test getting default role."""
        Role.objects.create(name='user', is_default=True)
        Role.objects.create(name='admin', is_default=False)

        default_role = Role.get_default_role()
        self.assertEqual(default_role.name, 'user')


class UserModelTest(TestCase):
    """Tests for User model."""

    def setUp(self):
        """Set up test data."""
        self.user_data = {
            'email': 'test@example.com',
            'password': 'testpass123',
            'first_name': 'Test',
            'last_name': 'User',
        }

    def test_create_user(self):
        """Test creating a regular user."""
        user = User.objects.create_user(**self.user_data)

        self.assertEqual(user.email, 'test@example.com')
        self.assertTrue(user.check_password('testpass123'))
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_email_verified)

    def test_create_superuser(self):
        """Test creating a superuser."""
        user = User.objects.create_superuser(
            email='admin@example.com',
            password='adminpass123'
        )

        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_email_verified)

    def test_user_full_name(self):
        """Test user full name property."""
        user = User.objects.create_user(**self.user_data)

        self.assertEqual(user.full_name, 'Test User')

    def test_user_full_name_first_only(self):
        """Test full name with first name only."""
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test'
        )

        self.assertEqual(user.full_name, 'Test')

    def test_user_short_name(self):
        """Test user short name."""
        user = User.objects.create_user(**self.user_data)

        self.assertEqual(user.get_short_name(), 'Test')

    def test_soft_delete(self):
        """Test soft delete functionality."""
        user = User.objects.create_user(**self.user_data)
        user_id = user.id

        # Soft delete
        user.delete()

        # Should not appear in regular queries
        self.assertFalse(User.objects.filter(id=user_id).exists())

        # Should appear in all_objects
        self.assertTrue(User.all_objects.filter(id=user_id).exists())

        # Check flags
        user.refresh_from_db()
        self.assertTrue(user.is_deleted)
        self.assertIsNotNone(user.deleted_at)

    def test_restore_soft_deleted_user(self):
        """Test restoring a soft-deleted user."""
        user = User.objects.create_user(**self.user_data)
        user.delete()
        user.restore()

        self.assertFalse(user.is_deleted)
        self.assertIsNone(user.deleted_at)
        self.assertTrue(User.objects.filter(id=user.id).exists())

    def test_user_with_role(self):
        """Test user with role."""
        role = Role.objects.create(
            name='moderator',
            permissions=['post:read', 'post:moderate']
        )
        user = User.objects.create_user(**self.user_data)
        user.role = role
        user.save()

        self.assertTrue(user.has_role('moderator'))
        self.assertFalse(user.has_role('admin'))
        self.assertTrue(user.has_any_role(['admin', 'moderator']))

    def test_update_last_login(self):
        """Test updating last login."""
        user = User.objects.create_user(**self.user_data)

        user.update_last_login('192.168.1.1')

        self.assertIsNotNone(user.last_login_at)
        self.assertEqual(user.last_login_ip, '192.168.1.1')


class OTPModelTest(TestCase):
    """Tests for OTP model."""

    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )

    def test_create_otp(self):
        """Test creating an OTP."""
        otp = OTP.create_for_user(self.user, purpose='verification')

        self.assertEqual(otp.user, self.user)
        self.assertEqual(len(otp.code), 6)
        self.assertEqual(otp.purpose, 'verification')
        self.assertTrue(otp.is_valid)

    def test_otp_expiration(self):
        """Test OTP expiration."""
        otp = OTP.create_for_user(self.user)

        # Set expiration to past
        otp.expires_at = timezone.now() - timedelta(minutes=1)
        otp.save()

        self.assertTrue(otp.is_expired)
        self.assertFalse(otp.is_valid)

    def test_otp_verification(self):
        """Test OTP verification."""
        otp = OTP.create_for_user(self.user)
        correct_code = otp.code

        # Wrong code should fail
        self.assertFalse(otp.verify('000000'))
        self.assertEqual(otp.attempts, 1)

        # Correct code should succeed
        self.assertTrue(otp.verify(correct_code))

    def test_otp_max_attempts(self):
        """Test OTP max attempts."""
        otp = OTP.create_for_user(self.user)

        # Exceed max attempts
        for _ in range(3):
            otp.verify('000000')

        self.assertFalse(otp.is_valid)

    def test_create_otp_replaces_existing(self):
        """Test that creating new OTP deletes the old one."""
        otp1 = OTP.create_for_user(self.user)
        otp1_id = otp1.id

        otp2 = OTP.create_for_user(self.user)

        self.assertNotEqual(otp1_id, otp2.id)
        self.assertFalse(OTP.objects.filter(id=otp1_id).exists())

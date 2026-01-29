"""
Tests for User API endpoints.
"""
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

from users.models import User, Role, OTP


class BaseAPITestCase(TestCase):
    """Base test case with common setup."""

    def setUp(self):
        """Set up test client and data."""
        self.client = APIClient()
        self.user_data = {
            'email': 'test@example.com',
            'password': 'TestPass123!',
            'password_confirm': 'TestPass123!',
            'first_name': 'Test',
            'last_name': 'User',
        }

    def create_user(self, verified=False, **kwargs):
        """Helper to create a user."""
        data = {
            'email': 'existing@example.com',
            'password': 'TestPass123!',
            **kwargs
        }
        user = User.objects.create_user(**data)
        if verified:
            user.is_email_verified = True
            user.save()
        return user

    def get_tokens(self, user):
        """Helper to get JWT tokens for a user."""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        return {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }

    def authenticate(self, user):
        """Helper to authenticate client."""
        tokens = self.get_tokens(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")


class RegistrationAPITest(BaseAPITestCase):
    """Tests for registration endpoint."""

    def test_register_success(self):
        """Test successful registration."""
        url = reverse('users:register')
        response = self.client.post(url, self.user_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['success'])
        self.assertIn('data', response.data)
        self.assertEqual(response.data['data']['email'], 'test@example.com')

        # User should exist
        self.assertTrue(User.objects.filter(email='test@example.com').exists())

    def test_register_duplicate_email(self):
        """Test registration with duplicate email."""
        self.create_user(email='test@example.com')

        url = reverse('users:register')
        response = self.client.post(url, self.user_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_register_password_mismatch(self):
        """Test registration with mismatched passwords."""
        data = {**self.user_data, 'password_confirm': 'DifferentPass123!'}

        url = reverse('users:register')
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_weak_password(self):
        """Test registration with weak password."""
        data = {**self.user_data, 'password': '123', 'password_confirm': '123'}

        url = reverse('users:register')
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


@override_settings(ACCOUNT_EMAIL_VERIFICATION='none')
class LoginAPITest(BaseAPITestCase):
    """Tests for login endpoint."""

    def test_login_success(self):
        """Test successful login."""
        user = self.create_user(verified=True)

        url = reverse('users:login')
        response = self.client.post(url, {
            'email': user.email,
            'password': 'TestPass123!'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('access', response.data['data'])
        self.assertIn('refresh', response.data['data'])
        self.assertIn('user', response.data['data'])

    def test_login_wrong_password(self):
        """Test login with wrong password."""
        user = self.create_user(verified=True)

        url = reverse('users:login')
        response = self.client.post(url, {
            'email': user.email,
            'password': 'WrongPassword!'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data['success'])

    def test_login_nonexistent_user(self):
        """Test login with non-existent user."""
        url = reverse('users:login')
        response = self.client.post(url, {
            'email': 'nonexistent@example.com',
            'password': 'TestPass123!'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_inactive_user(self):
        """Test login with inactive user."""
        user = self.create_user(verified=True, is_active=False)

        url = reverse('users:login')
        response = self.client.post(url, {
            'email': user.email,
            'password': 'TestPass123!'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class TokenRefreshAPITest(BaseAPITestCase):
    """Tests for token refresh endpoint."""

    def test_refresh_token_success(self):
        """Test successful token refresh."""
        user = self.create_user(verified=True)
        tokens = self.get_tokens(user)

        url = reverse('users:token_refresh')
        response = self.client.post(url, {
            'refresh': tokens['refresh']
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data['data'])

    def test_refresh_token_invalid(self):
        """Test refresh with invalid token."""
        url = reverse('users:token_refresh')
        response = self.client.post(url, {
            'refresh': 'invalid-token'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class LogoutAPITest(BaseAPITestCase):
    """Tests for logout endpoints."""

    def test_logout_success(self):
        """Test successful logout."""
        user = self.create_user(verified=True)
        tokens = self.get_tokens(user)
        self.authenticate(user)

        url = reverse('users:logout')
        response = self.client.post(url, {
            'refresh': tokens['refresh']
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])

    def test_logout_without_auth(self):
        """Test logout without authentication."""
        url = reverse('users:logout')
        response = self.client.post(url, {}, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_all_devices(self):
        """Test logout from all devices."""
        user = self.create_user(verified=True)
        self.authenticate(user)

        url = reverse('users:logout_all')
        response = self.client.post(url, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ProfileAPITest(BaseAPITestCase):
    """Tests for user profile endpoints."""

    def test_get_profile(self):
        """Test getting user profile."""
        user = self.create_user(verified=True)
        self.authenticate(user)

        url = reverse('users:profile')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['email'], user.email)

    def test_update_profile(self):
        """Test updating user profile."""
        user = self.create_user(verified=True)
        self.authenticate(user)

        url = reverse('users:profile')
        response = self.client.patch(url, {
            'first_name': 'Updated',
            'bio': 'My bio'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['first_name'], 'Updated')

        user.refresh_from_db()
        self.assertEqual(user.first_name, 'Updated')
        self.assertEqual(user.bio, 'My bio')

    def test_get_profile_without_auth(self):
        """Test getting profile without authentication."""
        url = reverse('users:profile')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PasswordAPITest(BaseAPITestCase):
    """Tests for password endpoints."""

    def test_change_password_success(self):
        """Test successful password change."""
        user = self.create_user(verified=True)
        self.authenticate(user)

        url = reverse('users:password_change')
        response = self.client.post(url, {
            'current_password': 'TestPass123!',
            'new_password': 'NewTestPass123!',
            'new_password_confirm': 'NewTestPass123!'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify new password works
        user.refresh_from_db()
        self.assertTrue(user.check_password('NewTestPass123!'))

    def test_change_password_wrong_current(self):
        """Test password change with wrong current password."""
        user = self.create_user(verified=True)
        self.authenticate(user)

        url = reverse('users:password_change')
        response = self.client.post(url, {
            'current_password': 'WrongPass123!',
            'new_password': 'NewTestPass123!',
            'new_password_confirm': 'NewTestPass123!'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_reset_request(self):
        """Test password reset request."""
        user = self.create_user(verified=True)

        url = reverse('users:password_reset')
        response = self.client.post(url, {
            'email': user.email
        }, format='json')

        # Should always return success (prevent email enumeration)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_password_reset_nonexistent_email(self):
        """Test password reset with non-existent email."""
        url = reverse('users:password_reset')
        response = self.client.post(url, {
            'email': 'nonexistent@example.com'
        }, format='json')

        # Should still return success (prevent email enumeration)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class OTPAPITest(BaseAPITestCase):
    """Tests for OTP endpoints."""

    def test_request_otp(self):
        """Test requesting OTP."""
        user = self.create_user()

        url = reverse('users:otp_request')
        response = self.client.post(url, {
            'email': user.email
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # OTP should be created
        self.assertTrue(OTP.objects.filter(user=user, purpose='login').exists())

    def test_otp_login_success(self):
        """Test successful OTP login."""
        user = self.create_user()
        otp = OTP.create_for_user(user, purpose='login')

        url = reverse('users:otp_login')
        response = self.client.post(url, {
            'email': user.email,
            'otp': otp.code
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data['data'])
        self.assertIn('refresh', response.data['data'])

    def test_otp_login_invalid_code(self):
        """Test OTP login with invalid code."""
        user = self.create_user()
        OTP.create_for_user(user, purpose='login')

        url = reverse('users:otp_login')
        response = self.client.post(url, {
            'email': user.email,
            'otp': '000000'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class UserListAPITest(BaseAPITestCase):
    """Tests for user list endpoint."""

    def test_list_users(self):
        """Test listing users."""
        user1 = self.create_user(verified=True)
        User.objects.create_user(email='user2@example.com', password='TestPass123!')
        User.objects.create_user(email='user3@example.com', password='TestPass123!')

        self.authenticate(user1)

        url = reverse('users:user_list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('pagination', response.data)

    def test_list_users_search(self):
        """Test searching users."""
        user1 = self.create_user(verified=True, first_name='John')
        User.objects.create_user(email='jane@example.com', password='TestPass123!', first_name='Jane')

        self.authenticate(user1)

        url = reverse('users:user_list') + '?search=jane'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_users_without_auth(self):
        """Test listing users without authentication."""
        url = reverse('users:user_list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ResponseStructureTest(BaseAPITestCase):
    """Tests for consistent API response structure."""

    def test_success_response_structure(self):
        """Test success response has correct structure."""
        user = self.create_user(verified=True)
        self.authenticate(user)

        url = reverse('users:profile')
        response = self.client.get(url)

        self.assertIn('success', response.data)
        self.assertIn('message', response.data)
        self.assertIn('data', response.data)
        self.assertIn('meta', response.data)

        self.assertTrue(response.data['success'])
        self.assertIn('timestamp', response.data['meta'])

    def test_error_response_structure(self):
        """Test error response has correct structure."""
        url = reverse('users:login')
        response = self.client.post(url, {
            'email': 'nonexistent@example.com',
            'password': 'wrong'
        }, format='json')

        self.assertIn('success', response.data)
        self.assertIn('message', response.data)
        self.assertIn('error_code', response.data)
        self.assertIn('meta', response.data)

        self.assertFalse(response.data['success'])
        self.assertIn('status_code', response.data['meta'])

    def test_paginated_response_structure(self):
        """Test paginated response has correct structure."""
        user = self.create_user(verified=True)
        self.authenticate(user)

        url = reverse('users:user_list')
        response = self.client.get(url)

        self.assertIn('success', response.data)
        self.assertIn('data', response.data)
        self.assertIn('pagination', response.data)

        pagination = response.data['pagination']
        self.assertIn('count', pagination)
        self.assertIn('page', pagination)
        self.assertIn('page_size', pagination)
        self.assertIn('total_pages', pagination)

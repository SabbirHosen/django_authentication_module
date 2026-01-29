"""
User API Views

Provides API endpoints for authentication and user management.
"""
from django.db import models
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenRefreshView as BaseTokenRefreshView
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiResponse
from rest_framework import serializers as drf_serializers

from core.responses import APIResponse
from core.mixins.views import APIResponseMixin
from core.throttling import (
    LoginRateThrottle,
    OTPRateThrottle,
    PasswordResetRateThrottle,
    RegisterRateThrottle,
)
from core.permissions import IsEmailVerified
from core.pagination import StandardPagination

from .models import User
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    TokenResponseSerializer,
    RefreshTokenSerializer,
    VerifyEmailSerializer,
    ResendVerificationSerializer,
    OTPRequestSerializer,
    OTPLoginSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
    PasswordChangeSerializer,
    UserSerializer,
    UserListSerializer,
    UserProfileUpdateSerializer,
    LogoutSerializer,
    GoogleAuthSerializer,
    AvatarUploadSerializer,
)
from .services import AuthService, GoogleOAuthService


# ============== Registration ==============

@extend_schema(tags=['Authentication'])
class RegisterView(APIResponseMixin, APIView):
    """
    Register a new user account.

    Sends verification email (link or OTP based on settings).
    """
    permission_classes = [AllowAny]
    throttle_classes = [RegisterRateThrottle]
    serializer_class = RegisterSerializer

    @extend_schema(
        request=RegisterSerializer,
        responses={201: UserSerializer}
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        user = AuthService.register_user(
            email=data['email'],
            password=data['password'],
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            request=request,
        )

        return self.created_response(
            data=UserSerializer(user, context={'request': request}).data,
            message="Registration successful. Please check your email to verify your account."
        )


# ============== Login ==============

@extend_schema(tags=['Authentication'])
class LoginView(APIResponseMixin, APIView):
    """
    Login with email and password.

    Returns JWT access and refresh tokens.
    """
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]
    serializer_class = LoginSerializer

    @extend_schema(
        request=LoginSerializer,
        responses={200: TokenResponseSerializer}
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = AuthService.login_user(
            email=serializer.validated_data['email'],
            password=serializer.validated_data['password'],
            request=request,
        )

        return self.success_response(
            data={
                'access': result['access'],
                'refresh': result['refresh'],
                'user': UserSerializer(result['user'], context={'request': request}).data,
            },
            message="Login successful"
        )


# ============== Token Refresh ==============

@extend_schema(tags=['Authentication'])
class TokenRefreshView(APIResponseMixin, BaseTokenRefreshView):
    """
    Refresh access token using refresh token.
    """

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        if response.status_code == 200:
            return self.success_response(
                data=response.data,
                message="Token refreshed successfully"
            )

        return response


# ============== Email Verification ==============

@extend_schema(tags=['Email Verification'])
class VerifyEmailView(APIResponseMixin, APIView):
    """
    Verify email using OTP code.
    """
    permission_classes = [AllowAny]
    serializer_class = VerifyEmailSerializer

    @extend_schema(
        request=VerifyEmailSerializer,
        responses={200: UserSerializer}
    )
    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = AuthService.verify_email_with_otp(
            email=serializer.validated_data['email'],
            otp_code=serializer.validated_data['otp'],
        )

        return self.success_response(
            data=UserSerializer(user, context={'request': request}).data,
            message="Email verified successfully"
        )


@extend_schema(tags=['Email Verification'])
class VerifyEmailLinkView(APIResponseMixin, APIView):
    """
    Verify email using verification link token.
    """
    permission_classes = [AllowAny]

    # Empty serializer for swagger documentation
    class EmptySerializer(drf_serializers.Serializer):
        pass

    serializer_class = EmptySerializer

    @extend_schema(
        operation_id='auth_verify_email_link',
        parameters=[
            OpenApiParameter(name='uidb64', location='path', description='User ID encoded in base64'),
            OpenApiParameter(name='token', location='path', description='Verification token'),
        ],
        responses={200: UserSerializer}
    )
    def get(self, request, uidb64, token):
        user = AuthService.verify_email_with_token(uidb64, token)

        return self.success_response(
            data=UserSerializer(user, context={'request': request}).data,
            message="Email verified successfully"
        )


@extend_schema(tags=['Email Verification'])
class ResendVerificationView(APIResponseMixin, APIView):
    """
    Resend verification email (link or OTP based on settings).
    """
    permission_classes = [AllowAny]
    throttle_classes = [OTPRateThrottle]
    serializer_class = ResendVerificationSerializer

    @extend_schema(request=ResendVerificationSerializer)
    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        user = User.objects.get(email__iexact=email)

        from django.conf import settings
        verification_method = getattr(settings, 'EMAIL_VERIFICATION_METHOD', 'link')

        if verification_method == 'otp':
            AuthService.send_verification_otp(user, request)
            message = "Verification OTP sent to your email"
        else:
            from .services.email import EmailService
            EmailService.send_verification_email(user, request)
            message = "Verification email sent"

        return self.success_response(message=message)


# ============== OTP Login (Passwordless) ==============

@extend_schema(tags=['OTP Authentication'])
class OTPRequestView(APIResponseMixin, APIView):
    """
    Request OTP for passwordless login.
    """
    permission_classes = [AllowAny]
    throttle_classes = [OTPRateThrottle]
    serializer_class = OTPRequestSerializer

    @extend_schema(request=OTPRequestSerializer)
    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        AuthService.send_login_otp(
            email=serializer.validated_data['email'],
            request=request,
        )

        return self.success_response(
            message="OTP sent to your email"
        )


@extend_schema(tags=['OTP Authentication'])
class OTPLoginView(APIResponseMixin, APIView):
    """
    Login using OTP code (passwordless).
    """
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]
    serializer_class = OTPLoginSerializer

    @extend_schema(
        request=OTPLoginSerializer,
        responses={200: TokenResponseSerializer}
    )
    def post(self, request):
        serializer = OTPLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = AuthService.login_with_otp(
            email=serializer.validated_data['email'],
            otp_code=serializer.validated_data['otp'],
            request=request,
        )

        return self.success_response(
            data={
                'access': result['access'],
                'refresh': result['refresh'],
                'user': UserSerializer(result['user'], context={'request': request}).data,
            },
            message="Login successful"
        )


# ============== Password Reset ==============

@extend_schema(tags=['Password'])
class PasswordResetView(APIResponseMixin, APIView):
    """
    Request password reset email.
    """
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetRateThrottle]
    serializer_class = PasswordResetRequestSerializer

    @extend_schema(
        operation_id='auth_password_reset_request',
        request=PasswordResetRequestSerializer
    )
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        AuthService.request_password_reset(
            email=serializer.validated_data['email'],
            request=request,
        )

        # Always return success to prevent email enumeration
        return self.success_response(
            message="If an account with this email exists, a password reset link has been sent."
        )


@extend_schema(tags=['Password'])
class PasswordResetConfirmView(APIResponseMixin, APIView):
    """
    Reset password using token from email.
    """
    permission_classes = [AllowAny]
    serializer_class = PasswordResetConfirmSerializer

    @extend_schema(
        operation_id='auth_password_reset_confirm',
        request=PasswordResetConfirmSerializer,
        parameters=[
            OpenApiParameter(name='uidb64', location='path', description='User ID encoded in base64'),
            OpenApiParameter(name='token', location='path', description='Password reset token'),
        ]
    )
    def post(self, request, uidb64, token):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = AuthService.reset_password(
            uidb64=uidb64,
            token=token,
            new_password=serializer.validated_data['password'],
        )

        return self.success_response(
            message="Password reset successful. You can now login with your new password."
        )


@extend_schema(tags=['Password'])
class PasswordChangeView(APIResponseMixin, APIView):
    """
    Change password for authenticated user.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = PasswordChangeSerializer

    @extend_schema(request=PasswordChangeSerializer)
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        AuthService.change_password(
            user=request.user,
            current_password=serializer.validated_data['current_password'],
            new_password=serializer.validated_data['new_password'],
        )

        return self.success_response(
            message="Password changed successfully"
        )


# ============== Logout ==============

@extend_schema(tags=['Authentication'])
class LogoutView(APIResponseMixin, APIView):
    """
    Logout by blacklisting the refresh token.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = LogoutSerializer

    @extend_schema(request=LogoutSerializer)
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        refresh_token = serializer.validated_data.get('refresh')
        if refresh_token:
            AuthService.logout(refresh_token)

        return self.success_response(
            message="Logged out successfully",
            status_code=status.HTTP_200_OK
        )


@extend_schema(tags=['Authentication'])
class LogoutAllView(APIResponseMixin, APIView):
    """
    Logout from all devices by blacklisting all tokens.
    """
    permission_classes = [IsAuthenticated]

    # Empty serializer for swagger documentation
    class EmptySerializer(drf_serializers.Serializer):
        pass

    serializer_class = EmptySerializer

    @extend_schema(
        operation_id='auth_logout_all',
        request=None,
        responses={200: OpenApiResponse(description='Successfully logged out from all devices')}
    )
    def post(self, request):
        count = AuthService.logout_all_devices(request.user)

        return self.success_response(
            message=f"Logged out from all devices ({count} sessions)"
        )


# ============== User Profile ==============

@extend_schema(tags=['User Profile'])
class UserProfileView(APIResponseMixin, APIView):
    """
    Get or update the authenticated user's profile.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserSerializer})
    def get(self, request):
        return self.success_response(
            data=UserSerializer(request.user, context={'request': request}).data,
            message="Profile retrieved successfully"
        )

    @extend_schema(
        request=UserProfileUpdateSerializer,
        responses={200: UserSerializer}
    )
    def patch(self, request):
        serializer = UserProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return self.success_response(
            data=UserSerializer(request.user, context={'request': request}).data,
            message="Profile updated successfully"
        )


# ============== Avatar Upload ==============

@extend_schema(tags=['User Profile'])
class AvatarUploadView(APIResponseMixin, APIView):
    """
    Upload or update user avatar.

    Accepts image files (JPG, PNG, GIF, WebP) up to 2MB.
    Automatically deletes old avatar when uploading new one.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = AvatarUploadSerializer

    @extend_schema(
        operation_id='auth_avatar_upload',
        request={'multipart/form-data': AvatarUploadSerializer},
        responses={200: UserSerializer}
    )
    def post(self, request):
        serializer = AvatarUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user

        # Delete old avatar if exists
        if user.avatar:
            user.delete_avatar()

        # Save new avatar
        user.avatar = serializer.validated_data['avatar']
        user.save(update_fields=['avatar', 'updated_at'])

        return self.success_response(
            data=UserSerializer(user, context={'request': request}).data,
            message="Avatar uploaded successfully"
        )

    @extend_schema(
        operation_id='auth_avatar_delete',
        responses={200: UserSerializer}
    )
    def delete(self, request):
        """Delete user avatar."""
        user = request.user

        if not user.avatar:
            return self.error_response(
                message="No avatar to delete",
                error_code="NO_AVATAR"
            )

        user.delete_avatar()

        return self.success_response(
            data=UserSerializer(user, context={'request': request}).data,
            message="Avatar deleted successfully"
        )


# ============== User List (Admin) ==============

@extend_schema(tags=['Users'])
@extend_schema_view(
    get=extend_schema(description="List all users (requires authentication)")
)
class UserListView(APIResponseMixin, generics.ListAPIView):
    """
    List all users.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserListSerializer
    pagination_class = StandardPagination
    queryset = User.objects.filter(is_active=True, is_deleted=False)

    def get_queryset(self):
        queryset = super().get_queryset()

        # Search by email or name
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                models.Q(email__icontains=search) |
                models.Q(first_name__icontains=search) |
                models.Q(last_name__icontains=search)
            )

        return queryset


@extend_schema(tags=['Users'])
class UserDetailView(APIResponseMixin, generics.RetrieveAPIView):
    """
    Get user details by ID.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer
    queryset = User.objects.filter(is_active=True, is_deleted=False)
    lookup_field = 'pk'


# ============== Google OAuth ==============

@extend_schema(tags=['Google OAuth'])
class GoogleAuthView(APIResponseMixin, APIView):
    """
    Authenticate with Google OAuth.

    Send the Google ID token to authenticate or create a new account.
    """
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]
    serializer_class = GoogleAuthSerializer

    @extend_schema(
        request=GoogleAuthSerializer,
        responses={200: TokenResponseSerializer}
    )
    def post(self, request):
        serializer = GoogleAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = GoogleOAuthService.authenticate(
            token=serializer.validated_data['token'],
            request=request,
        )

        message = "Account created successfully" if result['is_new_user'] else "Login successful"

        return self.success_response(
            data={
                'access': result['access'],
                'refresh': result['refresh'],
                'user': UserSerializer(result['user'], context={'request': request}).data,
                'is_new_user': result['is_new_user'],
            },
            message=message
        )

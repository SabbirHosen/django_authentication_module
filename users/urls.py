"""
User URL Configuration

URL patterns for authentication and user management.
"""
from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # Registration
    path('register/', views.RegisterView.as_view(), name='register'),

    # Login / Logout
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('logout/all/', views.LogoutAllView.as_view(), name='logout_all'),

    # Token
    path('token/refresh/', views.TokenRefreshView.as_view(), name='token_refresh'),

    # Email Verification
    path('verify/', views.VerifyEmailView.as_view(), name='verify_email'),
    path('verify/<str:uidb64>/<str:token>/', views.VerifyEmailLinkView.as_view(), name='verify_email_link'),
    path('verify/resend/', views.ResendVerificationView.as_view(), name='resend_verification'),

    # OTP Login (Passwordless)
    path('otp/request/', views.OTPRequestView.as_view(), name='otp_request'),
    path('otp/login/', views.OTPLoginView.as_view(), name='otp_login'),

    # Google OAuth
    path('google/', views.GoogleAuthView.as_view(), name='google_auth'),

    # Password
    path('password/reset/', views.PasswordResetView.as_view(), name='password_reset'),
    path('password/reset/<str:uidb64>/<str:token>/', views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password/change/', views.PasswordChangeView.as_view(), name='password_change'),

    # User Profile
    path('me/', views.UserProfileView.as_view(), name='profile'),
    path('me/avatar/', views.AvatarUploadView.as_view(), name='avatar'),

    # Users
    path('users/', views.UserListView.as_view(), name='user_list'),
    path('users/<uuid:pk>/', views.UserDetailView.as_view(), name='user_detail'),
]

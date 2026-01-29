# Developer Guide

This guide explains how to use the reusable utilities, response structure, and components in this project.

---

## Table of Contents

1. [API Response Structure](#api-response-structure)
2. [Using APIResponse](#using-apiresponse)
3. [Custom Exceptions](#custom-exceptions)
4. [Model Mixins](#model-mixins)
5. [Permissions](#permissions)
6. [Pagination](#pagination)
7. [Rate Limiting](#rate-limiting)
8. [Utility Functions](#utility-functions)
9. [Creating a New App](#creating-a-new-app)

---

## API Response Structure

All API endpoints return consistent response formats.

### Success Response

```json
{
  "success": true,
  "message": "Operation successful",
  "data": {
    "id": "uuid-here",
    "email": "user@example.com"
  },
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "path": "/api/v1/auth/register/",
    "method": "POST"
  }
}
```

### Error Response

```json
{
  "success": false,
  "message": "Validation failed",
  "errors": {
    "email": ["This field is required."],
    "password": ["Password too short."]
  },
  "error_code": "VALIDATION_ERROR",
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "status_code": 400,
    "path": "/api/v1/auth/register/",
    "method": "POST"
  }
}
```

### Paginated Response

```json
{
  "success": true,
  "message": "Data retrieved successfully",
  "data": [...],
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "path": "/api/v1/auth/users/",
    "method": "GET"
  },
  "pagination": {
    "count": 100,
    "page": 1,
    "page_size": 20,
    "total_pages": 5,
    "next": "http://localhost:8000/api/v1/auth/users/?page=2",
    "previous": null
  }
}
```

---

## Using APIResponse

### Option 1: Using APIResponse Directly

```python
from core.responses import APIResponse
from rest_framework.views import APIView

class MyView(APIView):
    def get(self, request):
        data = {"key": "value"}
        return APIResponse.success(
            data=data,
            message="Data retrieved",
            request=request
        )

    def post(self, request):
        return APIResponse.created(
            data={"id": 1},
            message="Created successfully",
            request=request
        )

    def handle_error(self, request):
        return APIResponse.error(
            message="Something went wrong",
            errors={"field": ["Error message"]},
            error_code="CUSTOM_ERROR",
            status_code=400,
            request=request
        )
```

### Option 2: Using APIResponseMixin (Recommended)

```python
from core.mixins.views import APIResponseMixin
from rest_framework.views import APIView

class MyView(APIResponseMixin, APIView):
    def get(self, request):
        return self.success_response(data={...}, message="Success")

    def post(self, request):
        return self.created_response(data={...})

    def handle_error(self, request):
        return self.error_response(message="Error", error_code="ERROR")
        # or
        return self.validation_error_response(errors={...})
        return self.not_found_response()
        return self.unauthorized_response()
        return self.forbidden_response()
```

### Available Response Methods

| Method | Status Code | Use Case |
|--------|-------------|----------|
| `success_response()` | 200 | General success |
| `created_response()` | 201 | Resource created |
| `error_response()` | 400 | General error |
| `validation_error_response()` | 400 | Validation failed |
| `not_found_response()` | 404 | Resource not found |
| `unauthorized_response()` | 401 | Authentication required |
| `forbidden_response()` | 403 | Permission denied |

---

## Custom Exceptions

Use custom exceptions for consistent error handling. All exceptions are automatically caught and formatted.

```python
from core.exceptions import (
    ValidationError,
    AuthenticationError,
    NotFoundError,
    PermissionDeniedError,
    ConflictError,
    RateLimitError,
    OTPExpiredError,
    OTPInvalidError,
)

# In your views or services:
def my_function():
    if not valid:
        raise ValidationError("Invalid input")

    if not found:
        raise NotFoundError("Resource not found")

    if not authorized:
        raise PermissionDeniedError("Access denied")

    if already_exists:
        raise ConflictError("Resource already exists")
```

### Exception to Error Code Mapping

| Exception | Error Code | Status |
|-----------|------------|--------|
| `ValidationError` | VALIDATION_ERROR | 400 |
| `AuthenticationError` | AUTHENTICATION_ERROR | 401 |
| `NotFoundError` | NOT_FOUND | 404 |
| `PermissionDeniedError` | PERMISSION_DENIED | 403 |
| `ConflictError` | CONFLICT | 409 |
| `RateLimitError` | RATE_LIMIT_EXCEEDED | 429 |
| `OTPExpiredError` | OTP_EXPIRED | 400 |
| `OTPInvalidError` | OTP_INVALID | 400 |

---

## Model Mixins

Reusable model mixins for common functionality.

### TimestampMixin

Adds `created_at` and `updated_at` fields.

```python
from django.db import models
from core.mixins.models import TimestampMixin

class Article(TimestampMixin, models.Model):
    title = models.CharField(max_length=200)
    # Adds: created_at, updated_at
```

### SoftDeleteMixin

Adds soft delete functionality.

```python
from core.mixins.models import SoftDeleteMixin, TimestampMixin

class Post(SoftDeleteMixin, TimestampMixin, models.Model):
    title = models.CharField(max_length=200)
    # Adds: is_deleted, deleted_at

# Usage:
post = Post.objects.get(id=1)
post.delete()       # Soft delete (sets is_deleted=True)
post.restore()      # Restore soft-deleted record
post.hard_delete()  # Permanent delete

# Queries:
Post.objects.all()       # Only non-deleted records
Post.all_objects.all()   # All records including deleted
```

### UUIDMixin

Adds UUID primary key.

```python
from core.mixins.models import UUIDMixin, TimestampMixin

class Product(UUIDMixin, TimestampMixin, models.Model):
    name = models.CharField(max_length=200)
    # Adds: id (UUID primary key)
```

### Combined: SoftDeleteUUIDModel

Full-featured base model with UUID + Soft Delete + Timestamps.

```python
from core.mixins.models import SoftDeleteUUIDModel

class Order(SoftDeleteUUIDModel):
    total = models.DecimalField(max_digits=10, decimal_places=2)
    # Adds: id (UUID), created_at, updated_at, is_deleted, deleted_at
```

---

## Permissions

Custom permission classes for access control.

### Available Permissions

```python
from rest_framework.permissions import IsAuthenticated
from core.permissions import (
    IsEmailVerified,
    IsOwner,
    IsOwnerOrReadOnly,
    HasRole,
    IsSuperUser,
    IsStaff,
)
```

### Usage in Views

```python
from rest_framework.views import APIView

class MyView(APIView):
    # Require email verification
    permission_classes = [IsAuthenticated, IsEmailVerified]

class MyModelViewSet(ModelViewSet):
    # Only owners can modify
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]

class AdminView(APIView):
    # Role-based access
    permission_classes = [IsAuthenticated, HasRole]
    required_roles = ['admin', 'moderator']
```

### Using Decorators

```python
from rest_framework.decorators import api_view
from core.permissions import role_required, email_verified_required

@api_view(['GET'])
@role_required(['admin'])
def admin_only_view(request):
    return Response({"admin": True})

@api_view(['GET'])
@email_verified_required
def verified_only_view(request):
    return Response({"verified": True})
```

---

## Pagination

Standard pagination for list endpoints.

```python
from rest_framework.generics import ListAPIView
from core.pagination import StandardPagination, LargeResultsPagination

class MyListView(ListAPIView):
    pagination_class = StandardPagination  # 20 per page
    # or
    pagination_class = LargeResultsPagination  # 50 per page
```

The pagination automatically formats responses with the `pagination` field.

---

## Rate Limiting

Protect endpoints from abuse with throttling.

### Available Throttle Classes

```python
from core.throttling import (
    LoginRateThrottle,           # 5/min per IP or user
    OTPRateThrottle,             # 3/5min per email
    RegisterRateThrottle,        # 5/hour per IP
    PasswordResetRateThrottle,   # 3/hour per email
)
```

### Usage

```python
from rest_framework.views import APIView
from core.throttling import LoginRateThrottle

class MyView(APIView):
    throttle_classes = [LoginRateThrottle]
```

### Rate Limit Identification

| Throttle | Identified By |
|----------|---------------|
| `RegisterRateThrottle` | IP address |
| `LoginRateThrottle` | IP (anonymous) or User ID (authenticated) |
| `OTPRateThrottle` | Email address |
| `PasswordResetRateThrottle` | Email address |

---

## Utility Functions

Common utility functions in `core/utils.py`.

```python
from core.utils import (
    generate_otp,           # Generate numeric OTP
    generate_token,         # Generate secure token
    encode_uid,             # Encode user ID for URLs
    decode_uid,             # Decode user ID from URLs
    send_templated_email,   # Send HTML email
    get_client_ip,          # Get client IP from request
    mask_email,             # Mask email (j***e@example.com)
)

# Generate 6-digit OTP
otp = generate_otp(length=6)  # "482957"

# Generate secure token
token = generate_token(32)  # "a3Fk9xYz..."

# Send email
send_templated_email(
    to_email="user@example.com",
    subject="Welcome",
    template_name="emails/welcome.html",
    context={"user": user}
)

# Get client IP
ip = get_client_ip(request)  # "192.168.1.1"

# Mask email for display
masked = mask_email("john@example.com")  # "j***n@example.com"
```

---

## Creating a New App

Example of creating a new app using the reusable utilities.

### 1. Create the App

```bash
python manage.py startapp products
```

### 2. Define Models

```python
# products/models.py
from django.db import models
from core.mixins.models import SoftDeleteUUIDModel

class Product(SoftDeleteUUIDModel):
    name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'products'
        ordering = ['-created_at']

    def __str__(self):
        return self.name
```

### 3. Create Serializers

```python
# products/serializers.py
from rest_framework import serializers
from .models import Product

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'name', 'price', 'description', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']
```

### 4. Create Views

```python
# products/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from core.mixins.views import APIResponseMixin
from core.permissions import IsEmailVerified
from core.pagination import StandardPagination
from core.exceptions import NotFoundError
from .models import Product
from .serializers import ProductSerializer

class ProductListView(APIResponseMixin, APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def get(self, request):
        products = Product.objects.filter(is_active=True)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(products, request)
        serializer = ProductSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = ProductSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        return self.created_response(
            data=ProductSerializer(product).data,
            message="Product created"
        )

class ProductDetailView(APIResponseMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            raise NotFoundError("Product not found")

        return self.success_response(
            data=ProductSerializer(product).data
        )
```

### 5. Define URLs

```python
# products/urls.py
from django.urls import path
from .views import ProductListView, ProductDetailView

urlpatterns = [
    path('', ProductListView.as_view(), name='product-list'),
    path('<uuid:pk>/', ProductDetailView.as_view(), name='product-detail'),
]
```

### 6. Register in Settings

```python
# config/settings/base.py
INSTALLED_APPS = [
    ...
    'products',
]
```

### 7. Add to Root URLs

```python
# config/urls.py
urlpatterns = [
    ...
    path('api/v1/products/', include('products.urls')),
]
```

### 8. Run Migrations

```bash
python manage.py makemigrations products
python manage.py migrate
```

---

## Authentication Flows

### Flow 1: Email + Password

```
1. POST /api/v1/auth/register/     -> User created, verification email sent
2. POST /api/v1/auth/verify/       -> Verify with OTP (or GET link)
3. POST /api/v1/auth/login/        -> Get access & refresh tokens
4. Use: Authorization: Bearer <access_token>
5. POST /api/v1/auth/token/refresh/ -> Refresh access token
6. POST /api/v1/auth/logout/       -> Blacklist refresh token
```

### Flow 2: OTP Login (Passwordless)

```
1. POST /api/v1/auth/otp/request/  -> OTP sent to email
2. POST /api/v1/auth/otp/login/    -> Verify OTP, get tokens
```

### Flow 3: Google OAuth

```
1. Get Google ID token from frontend
2. POST /api/v1/auth/google/ {"token": "<google_id_token>"} -> Get tokens
```

---

## File Storage

The project includes a flexible file storage system that automatically switches between local storage and S3.

### Configuration

By default, files are stored locally in the `media/` directory. To use S3:

```env
# .env
USE_S3=True
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_STORAGE_BUCKET_NAME=your-bucket-name
AWS_S3_REGION_NAME=us-east-1

# Optional: Custom endpoint for S3-compatible services
# AWS_S3_ENDPOINT_URL=https://your-minio-or-spaces-url.com

# Optional: Custom CDN domain
# AWS_S3_CUSTOM_DOMAIN=cdn.yourdomain.com
```

### Using in Models

```python
from django.db import models
from core.storage import UploadToPath, UploadToUserPath

class Product(models.Model):
    # Files uploaded to: media/products/<uuid>.jpg
    image = models.ImageField(upload_to=UploadToPath('products'))

class UserDocument(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    # Files uploaded to: media/documents/<user_id>/<uuid>.pdf
    file = models.FileField(upload_to=UploadToUserPath('documents'))
```

### Storage Utilities

```python
from core.storage import (
    delete_file,           # Delete a file from storage
    get_file_url,          # Get file URL
    validate_file_extension,  # Validate file type
    get_file_size_mb,      # Get file size in MB
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_DOCUMENT_EXTENSIONS,
)

# Delete old file when uploading new one
if user.avatar:
    delete_file(user.avatar)

# Validate file type
if not validate_file_extension(file.name, ALLOWED_IMAGE_EXTENSIONS):
    raise ValidationError("Invalid file type")

# Check file size
if get_file_size_mb(file) > 2.0:
    raise ValidationError("File too large")
```

### Avatar Upload API

```
POST /api/v1/auth/me/avatar/
Content-Type: multipart/form-data

avatar: <file>
```

Response:
```json
{
  "success": true,
  "message": "Avatar uploaded successfully",
  "data": {
    "id": "...",
    "avatar_url": "http://localhost:8000/media/avatars/abc123.jpg"
  }
}
```

Delete avatar:
```
DELETE /api/v1/auth/me/avatar/
```

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | Required |
| `DEBUG` | Debug mode | `False` |
| `DATABASE_URL` | Database connection | SQLite |
| `AUTH_EMAIL_PASSWORD` | Email/password login | `True` |
| `AUTH_OTP_LOGIN` | OTP passwordless login | `False` |
| `AUTH_GOOGLE_OAUTH` | Google OAuth | `False` |
| `ACCOUNT_EMAIL_VERIFICATION` | `mandatory`, `optional`, `none` | `mandatory` |
| `EMAIL_VERIFICATION_METHOD` | `link` or `otp` | `link` |
| `OTP_LENGTH` | OTP code length | `6` |
| `OTP_EXPIRATION_MINUTES` | OTP validity | `5` |
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | Access token validity | `60` |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | Refresh token validity | `15` |

See `.env.example` for all options.

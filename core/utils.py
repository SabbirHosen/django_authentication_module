"""
Common Utility Functions

Provides helper functions used across the application.
"""
import secrets
import string
import hashlib
import logging
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode

logger = logging.getLogger(__name__)


def generate_otp(length=None):
    """
    Generate a numeric OTP code.

    Args:
        length: OTP length (default from settings or 6)

    Returns:
        String of numeric digits
    """
    if length is None:
        length = getattr(settings, 'OTP_LENGTH', 6)
    return ''.join(secrets.choice(string.digits) for _ in range(length))


def generate_token(length=32):
    """
    Generate a secure random token.

    Args:
        length: Token length in bytes (default: 32)

    Returns:
        URL-safe base64 encoded token string
    """
    return secrets.token_urlsafe(length)


def generate_secret_key(length=50):
    """
    Generate a Django secret key.

    Args:
        length: Key length (default: 50)

    Returns:
        Random string for use as SECRET_KEY
    """
    chars = string.ascii_letters + string.digits + '!@#$%^&*(-_=+)'
    return ''.join(secrets.choice(chars) for _ in range(length))


def hash_string(value, salt=None):
    """
    Create a hash of a string value.

    Args:
        value: String to hash
        salt: Optional salt (default from settings)

    Returns:
        SHA256 hash as hex string
    """
    if salt is None:
        salt = getattr(settings, 'SECRET_KEY', '')

    combined = f"{salt}{value}"
    return hashlib.sha256(combined.encode()).hexdigest()


def encode_uid(pk):
    """
    Encode a primary key for URL-safe usage.

    Args:
        pk: Primary key (can be int, UUID, or string)

    Returns:
        URL-safe base64 encoded string
    """
    return urlsafe_base64_encode(force_bytes(str(pk)))


def decode_uid(uidb64):
    """
    Decode a URL-safe encoded primary key.

    Args:
        uidb64: Base64 encoded UID

    Returns:
        Decoded string, or None if decoding fails
    """
    try:
        return urlsafe_base64_decode(uidb64).decode()
    except (TypeError, ValueError, UnicodeDecodeError):
        return None


def send_templated_email(
    to_email,
    subject,
    template_name,
    context,
    from_email=None,
    fail_silently=False
):
    """
    Send an HTML email using a template.

    Args:
        to_email: Recipient email address (string or list)
        subject: Email subject
        template_name: Path to HTML template
        context: Template context dictionary
        from_email: Sender email (default from settings)
        fail_silently: Whether to suppress exceptions

    Returns:
        Number of emails sent (0 or 1)
    """
    if from_email is None:
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com')

    if isinstance(to_email, str):
        to_email = [to_email]

    try:
        html_message = render_to_string(template_name, context)

        result = send_mail(
            subject=subject,
            message='',  # Plain text fallback (empty)
            from_email=from_email,
            recipient_list=to_email,
            html_message=html_message,
            fail_silently=fail_silently,
        )

        logger.info(f"Email sent to {to_email}: {subject}")
        return result

    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        if not fail_silently:
            raise
        return 0


def get_client_ip(request):
    """
    Extract the client IP address from a request.

    Handles proxy headers (X-Forwarded-For) correctly.

    Args:
        request: Django/DRF request object

    Returns:
        Client IP address string
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        # Take the first IP in the chain
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '0.0.0.0')
    return ip


def get_site_url(request=None, path=''):
    """
    Get the full site URL.

    Args:
        request: Optional request for protocol/domain detection
        path: Optional path to append

    Returns:
        Full URL string
    """
    if request:
        protocol = 'https' if request.is_secure() else 'http'
        domain = request.get_host()
    else:
        protocol = 'https' if getattr(settings, 'USE_HTTPS', False) else 'http'
        domain = getattr(settings, 'SITE_DOMAIN', 'localhost:8000')

    base_url = f"{protocol}://{domain}"

    if path:
        if not path.startswith('/'):
            path = f"/{path}"
        return f"{base_url}{path}"

    return base_url


def mask_email(email):
    """
    Mask an email address for display.

    Example: john.doe@example.com -> j***e@example.com

    Args:
        email: Email address string

    Returns:
        Masked email string
    """
    if not email or '@' not in email:
        return email

    local, domain = email.split('@')
    if len(local) <= 2:
        masked_local = local[0] + '*'
    else:
        masked_local = local[0] + '*' * (len(local) - 2) + local[-1]

    return f"{masked_local}@{domain}"


def truncate_string(value, max_length=100, suffix='...'):
    """
    Truncate a string to a maximum length.

    Args:
        value: String to truncate
        max_length: Maximum length including suffix
        suffix: Suffix to add when truncated

    Returns:
        Truncated string
    """
    if not value or len(value) <= max_length:
        return value

    return value[:max_length - len(suffix)] + suffix

"""
Custom Middleware

Provides request/response processing middleware.
"""
import time
import logging
from django.utils.deprecation import MiddlewareMixin
from .logging import request_logger

logger = logging.getLogger('api')


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Middleware that logs all API requests and responses.

    Logs:
    - Request method, path, user
    - Response status code
    - Request duration

    Add to MIDDLEWARE in settings:
        'core.middleware.RequestLoggingMiddleware',
    """

    def process_request(self, request):
        """Store request start time."""
        request._start_time = time.time()

    def process_response(self, request, response):
        """Log request/response."""
        # Skip static files and health checks
        if self._should_skip(request):
            return response

        duration_ms = None
        if hasattr(request, '_start_time'):
            duration_ms = (time.time() - request._start_time) * 1000

        # Log the request/response
        request_logger.log_response(request, response, duration_ms)

        return response

    def process_exception(self, request, exception):
        """Log exceptions."""
        request_logger.log_error(request, exception)
        return None

    def _should_skip(self, request):
        """Check if this request should be skipped for logging."""
        skip_paths = ['/static/', '/media/', '/health/', '/favicon.ico']
        return any(request.path.startswith(path) for path in skip_paths)


class RequestMetadataMiddleware(MiddlewareMixin):
    """
    Middleware that adds metadata to request for use in responses.

    Adds:
    - request.start_time: Request start timestamp
    - request.client_ip: Client IP address

    Add to MIDDLEWARE in settings:
        'core.middleware.RequestMetadataMiddleware',
    """

    def process_request(self, request):
        """Add metadata to request."""
        request.start_time = time.time()
        request.client_ip = self._get_client_ip(request)

    def _get_client_ip(self, request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '0.0.0.0')


class CORSMiddleware(MiddlewareMixin):
    """
    Simple CORS middleware.

    For production, use django-cors-headers instead.

    Add to MIDDLEWARE in settings (at the top):
        'core.middleware.CORSMiddleware',
    """

    def process_response(self, request, response):
        """Add CORS headers to response."""
        # Allow all origins in development
        # In production, configure specific origins
        response['Access-Control-Allow-Origin'] = '*'
        response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Requested-With'
        response['Access-Control-Max-Age'] = '86400'  # 24 hours

        # Handle preflight requests
        if request.method == 'OPTIONS':
            response.status_code = 200

        return response

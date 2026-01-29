"""
Logging Configuration and Utilities

Provides structured logging for the application.
"""
import logging
import json
import traceback
from datetime import datetime
from django.conf import settings


class JSONFormatter(logging.Formatter):
    """
    JSON formatter for structured logging.

    Output format:
    {
        "timestamp": "2024-01-15T10:30:00.000Z",
        "level": "INFO",
        "logger": "django.request",
        "message": "Request processed",
        "extra": {...}
    }
    """

    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add extra fields if present
        if hasattr(record, 'extra'):
            log_data['extra'] = record.extra

        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": traceback.format_exception(*record.exc_info) if record.exc_info[0] else None
            }

        # Add request info if present
        if hasattr(record, 'request'):
            request = record.request
            log_data['request'] = {
                "method": request.method,
                "path": request.path,
                "user": str(getattr(request, 'user', 'anonymous')),
            }

        return json.dumps(log_data)


class RequestResponseLogger:
    """
    Logger for API request/response logging.

    Usage:
        from core.logging import request_logger

        request_logger.log_request(request)
        request_logger.log_response(request, response, duration_ms)
    """

    def __init__(self, logger_name='api'):
        self.logger = logging.getLogger(logger_name)

    def log_request(self, request, extra=None):
        """Log incoming request."""
        log_data = {
            "type": "request",
            "method": request.method,
            "path": request.path,
            "query_params": dict(request.query_params) if hasattr(request, 'query_params') else {},
            "user_id": str(request.user.id) if request.user.is_authenticated else None,
            "ip": self._get_client_ip(request),
        }

        if extra:
            log_data.update(extra)

        self.logger.info(
            f"Request: {request.method} {request.path}",
            extra={"extra": log_data}
        )

    def log_response(self, request, response, duration_ms=None, extra=None):
        """Log outgoing response."""
        log_data = {
            "type": "response",
            "method": request.method,
            "path": request.path,
            "status_code": response.status_code,
            "user_id": str(request.user.id) if request.user.is_authenticated else None,
        }

        if duration_ms is not None:
            log_data["duration_ms"] = round(duration_ms, 2)

        if extra:
            log_data.update(extra)

        level = logging.INFO if response.status_code < 400 else logging.WARNING
        if response.status_code >= 500:
            level = logging.ERROR

        self.logger.log(
            level,
            f"Response: {request.method} {request.path} - {response.status_code}",
            extra={"extra": log_data}
        )

    def log_error(self, request, error, extra=None):
        """Log an error."""
        log_data = {
            "type": "error",
            "method": request.method,
            "path": request.path,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "user_id": str(request.user.id) if request.user.is_authenticated else None,
        }

        if extra:
            log_data.update(extra)

        self.logger.error(
            f"Error: {type(error).__name__}: {str(error)}",
            extra={"extra": log_data},
            exc_info=True
        )

    def _get_client_ip(self, request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '0.0.0.0')


# Default logger instance
request_logger = RequestResponseLogger()


def get_logging_config(log_level='INFO', json_format=True):
    """
    Get logging configuration dict for Django settings.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        json_format: Use JSON formatter for production

    Returns:
        Dict for Django LOGGING setting
    """
    formatter = 'json' if json_format else 'verbose'

    return {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'verbose': {
                'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
                'style': '{',
            },
            'simple': {
                'format': '{levelname} {message}',
                'style': '{',
            },
            'json': {
                '()': 'core.logging.JSONFormatter',
            },
        },
        'filters': {
            'require_debug_false': {
                '()': 'django.utils.log.RequireDebugFalse',
            },
            'require_debug_true': {
                '()': 'django.utils.log.RequireDebugTrue',
            },
        },
        'handlers': {
            'console': {
                'level': log_level,
                'class': 'logging.StreamHandler',
                'formatter': formatter,
            },
            'file': {
                'level': log_level,
                'class': 'logging.handlers.RotatingFileHandler',
                'filename': 'logs/django.log',
                'maxBytes': 10485760,  # 10MB
                'backupCount': 5,
                'formatter': formatter,
            },
            'mail_admins': {
                'level': 'ERROR',
                'filters': ['require_debug_false'],
                'class': 'django.utils.log.AdminEmailHandler',
            },
        },
        'root': {
            'handlers': ['console'],
            'level': 'WARNING',
        },
        'loggers': {
            'django': {
                'handlers': ['console'],
                'level': log_level,
                'propagate': False,
            },
            'django.request': {
                'handlers': ['console', 'mail_admins'],
                'level': 'ERROR',
                'propagate': False,
            },
            'api': {
                'handlers': ['console'],
                'level': log_level,
                'propagate': False,
            },
            'users': {
                'handlers': ['console'],
                'level': log_level,
                'propagate': False,
            },
        },
    }

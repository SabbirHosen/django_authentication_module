"""
Django Development Settings

Settings for local development.
"""
from .base import *

# ============== Debug Settings ==============

DEBUG = True

ALLOWED_HOSTS = ['*']

# ============== CORS Settings ==============

CORS_ALLOW_ALL_ORIGINS = True

# ============== Email Settings ==============

# Use console backend for development (prints emails to console)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# ============== Logging ==============

LOG_LEVEL = 'DEBUG'

# ============== Debug Toolbar (Optional) ==============

# Uncomment to enable Django Debug Toolbar
# INSTALLED_APPS += ['debug_toolbar']
# MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
# INTERNAL_IPS = ['127.0.0.1']

# ============== Development-specific Settings ==============

# Disable rate limiting in development (optional)
# REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []

# Show request logging
MIDDLEWARE += ['core.middleware.RequestLoggingMiddleware']

# ============== Database ==============

# Use SQLite for development if DATABASE_URL not set
DATABASES = {
    'default': env.db('DATABASE_URL', default='sqlite:///db.sqlite3')
}

# ============== Cache ==============

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
    }
}

# ============== Security (relaxed for development) ==============

CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False

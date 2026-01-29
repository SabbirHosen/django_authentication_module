"""
Django Production Settings

Settings for production deployment.
"""
from .base import *

# ============== Security Settings ==============

DEBUG = False

# HTTPS settings
SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=True)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Cookie security
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True

# Content security
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = 'DENY'

# ============== CORS Settings ==============

CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS', default=[])

# ============== Email Settings ==============

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'

# ============== Logging ==============

LOG_LEVEL = env.str('LOG_LEVEL', default='WARNING')
LOG_FORMAT = 'json'  # Use JSON format for production

# Update logging config for production
LOGGING['formatters']['json'] = {
    '()': 'core.logging.JSONFormatter',
}
LOGGING['handlers']['console']['formatter'] = 'json'
LOGGING['handlers']['file']['formatter'] = 'json'

# ============== Cache ==============

# Redis cache (recommended for production)
if env.str('REDIS_URL', default=''):
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': env.str('REDIS_URL'),
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
            'LOCATION': 'django_cache',
        }
    }

# ============== Static Files ==============

# Whitenoise for static files (if using)
# MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
# STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# ============== Rate Limiting ==============

# Stricter rate limits for production
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'burst': '30/min',
    'sustained': '500/day',
    'anon_burst': '10/min',
    'anon_sustained': '50/day',
    'login': '3/min',
    'otp': '2/5min',
    'password_reset': '2/hour',
    'register': '3/hour',
}

# ============== Admin ==============

# Change admin URL for security
ADMIN_URL = env.str('ADMIN_URL', default='admin/')

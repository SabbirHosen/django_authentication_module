"""
Custom Throttling/Rate Limiting Classes

Provides rate limiting for API endpoints.
"""
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle, SimpleRateThrottle
from django.core.cache import cache


class BurstRateThrottle(UserRateThrottle):
    """
    Rate limit for burst requests (short time window).
    Prevents rapid-fire requests.

    Default: 60 requests per minute
    """
    scope = 'burst'
    rate = '60/min'


class SustainedRateThrottle(UserRateThrottle):
    """
    Rate limit for sustained usage (longer time window).
    Prevents excessive API usage.

    Default: 1000 requests per day
    """
    scope = 'sustained'
    rate = '1000/day'


class AnonBurstRateThrottle(AnonRateThrottle):
    """
    Rate limit for anonymous burst requests.

    Default: 20 requests per minute
    """
    scope = 'anon_burst'
    rate = '20/min'


class AnonSustainedRateThrottle(AnonRateThrottle):
    """
    Rate limit for anonymous sustained usage.

    Default: 100 requests per day
    """
    scope = 'anon_sustained'
    rate = '100/day'


class LoginRateThrottle(SimpleRateThrottle):
    """
    Rate limit specifically for login attempts.
    Prevents brute force attacks.

    Default: 5 attempts per minute
    """
    scope = 'login'
    rate = '5/min'

    def get_cache_key(self, request, view):
        # Use IP address for anonymous users
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)

        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }


class OTPRateThrottle(SimpleRateThrottle):
    """
    Rate limit for OTP requests.
    Prevents OTP spam.

    Default: 3 OTP requests per 5 minutes
    """
    scope = 'otp'
    rate = '3/5min'

    def get_cache_key(self, request, view):
        # Rate limit by email from request body
        email = request.data.get('email', '')
        if not email:
            # Fallback to IP
            return self.cache_format % {
                'scope': self.scope,
                'ident': self.get_ident(request)
            }

        return self.cache_format % {
            'scope': self.scope,
            'ident': email
        }

    def parse_rate(self, rate):
        """Parse rate string like '3/5min'."""
        if rate is None:
            return (None, None)

        num, period = rate.split('/')

        # Handle custom periods like '5min'
        if period.endswith('min'):
            num_minutes = int(period[:-3]) if period[:-3] else 1
            duration = 60 * num_minutes
        elif period.endswith('hour'):
            num_hours = int(period[:-4]) if period[:-4] else 1
            duration = 3600 * num_hours
        else:
            # Standard periods
            duration = {'s': 1, 'sec': 1, 'm': 60, 'min': 60, 'h': 3600, 'hour': 3600, 'd': 86400, 'day': 86400}.get(period)

        return (int(num), duration)


class PasswordResetRateThrottle(SimpleRateThrottle):
    """
    Rate limit for password reset requests.
    Prevents abuse.

    Default: 3 requests per hour
    """
    scope = 'password_reset'
    rate = '3/hour'

    def get_cache_key(self, request, view):
        # Rate limit by email from request body
        email = request.data.get('email', '')
        if not email:
            return self.cache_format % {
                'scope': self.scope,
                'ident': self.get_ident(request)
            }

        return self.cache_format % {
            'scope': self.scope,
            'ident': email
        }


class RegisterRateThrottle(AnonRateThrottle):
    """
    Rate limit for registration.
    Prevents mass account creation.

    Default: 5 registrations per hour per IP
    """
    scope = 'register'
    rate = '5/hour'

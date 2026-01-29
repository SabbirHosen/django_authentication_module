"""
Django Settings Package

Imports settings based on DJANGO_ENV environment variable.
Default: development
"""
import os

env = os.environ.get('DJANGO_ENV', 'development')

if env == 'production':
    from .production import *
else:
    from .development import *

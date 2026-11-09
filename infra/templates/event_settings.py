import os
from ctf_gameserver.web.base_settings import *

DEBUG = False
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
ALLOWED_HOSTS = ['localhost', '127.0.0.1']
TIME_ZONE = 'Asia/Kolkata'
DATABASES = {'default': {'ENGINE': 'django.db.backends.postgresql', 'HOST': 'db',
    'PORT': '5432', 'NAME': 'faustdemo', 'USER': 'faustdemo',
    'PASSWORD': os.environ['POSTGRES_PASSWORD'], 'CONN_MAX_AGE': 60}}
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.dummy.DummyCache'}}
STATIC_ROOT = '/srv/static'
MEDIA_ROOT = '/srv/uploads'
TEAM_DOWNLOADS_ROOT = '/srv/team-downloads'
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = 'rehearsal@example.invalid'
CSP_POLICIES = {'base-uri': ["'self'"], 'object-src': ["'none'"],
    'script-src': ["'self'"], 'style-src': ["'self'", "'unsafe-inline'"], 'connect-src': ["'self'"]}

# Preserve HTTP failure tracebacks in bounded container logs with DEBUG off.
LOGGING = {'version': 1, 'disable_existing_loggers': False,
    'handlers': {'request_errors': {'class': 'logging.StreamHandler'}},
    'loggers': {'django.request': {'handlers': ['request_errors'], 'level': 'ERROR', 'propagate': False}}}

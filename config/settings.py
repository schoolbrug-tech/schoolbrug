"""Django settings voor SchoolBrug.

Omgevingsvariabelen:
  DB_ENGINE sqlite|postgres (default sqlite), DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT
  DJANGO_SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS
  DJANGO_CSRF_TRUSTED_ORIGINS ( tot slot bij HTTPS in productie )
"""
from pathlib import Path
import os
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get('DJANGO_DEBUG', '0') == '1'
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'dev-only-insecure-key-change-me'
    else:
        raise ImproperlyConfigured('Stel DJANGO_SECRET_KEY in; gebruik DJANGO_DEBUG=1 alleen lokaal.')
if not DEBUG and (len(SECRET_KEY) < 50 or SECRET_KEY == 'dev-only-insecure-key-change-me'):
    raise ImproperlyConfigured('DJANGO_SECRET_KEY moet minimaal 50 tekens bevatten.')
ALLOWED_HOSTS = [h.strip() for h in os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',') if h.strip()]
if not DEBUG and '*' in ALLOWED_HOSTS:
    raise ImproperlyConfigured('Gebruik expliciete DJANGO_ALLOWED_HOSTS in productie.')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'accounts',
    'students',
    'absences',
    'communication',
    'activities',
    'conversations',
    'agenda',
    'portal',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'accounts.middleware.AuthenticationRateLimitMiddleware',
    'accounts.middleware.AuditAndPolicyMiddleware',
    'accounts.selfservice.AppLockMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'accounts.context_processors.navigation',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

if os.environ.get('DB_ENGINE', 'sqlite') == 'postgres':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('DB_NAME', 'schoolbrug'),
            'USER': os.environ.get('DB_USER', 'schoolbrug'),
            'PASSWORD': os.environ.get('DB_PASSWORD', 'schoolbrug'),
            'HOST': os.environ.get('DB_HOST', 'db'),
            'PORT': os.environ.get('DB_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_USER_MODEL = 'accounts.AppUser'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'nl'
TIME_ZONE = 'Europe/Amsterdam'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
}

CORS_ALLOW_ALL_ORIGINS = DEBUG

# --- Productie-hardening (actief zodra DJANGO_DEBUG=0) ---
if not DEBUG:
    SECURE_SSL_REDIRECT = os.environ.get('DJANGO_SECURE_SSL_REDIRECT', '1') == '1'
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600
    SECURE_CONTENT_TYPE_NOSNIFF = True
    _origins = os.environ.get('DJANGO_CSRF_TRUSTED_ORIGINS', '')
    CSRF_TRUSTED_ORIGINS = [o for o in _origins.split(',') if o]

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'login'
AUTHENTICATION_BACKENDS = ['accounts.backends.SchoolBackend']

MEDIA_ROOT = BASE_DIR / 'media'
# Private files are served exclusively through authorized download views.
DATA_UPLOAD_MAX_MEMORY_SIZE = 55 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

# Caddy is the only published entry point in the production Compose configuration.
if os.environ.get('DJANGO_TRUST_PROXY', '0') == '1':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_HTTPONLY = True
SECURE_REFERRER_POLICY = 'same-origin'
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', '1') == '1'
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'schoolbrug@localhost')

WEBPUSH_PRIVATE_KEY = os.environ.get('WEBPUSH_PRIVATE_KEY', '')
WEBPUSH_PUBLIC_KEY = os.environ.get('WEBPUSH_PUBLIC_KEY', '')
WEBPUSH_SUBJECT = os.environ.get('WEBPUSH_SUBJECT', '')
WEBPUSH_ALLOWED_HOSTS = ('fcm.googleapis.com', 'updates.push.services.mozilla.com', 'push.services.mozilla.com', 'web.push.apple.com', 'notify.windows.com')

STATICFILES_DIRS = [BASE_DIR / 'static']

SECURE_REDIRECT_EXEMPT = [r'^healthz/$']

# Vertalen is uitgesteld totdat de basisfunctionaliteit is afgerond.
TRANSLATION_ENABLED = False

# Optional OIDC. Empty credentials keep all external sign-in routes disabled.
OIDC_PUBLIC_ORIGIN=os.environ.get('OIDC_PUBLIC_ORIGIN','')
OIDC_PROVIDERS={
    'google':{'client_id':os.environ.get('OIDC_GOOGLE_CLIENT_ID',''),'client_secret':os.environ.get('OIDC_GOOGLE_CLIENT_SECRET','')},
    'microsoft':{'client_id':os.environ.get('OIDC_MICROSOFT_CLIENT_ID',''),'client_secret':os.environ.get('OIDC_MICROSOFT_CLIENT_SECRET',''),'tenant':os.environ.get('OIDC_MICROSOFT_TENANT','')},
}

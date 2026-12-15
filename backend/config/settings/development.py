"""
Settings de développement local.
Utilisé quand DJANGO_SETTINGS_MODULE=config.settings.development
"""
from .base import *  # noqa: F401, F403

# ── SÉCURITÉ ─────────────────────────────────────────
DEBUG = True
SECRET_KEY = os.getenv(
    'SECRET_KEY',
    'django-insecure-dev-key-change-in-production-000000000'
)
ALLOWED_HOSTS = [
    origin.strip()
    for origin in os.getenv('ALLOWED_HOSTS', '').split(',')
    if origin.strip()
]

# ── BASE DE DONNÉES ───────────────────────────────────
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME':     os.getenv('DATABASE_NAME'),
        'USER':     os.getenv('DATABASE_USER'),
        'PASSWORD': os.getenv('DATABASE_PASSWORD'),
        'HOST':     os.getenv('DATABASE_HOST'),
        'PORT':     os.getenv('DATABASE_PORT'),
    }
}

# ── CACHE (En local : DatabaseCache pour partage entre processus runserver/pytest) ──
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'smartsaha_cache_table',
    }
}
SESSION_ENGINE     = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'

# ── CORS ─────────────────────────────────────────────
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CORS_ALLOWED_ORIGINS', '').split(',')
    if origin.strip()
]

# ── EMAIL (Utilisation de Resend pour le test local) ──
#EMAIL_BACKEND = 'apps.core.email_backends.ResendEmailBackend'

# ── EMAIL (dev: print emails in the terminal) ──
#EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
#DEFAULT_FROM_EMAIL = 'SmartSaha <noreply@smartsaha.local>'

# ── EMAIL (SMTP Gmail) ──
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com').strip()
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = True
EMAIL_USE_SSL = False
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '').strip()
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '').replace(' ', '')
DEFAULT_FROM_EMAIL = f'SmartSaha <{EMAIL_HOST_USER}>'


# ── CELERY ───────────────────────────────────────────
try:
    from celery.schedules import crontab
    CELERY_BEAT_SCHEDULE = {
        'collect-weather-data-daily': {
            'task': 'apps.weather.tasks.collect_weather_data',
            'schedule': crontab(hour=6, minute=0),
        },
        'refresh-fire-alerts-daily': {
            'task': 'apps.fire.tasks.refresh_fire_alerts',
            'schedule': crontab(hour=7, minute=0),
        },
        'downgrade-expired-subscriptions-daily': {
            'task': 'apps.payments.tasks.downgrade_expired_subscriptions',
            'schedule': crontab(hour=0, minute=5),
        },
        'sesily-proactive-alerts-daily': {
            'task': 'apps.chatbot.tasks.send_proactive_agro_alerts',
            'schedule': crontab(hour=6, minute=30),
        },
        'sesily-refresh-profiles-weekly': {
            'task': 'apps.chatbot.tasks.refresh_all_agronomic_profiles',
            'schedule': crontab(hour=2, minute=0, day_of_week='sunday'),
        },
    }
except ImportError:
    pass  # Celery non installé en local — CELERY_BEAT_SCHEDULE ignoré
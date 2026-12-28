"""Render-only DS201 staging configuration; deliberately unusable on production."""
import os
import re
from django.core.exceptions import ImproperlyConfigured
from .database_config import postgres_url_config

STAGING_DB_HOST = "ep-curly-shadow-blno4xg5.c-17.us-east-1.aws.neon.tech"
STAGING_DB_NAME = "bih_ds201_staging"
STAGING_DB_ROLE = "bih_ds201_staging_owner"
host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
if (os.environ.get("BIH_STAGING_ONLY") != "1" or os.environ.get("RENDER") != "true"
        or os.environ.get("VERCEL") or not re.fullmatch(r"bih-ds201-module00-staging(?:-[a-z0-9]+)?\.onrender\.com", host)):
    raise ImproperlyConfigured("Staging adapter requires the isolated Render service")
db = postgres_url_config(os.environ.get("DATABASE_URL", ""), production=True)
if (db["HOST"], db["NAME"], db["USER"], db["PORT"]) != (
        STAGING_DB_HOST, STAGING_DB_NAME, STAGING_DB_ROLE, "5432"):
    raise ImproperlyConfigured("Refusing a non-staging database")
if db["OPTIONS"].get("sslmode") not in {"verify-full", "verify-ca", "require"}:
    raise ImproperlyConfigured("TLS is mandatory")
if len(os.environ.get("BIH_STAGING_GATE_SECRET", "")) < 40 or len(os.environ.get("BIH_STAGING_QA_SECRET", "")) < 40:
    raise ImproperlyConfigured("Missing staging-only credentials")
os.environ.update(BIH_ENV="production", BIH_DEBUG="false", BIH_ALLOWED_HOSTS=host,
                  BIH_CSRF_TRUSTED_ORIGINS="https://" + host,
                  BIH_DB_ENGINE="postgresql", BIH_DB_USE_DIRECT="false",
                  BIH_RESET_EMAIL_ENABLED="false")
from .settings import *  # noqa: E402,F403
DATABASES["default"]["OPTIONS"]["sslmode"] = "verify-full"
DATABASES["default"]["CONN_MAX_AGE"] = 0
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
BIH_PUBLIC_LEARNING_ENABLED = True
SESSION_COOKIE_NAME = "ds201_staging_session"
CSRF_COOKIE_NAME = "ds201_staging_csrf"
WSGI_APPLICATION = "project.staging_wsgi.application"

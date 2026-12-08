"""Isolated read-only inspection. Not an authentication or production environment."""
from .settings import *

DEBUG = False
ALLOWED_HOSTS = [".vercel.app", "localhost", "127.0.0.1", "testserver"]
ROOT_URLCONF = "project.preview_urls"
DATABASES = {"default": {"ENGINE": "django.db.backends.dummy"}}
SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "project.preview_views.ReadOnlyPreviewMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
BIH_RESET_EMAIL_ENABLED = False

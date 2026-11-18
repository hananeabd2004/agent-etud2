
"""
Django settings for StudyMate project.
"""

import os
from pathlib import Path

from dotenv import load_dotenv


# ==========================================
# 1. CONFIGURATION GENERALE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

# Charger le fichier .env situé à la racine du projet
load_dotenv(BASE_DIR.parent / ".env")

SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "django-insecure-studymate-local-development-key"
)

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]


# ==========================================
# 2. APPLICATIONS
# ==========================================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Applications du projet
    "rest_framework",
    "tasks",
]


# ==========================================
# 3. MIDDLEWARE
# ==========================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# ==========================================
# 4. CONFIGURATION URL ET TEMPLATES
# ==========================================

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# ==========================================
# 5. BASE DE DONNEES POSTGRESQL
# ==========================================

POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")

if not POSTGRES_PASSWORD:
    raise ValueError(
        "POSTGRES_PASSWORD est absent du fichier .env"
    )

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "studymate_db",
        "USER": "postgres",
        "PASSWORD": POSTGRES_PASSWORD,
        "HOST": "127.0.0.1",
        "PORT": "5432",
    }
}


# ==========================================
# 6. VALIDATION DES MOTS DE PASSE
# ==========================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# ==========================================
# 7. INTERNATIONALISATION
# ==========================================

LANGUAGE_CODE = "fr-fr"

TIME_ZONE = "Africa/Algiers"

USE_I18N = True

USE_TZ = True


# ==========================================
# 8. FICHIERS STATIQUES
# ==========================================

STATIC_URL = "static/"


# ==========================================
# 9. STOCKAGE DES FICHIERS
# ==========================================

MEDIA_URL = "/media/"

MEDIA_ROOT = BASE_DIR / "media"


# ==========================================
# 10. EMAIL
# ==========================================

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}


# ==========================================
# 11. CONFIGURATION DES CLES PRIMAIRES
# ==========================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ==========================================
# 12. AUTHENTIFICATION JWT
# ==========================================

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

from datetime import timedelta

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "AUTH_HEADER_TYPES": ("Bearer",),
}


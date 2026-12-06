"""Configuração do CondoHub.

Itens marcados com [CONTRATO] só mudam com acordo da dupla.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(nome: str, padrao: bool) -> bool:
    valor = os.getenv(nome)
    if valor is None:
        return padrao
    valor = valor.strip().lower()
    if valor in {"1", "true", "yes", "on"}:
        return True
    if valor in {"0", "false", "no", "off"}:
        return False
    raise ImproperlyConfigured(f"{nome} deve ser um booleano.")


def _env_list(nome: str, padrao: list[str]) -> list[str]:
    valor = os.getenv(nome)
    if valor is None:
        return padrao
    return [item.strip() for item in valor.split(",") if item.strip()]


def _secret_key(debug: bool) -> str:
    valor = os.getenv("DJANGO_SECRET_KEY")
    if valor:
        return valor
    if not debug:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY é obrigatória quando DEBUG=0.")
    return "dev-only-insecure-secret-key"


DEBUG = _env_bool("DJANGO_DEBUG", True)
SECRET_KEY = _secret_key(DEBUG)
ALLOWED_HOSTS = _env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])

_db_path = Path(os.getenv("DJANGO_DB_PATH", str(BASE_DIR / "db.sqlite3")))

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Apps do CondoHub
    "core",
    "contas",
    "dashboard",
    "condominio",
    "comunicados",
    "ocorrencias",
    "manutencao",
    "reservas",
    "visitantes",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "condohub.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "dashboard.context_processors.menu",
            ],
        },
    },
]

WSGI_APPLICATION = "condohub.wsgi.application"

# [CONTRATO] SQLite em modo IMMEDIATE: o lock de escrita é pego no início da
# transaction.atomic(), então "verifica e insere" (reservas, visitantes) não sofre corrida.
# TEST.NAME em arquivo: necessário para os testes de concorrência com threads.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": _db_path,
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 5},
        "TEST": {"NAME": _db_path.with_name("test_db.sqlite3")},
    }
}

AUTH_USER_MODEL = "contas.Usuario"  # [CONTRATO]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "contas:login"  # [CONTRATO]
LOGIN_REDIRECT_URL = "dashboard:inicio"  # [CONTRATO]
LOGOUT_REDIRECT_URL = "contas:login"  # [CONTRATO]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Recife"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

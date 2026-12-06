"""Settings do CondoHub — Rodada 0.

Dono após a Rodada 0: Felipe (parte 1F adiciona variáveis de ambiente).
Itens marcados com [CONTRATO] só mudam com acordo da dupla.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# 1F troca por variável de ambiente (DJANGO_SECRET_KEY).
SECRET_KEY = "dev-inseguro-trocar-na-parte-1F"
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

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
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 5},
        "TEST": {"NAME": BASE_DIR / "test_db.sqlite3"},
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

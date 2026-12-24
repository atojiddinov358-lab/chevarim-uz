import os
from pathlib import Path
from urllib.parse import urlparse, unquote

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path):
    """Oddiy .env o'quvchi: hosting panelida o'zgaruvchi kiritish qiyin bo'lsa, .env fayl yetarli.
    Mavjud muhit o'zgaruvchilarini bosib o'tmaydi."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")

# Lokal ishlab chiqishda DJANGO_DEBUG=1 qilib ishlating. Production'da 0 (yoki bo'sh) bo'lishi shart.
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"

# SECRET_KEY: Production'da faqat environment variable orqali beriladi.
# Lokal muhitda (DEBUG=True) .secret_key fayliga yozmasdan, xavfsiz vaqtinchalik kalit ishlatiladi.
_secret = os.environ.get("DJANGO_SECRET_KEY", "").strip()
if not _secret:
    if DEBUG:
        _secret = get_random_secret_key()
    else:
        raise ImproperlyConfigured(
            "Production uchun DJANGO_SECRET_KEY environment variable talab qilinadi."
        )
SECRET_KEY = _secret

DOMAIN = os.environ.get("DOMAIN", "chevarlar.uz").strip().lower()
# Lokal rejimda (DJANGO_DEBUG=1) telefon orqali http://192.168.x.x:8000 bilan kirish uchun
# barcha hostlarga ruxsat beriladi. Production'da faqat o'z domeningiz.
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS",
        "*" if DEBUG else f"{DOMAIN},www.{DOMAIN}",
    ).split(",")
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        f"https://{DOMAIN},https://www.{DOMAIN}",
    ).split(",")
    if origin.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "atelier",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "atelier.cookies.CookieMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "chevarim_uz.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {
        "context_processors": [
            "django.template.context_processors.request",
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
        ]
    },
}]
WSGI_APPLICATION = "chevarim_uz.wsgi.application"

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
if DATABASE_URL.startswith(("postgres://", "postgresql://")):
    parsed = urlparse(DATABASE_URL)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": unquote(parsed.path.lstrip("/")),
            "USER": unquote(parsed.username or ""),
            "PASSWORD": unquote(parsed.password or ""),
            "HOST": parsed.hostname or "",
            "PORT": parsed.port or "",
            "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
            # Bulutli (tashqi) PostgreSQL uchun DB_SSLMODE=require qo'ying; shu serverdagi baza uchun prefer yetarli
            "OPTIONS": {"sslmode": os.environ.get("DB_SSLMODE", "prefer")},
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_URL = "/media/"
# Rasmlar (media) Django orqali beriladi. Serverda nginx /media/ ni o'zi bersa, SERVE_MEDIA=0 qiling.
SERVE_MEDIA = os.environ.get("SERVE_MEDIA", "1") == "1"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT") or str(BASE_DIR / "media")).resolve()

LOGIN_URL = "atelier:chevar_kirish"
LOGIN_REDIRECT_URL = "atelier:chevar_kabinet"
LOGOUT_REDIRECT_URL = "atelier:home"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Sessiya muddati: 30 kun (har so'rovda bazaga yozish o'chirildi - yuklamani kamaytiradi)
SESSION_COOKIE_AGE = 60 * 60 * 24 * 30
SESSION_SAVE_EVERY_REQUEST = False
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# Xavfsizlik sozlamalari
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# HTTPS sozlamalari: Production'da (DEBUG=False) avtomatik yoqiladi,
# agar vaqtincha HTTP'da test qilish kerak bo'lsa DJANGO_HTTPS=0 qilib o'chirish mumkin.
USE_HTTPS = os.environ.get("DJANGO_HTTPS", "0" if DEBUG else "1") == "1"
if USE_HTTPS:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # HSTS: birinchi ulashda qisqa (300 s). HTTPS barqaror ishlagach DJANGO_HSTS_SECONDS ni
    # 31536000 (1 yil) gacha oshiring. Subdomain va preload faqat to'liq ishonch bo'lsa yoqiladi.
    SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "300"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = os.environ.get("DJANGO_HSTS_SUBDOMAINS", "0") == "1"
    SECURE_HSTS_PRELOAD = os.environ.get("DJANGO_HSTS_PRELOAD", "0") == "1"

# Production'da xatolarni konsolga/logga chiqarish
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO" if DEBUG else "WARNING",
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
    },
}

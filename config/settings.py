import os
import secrets
from pathlib import Path  # مسار الملف/المجلد: نستخدمه لتحديد مجلد المشروع (BASE_DIR)

BASE_DIR = Path(__file__).resolve().parent.parent  # مجلد المشروع: هو جذر captain/


def _load_secret_key():
    key = os.environ.get("SECRET_KEY") or os.environ.get("DJANGO_SECRET_KEY")
    if key:
        return key
    key_file = BASE_DIR / ".secret_key"
    try:
        key = key_file.read_text(encoding="utf-8").strip()
        if key:
            return key
    except FileNotFoundError:
        pass
    key = secrets.token_urlsafe(50)
    try:
        key_file.write_text(key, encoding="utf-8")
        key_file.chmod(0o600)
    except OSError:
        pass
    return key


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _env_list(name, default=()):
    value = os.environ.get(name)
    if value is None or not value.strip():
        return list(default)
    return [item.strip() for item in value.split(",") if item.strip()]


SECRET_KEY = _load_secret_key()
DEBUG = _env_bool("DEBUG", False)
ALLOWED_HOSTS = _env_list("ALLOWED_HOSTS", ("127.0.0.1", "localhost", "testserver"))
CSRF_TRUSTED_ORIGINS = _env_list("CSRF_TRUSTED_ORIGINS")
USE_I18N = True
LANGUAGE_CODE = "ar"
LANGUAGES = [("ar", "العربية")]
LOCALE_PATHS = [BASE_DIR / "locale"]
INSTALLED_APPS = ["log"]  # تطبيق log هو التطبيق الرئيسي للنظام
MIDDLEWARE = ["django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware", "django.middleware.locale.LocaleMiddleware"]  # وسطاء Django (CSRF وCommon وLocale)
ROOT_URLCONF = "config.urls"  # ملف توجيه الروابط الرئيسي
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
              "OPTIONS": {"context_processors": []}}]  # محرك القوالب (Templates) مع APP_DIRS لجلب templates من كل تطبيق
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}  # قاعدة البيانات SQLite locale (db.sqlite3)
TIME_ZONE = "Asia/Muscat"  # المنطقة الزمنية (مسقط)
USE_TZ = True  # استخدام التوقيت (timezone-aware)
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"  # نوع الحقل التلقائي للمفاتيح (BigAutoField)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {"format": "{levelname} {asctime} {name} {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "verbose"},
    },
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "log": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}

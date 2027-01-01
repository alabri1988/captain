from pathlib import Path  # مسار الملف/المجلد: نستخدمه لتحديد مجلد المشروع (BASE_DIR)
from django.core.management.utils import get_random_secret_key  # توليد مفتاح سري عشوائي لـ Django
BASE_DIR = Path(__file__).resolve().parent.parent  # مجلد المشروع (أبو config): هو جذر المشروع captain/
SECRET_KEY = get_random_secret_key()  # مفتاح التشفير السري (يُولّد تلقائياً)
DEBUG = True  # وضع التطوير (للتشغيل على جهازك فقط)
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]  # المضيفون المسموحون بالوصول للتطبيق
INSTALLED_APPS = ["log"]  # تطبيق log هو التطبيق الرئيسي للنظام
MIDDLEWARE = ["django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware"]  # وسطاء Django (CSRF وCommon)
ROOT_URLCONF = "config.urls"  # ملف توجيه الروابط الرئيسي
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
              "OPTIONS": {"context_processors": []}}]  # محرك القوالب (Templates) مع APP_DIRS لجلب templates من كل تطبيق
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}  # قاعدة البيانات SQLite locale (db.sqlite3)
TIME_ZONE = "Asia/Muscat"  # المنطقة الزمنية (مسقط)
USE_TZ = True  # استخدام التوقيت (timezone-aware)
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"  # نوع الحقل التلقائي للمفاتيح (BigAutoField)

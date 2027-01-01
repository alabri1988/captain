import os, sys  # os: متغيرات البيئة، sys: معاملات سطر الأوامر
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")  # تعيين إعدادات Django (config.settings) افتراضياً
from django.core.management import execute_from_command_line  # تنفيذ أوامر Django (runserver, migrate, ...)
execute_from_command_line(sys.argv)  # تشغيل الأمر (مثل runserver) بتمرير المعاملات

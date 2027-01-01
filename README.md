# دليل كابتن التوصيل (Django)
```
pip install -r requirements.txt
export SECRET_KEY="ضع-مفتاحك-الثابت-هنا"   # ثبّته في متغير البيئة لتحافظ الجلسات/CSRF
export ALLOWED_HOSTS="example.com,www.example.com"   # عناوين النشر مفصولة بفاصلة
export CSRF_TRUSTED_ORIGINS="https://example.com"    # الأصليات المسموحة لـ CSRF (بـ https://)
# للتطوير المحلي فقط: export DEBUG=True
python manage.py migrate
python manage.py loaddata days      # أيامك السابقة، مرة واحدة فقط
python manage.py runserver
```
افتح http://127.0.0.1:8000

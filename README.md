# دليل كابتن التوصيل (Django)
```
pip install -r requirements.txt
export SECRET_KEY="ضع-مفتاحك-الثابت-هنا"   # ثبّته في متغير البيئة لتحافظ الجلسات/CSRF
python manage.py migrate
python manage.py loaddata days      # أيامك السابقة، مرة واحدة فقط
python manage.py runserver
```
افتح http://127.0.0.1:8000

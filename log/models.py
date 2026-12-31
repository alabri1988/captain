from django.db import models  # استيراد مكتبة نماذج Django: هي اللي بنعرّف بها الجداول والأعمدة في قاعدة البيانات


class Day(models.Model):  # تعريف نموذج Day (جدول اسمه days تقريبًا): كل سجل فيه يمثل يوم شغل واحد للكابتن
    date = models.DateField(primary_key=True)  # تاريخ اليوم: نوعه تاريخ (يوم/شهر/سنة) وهو المفتاح الأساسي، يعني لا يمكن تكرار نفس التاريخ مرتين
    hours = models.FloatField()  # ساعات الشغل في اليوم: رقم عشري (مثل 8.5 ساعة)، بدون قيمة افتراضية فيجب إدخالها دائمًا
    orders = models.PositiveIntegerField()  # عدد الطلبات في اليوم: عدد صحيح موجب فقط (0 أو أكثر)، لا يقبل العشري ولا السالب
    details = models.TextField(blank=True, default="")  # ملاحظات اليوم: تفاصيل اختيارية تُسجل مع اليوم (مثل يوم 5.4 ساعات)


class Setting(models.Model):  # إعدادات التطبيق
    key = models.CharField(max_length=100, unique=True)
    value = models.CharField(max_length=255, blank=True, default="")


class Expense(models.Model):  # مصروف تشغيل (تاريخ، فئة، مبلغ) مثل الصيانة أو التأمين
    date = models.DateField()  # تاريخ المصروف
    category = models.CharField(max_length=100)  # فئة المصروف (مثل الصيانة، التأمين، شحن، غرامة)
    amount = models.FloatField()  # مبلغ المصروف بالريال

    class Meta:
        ordering = ["-date"]

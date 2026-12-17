from django.db import models  # استيراد مكتبة نماذج Django: هي اللي بنعرّف بها الجداول والأعمدة في قاعدة البيانات

RENEWAL_TYPE_INSURANCE = "insurance"  # التأمين على السيارة
RENEWAL_TYPE_POLICE = "police"  # رخصة السير (الشرطة)
RENEWAL_TYPE_OPERATING = "operating"  # بطاقة تشغيل السيارة
RENEWAL_TYPES = [  # خيارات أنواع التجديد المدعومة للدفع اليدوي
    (RENEWAL_TYPE_INSURANCE, "التأمين"),
    (RENEWAL_TYPE_POLICE, "الشرطة"),
    (RENEWAL_TYPE_OPERATING, "بطاقة التشغيل"),
]
RENEWAL_TYPE_LABELS = dict(RENEWAL_TYPES)  # خريطة: كود النوع → الاسم العربي للعرض
RENEWAL_TYPE_AMOUNTS = {  # المبلغ المطلوب لكل نوع من التجديد (ريال)
    RENEWAL_TYPE_INSURANCE: 65,
    RENEWAL_TYPE_POLICE: 40,
    RENEWAL_TYPE_OPERATING: 15,
}

class Day(models.Model):  # تعريف نموذج Day (جدول اسمه days تقريبًا): كل سجل فيه يمثل يوم شغل واحد للكابتن
    date = models.DateField(primary_key=True)  # تاريخ اليوم: نوعه تاريخ (يوم/شهر/سنة) وهو المفتاح الأساسي، يعني لا يمكن تكرار نفس التاريخ مرتين
    hours = models.FloatField()  # ساعات الشغل في اليوم: رقم عشري (مثل 8.5 ساعة)، بدون قيمة افتراضية فيجب إدخالها دائمًا
    orders = models.PositiveIntegerField()  # عدد الطلبات في اليوم: عدد صحيح موجب فقط (0 أو أكثر)، لا يقبل العشري ولا السالب
    bonus = models.FloatField(default=0)  # البونص/الحوافز في اليوم: رقم عشري، قيمته الافتراضية 0 لو لم يُدخل
    extra = models.FloatField(default=0)  # إيراد إضافي خارج الطلبات والبونص في اليوم: رقم عشري، قيمته الافتراضية 0 لو لم يُدخل

class RenewalPayment(models.Model):  # سجل دفعة تجديد يدوية يضيفها الكابتن عند تجديد أي مستند للسيارة
    date = models.DateField()  # تاريخ الدفع
    doc_type = models.CharField(max_length=20, choices=RENEWAL_TYPES)  # نوع المستند المجدَّد: تأمين / شرطة / بطاقة تشغيل
    amount = models.FloatField(default=0)  # المبلغ المدفوع يدوياً (ريال)
    created_at = models.DateTimeField(auto_now_add=True)  # تاريخ إنشاء السجل تلقائياً

    class Meta:
        ordering = ["-date", "-created_at"]  # الأحدث أولاً في العرض

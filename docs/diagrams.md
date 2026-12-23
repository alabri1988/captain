# مخططات المشروع — دليل كابتن التوصيل (Django)

هذا الملف يحتوي على مخططات Mermaid الثلاثة (sequenceDiagram, erDiagram, gantt)
ويُعرض تلقائياً على GitHub داخل ملف Markdown.

## 1) sequenceDiagram — تدفق إدخال يوم شغل وعرض الراتب

```mermaid
sequenceDiagram
    autonumber
    actor U as الكابتن
    participant B as المتصفح
    participant V as Django View (index)
    participant M as قاعدة البيانات (Day)
    participant C as calc (row / payout / total)
    participant R as الصفحة المعروضة (index.html)

    U->>B: إدخال التاريخ والساعات والطلبات
    B->>V: POST /
    V->>V: تحقق DayForm
    alt بيانات صالحة
        V->>M: update_or_create Day
        M-->>V: تم الحفظ
        V-->>B: redirect (/) لتجنب إعادة الإرسال
    else بيانات غير صالحة
        V-->>B: إعادة عرض النموذج مع الأخطاء
    end

    B->>V: GET /
    V->>M: جلب الأيام مرتبة بالتاريخ
    M-->>V: سجلات الأيام
    V->>C: row لكل يوم + payout لكل فترة + total + renewal_goal
    C-->>V: بيانات محسوبة (كم/لترات/دخل/صافي/متبقي/حسابين)
    V-->>R: render index.html بالأشهر والفترات
    R-->>U: عرض الجداول وملخص الشهر
```

## 2) erDiagram — نماذج قاعدة البيانات

```mermaid
erDiagram
    Day {
        date date PK "تاريخ اليوم (المفتاح الأساسي)"
        float hours "ساعات الشغل"
        int orders "عدد الطلبات"
    }
    RenewalPayment {
        int id PK
        date date "تاريخ الدفعة"
        string doc_type "نوع التجديد (تأمين/شرطة/تشغيل)"
        float amount "المبلغ (ريال)"
        datetime created_at "تاريخ الإنشاء"
    }
```

ملاحظات:
- `Day` و `RenewalPayment` مستقلان (لا يوجد علاقة بينهما).
- `Day` يُستخدم في حساب الرواتب والتجديد التلقائي (1.9/يوم).
- `RenewalPayment` تُسجّل دفعات تجديد يدوية (يمكن تعطيل استخدامها).

## 3) gantt — خطة تجديد السيارة وفترات التمويل والتجديد

```mermaid
gantt
    title خطة تجديد السيارة (ديسمبر 2026 – فبراير 2027)
    dateFormat YYYY-MM-DD
    section فترات التمويل والرواتب
    فترة تمويل التأمين (1-10 ديسمبر) :f1, 2026-12-01, 2026-12-10
    راتب التأمين (23/12) :milestone, m1, 2026-12-23, 0d
    فترة تمويل الشرطة (11-20 ديسمبر) :f2, 2026-12-11, 2026-12-20
    راتب الشرطة (03/01) :milestone, m2, 2027-01-03, 0d
    فترة تمويل بطاقة التشغيل (21-31 ديسمبر) :f3, 2026-12-21, 2026-12-31
    راتب بطاقة التشغيل (13/01) :milestone, m3, 2027-01-13, 0d
    section فترات التجديد
    تجديد التأمين (1-10 يناير) :g1, 2027-01-01, 2027-01-10
    تجديد الشرطة (11-20 يناير) :g2, 2027-01-11, 2027-01-20
    تجديد بطاقة التشغيل (1-10 فبراير) :g3, 2027-02-01, 2027-02-10
    section انتهاء المستندات
    انتهاء العربية (31/01) :milestone, x1, 2027-01-31, 0d
    انتهاء بطاقة التشغيل (10/02) :milestone, x2, 2027-02-10, 0d
```

## للرفع إلى GitHub

```bash
git add docs/diagrams.md
git commit -m "Add sequence/ER/gantt diagrams for the captain app"
git push origin main
```
import math  # مكتبة الرياضيات: نستخدمها للتقريب لأعلى/لأسفل مثل ceil و floor
from .models import Day  # استيراد نموذج يوم الشغل من الموديل

from calendar import monthrange  # مكتبة التقويم: تعطينا عدد أيام أي شهر (علشان نعرف الشهر بينتهي يوم كام)
from datetime import date, datetime, timedelta  # date = تاريخ، و timedelta = مدة زمنية (نضيف بها أيام على تاريخ)

DEFAULTS = {"price": 1.3, "kmh": 25, "l100": 8.5, "fuel": 0.229, "monthly_goal": 0.0,
           "new_year": 2027, "new_year_price": 1.1}  # القيم الافتراضية للإعدادات


def get_setting(key):  # قراءة قيمة إعداد من جدول Setting، مع الرجوع للقيمة الافتراضية عند عدم وجوده
    try:
        from .models import Setting
        obj = Setting.objects.filter(key=key).first()
        if obj and obj.value not in ("", None):
            return float(obj.value)
    except Exception:
        pass
    return DEFAULTS[key]


def _raw_setting(key):
    try:
        from .models import Setting
        obj = Setting.objects.filter(key=key).first()
        if obj and obj.value not in ("", None):
            return str(obj.value)
    except Exception:
        pass
    return None


def _parse_new_year(raw):
    raw = str(raw).strip()
    if not raw:
        return None
    try:
        return date(int(float(raw)), 1, 1)
    except ValueError:
        pass
    try:
        return date.fromisoformat(raw)
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _new_year_start():
    for key in ("new_year", "new_year_date", "new_year_start"):
        raw = _raw_setting(key)
        if raw:
            parsed = _parse_new_year(raw)
            if parsed:
                return parsed
    return date(DEFAULTS["new_year"], 1, 1)

SHIP_FROM, SHIP = date(2026, 12, 14), 12  # الشحن/الاشتراك: يبدأ من 14-12-2026 وقيمته 12 (ويتكرر كل 28 يوم)
KEYS = ["hours", "orders", "km", "liters", "fuel", "income", "net"]  # أسماء الأعمدة/الحقول اللي هنجمعها في الإجمالي


def price_for(d):  # تحدد سعر الطلب حسب التاريخ: قبل تاريخ السنة الجديدة الإعداد price، ومنها سعر new_year_price
    return get_setting("new_year_price") if d >= _new_year_start() else get_setting("price")


def hours_text(hours):  # تحول الساعات العشريّة إلى نص "X ساعة تعني X ساعات وY دقائق" للعرض في التفاصيل
    whole = int(math.floor(hours))
    mins = int(round((hours - whole) * 60))
    h_word = "ساعة" if whole == 1 else ("ساعتان" if whole == 2 else f"{whole} ساعات")
    if mins == 0:
        return f"{hours} ساعة تعني {h_word}"
    m_word = "دقيقة" if mins == 1 else ("دقيقتان" if mins == 2 else f"{mins} دقيقة")
    return f"{hours} ساعة تعني {h_word} و{m_word}"


def row(d):  # تعريف دالة row: بتحول بيانات يوم واحد (d) إلى سجل حسابي كامل عن اليوم
    kmh = get_setting("kmh")
    l100 = get_setting("l100")
    fuel_price = get_setting("fuel")
    km = d.hours * kmh  # الكيلومترات اليوم = ساعات الشغل × كم/ساعة
    liters = km * l100 / 100  # اللترات المستهلكة = الكيلومترات × لتر/100كم ÷ 100
    fuel = round(liters * fuel_price, 3)  # تكلفة البنزين = اللترات × سعر اللتر
    income = round(d.orders * price_for(d.date), 3)  # الدخل = عدد الطلبات × سعر الطلب المناسب للتاريخ، مقربًا لـ 3 علامات
    net = round(income - fuel, 3)  # الصافي = الدخل - البنزين
    per_hour = round(net / d.hours, 3) if d.hours else 0  # متوسط الصافي في الساعة
    return dict(date=d.date, hours=d.hours, orders=d.orders, km=km, liters=round(liters, 3),  # نرجع سجل اليوم: التاريخ، الساعات، الطلبات، الكيلومترات، واللترات مقربة
                fuel=fuel, income=income, net=net, per_hour=per_hour,  # تكلفة البنزين، الدخل، والصافي = الدخل - البنزين، ومتوسط الساعة
                details=getattr(d, "details", "") or "",  # ملاحظات اليوم إن وجدت
                details_display=getattr(d, "details", "") or hours_text(d.hours))  # التفاصيل للعرض: المدخل إن وجد، وإلا تفسير تلقائي للساعات


def total(rows):  # تعريف دالة total: تجمع كل السجلات في إجمالي واحد
    return {k: round(sum(r[k] for r in rows), 3) for k in KEYS}  # لكل حقل في KEYS، نجمع قيمته من كل السجلات ونقرّب المجموع لـ 3 علامات عشرية


def next_month(d, day):  # تعريف دالة next_month: تجيب نفس اليوم (day) في الشهر اللي بعده
    return date(d.year + d.month // 12, d.month % 12 + 1, day)  # السنة الجديدة: السنة + (الشهر ÷12)، والشهر الجديد: الشهر %12+1 (علشان ديسمبر يلف لسنة جديدة)


def period(d):  # تعريف دالة period: تحدد فترة الدفع اللي ينتمي لها تاريخ معين
    if d.day <= 10:  # لو اليوم من 1 إلى 10 في الشهر
        return (d.year, d.month, 1)  # الفترة تبدأ من يوم 1 (السنة، الشهر، 1)
    return (d.year, d.month, 11 if d.day <= 20 else 21)  # خلاف كده: لو اليوم 11-20 الفترة تبدأ 11، ولو 21-آخر الشهر الفترة تبدأ 21


def payout(rows, key):  # تعريف دالة payout: تحسب كشف دفع فترة معينة (الوقود بالكارت، الشحن، والمتبقي للتحويل)
    y, m, start = key  # نفك مفتاح الفترة: السنة y، الشهر m، ويوم بداية الفترة start (1 أو 11 أو 21)
    first = date(y, m, 1)  # تاريخ أول يوم في شهر الفترة
    pay = date(y, m, 23) if start == 1 else next_month(first, 3 if start == 11 else 13)  # موعد الدفع: فترة يوم 1 تتدفع 23 نفس الشهر، فترة 11 تتدفع يوم 3 الشهر الجاي، وفترة 21 تتدفع يوم 13 الشهر الجاي
    following = (pay.replace(day=13) if pay.day == 3 else pay.replace(day=23) if pay.day == 13  # موعد الدفع اللي بعده: لو الحالي يوم 3 يبقى اللي بعده 13
                 else next_month(pay, 3))  # ولو الحالي 23 أو غيره يصبح اللي بعده يوم 3 في الشهر الجاي
    ship, c = 0, SHIP_FROM  # نبدأ: إجمالي الشحن = 0، والمؤشر c عند أول تاريخ شحن (14-12-2026)
    while c < following:  # نلف على كل مواعيد الشحن لحد موعد الدفع اللي بعده
        if c >= pay:  # لو موعد الشحن ده داخل فترة الدفع الحالية (أكبر من أو يساوي موعد الدفع)
            ship += SHIP  # نزود 12 على إجمالي الشحن للفترة دي
        c += timedelta(days=28)  # ننقل لموعد الشحن الجاي بعد 28 يوم
    s = total(rows)  # إجمالي كل الحقول للفترة من السجلات الممررة
    card = math.ceil(s["fuel"])  # مبلغ كارت البنزين = إجمالي الوقود مقربًا لأعلى لعدد صحيح (ceil)
    left = s["income"] - card  # المتبقي = الدخل ناقص بطاقة البترول فقط (يُوزع على الحسابين)
    a = math.floor(left * 5 + 0.5) / 10 if left > 0 else 0  # الدفعة الأولى (حوالي نصف المتبقي): نضرب في 5 ونقرّب لأقرب نص (0.5) ثم نقسم على 10 لعرضها برقم عشري واحد، ولو لا يوجد متبقي تبقى 0
    b = round(math.floor(left * 10 + 0.5) / 10 - a, 1) if left > 0 else 0  # الدفعة الثانية: إجمالي المتبقي مقربًا لعلامة عشرية واحدة ناقص الدفعة الأولى، ولو لا يوجد متبقي تبقى 0
    end = {1: 10, 11: 20, 21: monthrange(y, m)[1]}[start]  # آخر يوم في الفترة: فترة 1 نهايتها 10، وفترة 11 نهايتها 20، وفترة 21 نهايتها آخر يوم في الشهر باستخدام monthrange
    return dict(s, label=f"{start}-{end} / {m}-{y}", pay=pay, card=card, ship=ship,  # نرجع كل الإجماليات مع عنوان الفترة وموعد الدفع ومبلغ الكارت والشحن
                first=a, second=b, short=round(max(-left, 0), 3), left=round(max(left, 0), 3))  # الدفعة الأولى والثانية، وقيمة العجز لو المتبقي سالب، والمتبقي بعد خصم بطاقة البترول فقط


def split_accounts(amount):  # تقسيم مبلغ على الحساب الأول والثاني بالتساوي تقريبًا بنفس طريقة تقسيم الحسابين في payout، ويعمل مع المبالغ السالبة أيضًا
    total = math.floor(amount * 10 + 0.5) / 10  # تقريب المبلغ لعلامة عشرية واحدة (0.1 ريال) مثل تقسيم الحسابين الحالي
    first = math.floor(total * 5 + 0.5) / 10  # نصيب الحساب الأول ≈ نصف المبلغ مقربًا لعلامة عشرية واحدة
    second = round(total - first, 1)  # نصيب الحساب الثاني = الباقي بعد نصيب الأول، ومجموع النصيبين يساوي المبلغ المقرب كاملًا
    return first, second  # نرجع: نصيب الحساب الأول، ونصيب الحساب الثاني

import math  # مكتبة الرياضيات: نستخدمها للتقريب لأعلى/لأسفل مثل ceil و floor
from .models import RenewalPayment, RENEWAL_TYPES, RENEWAL_TYPE_LABELS, RENEWAL_TYPE_AMOUNTS  # أنواع ومبالغ التجديد من الموديل لتجنب التكرار

RENEWAL_TYPE_INSURANCE = RENEWAL_TYPES[0][0]  # التأمين
RENEWAL_TYPE_POLICE = RENEWAL_TYPES[1][0]  # الشرطة
RENEWAL_TYPE_OPERATING = RENEWAL_TYPES[2][0]  # بطاقة تشغيل
from calendar import monthrange  # مكتبة التقويم: تعطينا عدد أيام أي شهر (علشان نعرف الشهر بينتهي يوم كام)
from datetime import date, timedelta  # date = تاريخ، و timedelta = مدة زمنية (نضيف بها أيام على تاريخ)

PRICE, KMH, L100, FUEL = 1.3, 25, 8.5, 0.229  # ثوابت الحساب: سعر الطلب=1.3، سرعة الساعة 25 كم، استهلاك العربية 8.5 لتر/100كم، سعر اللتر=0.229
NEW_YEAR, NEW_YEAR_PRICE = date(2027, 1, 1), 1.1  # بداية السنة الجديدة 1-1-2027، وسعر الطلب فيها لشركة سنونو = 1.100 ريال عماني

def price_for(d):  # تعريف دالة price_for: تحدد سعر الطلب حسب التاريخ (من بداية السنة الجديدة يرجع كل طلب 1.1 ريال)
    return NEW_YEAR_PRICE if d >= NEW_YEAR else PRICE  # لو التاريخ في 1-1-2027 أو بعدها يبقى 1.1، وإلا السعر القديم 1.3
CAR_EXPIRY, OPERATING_EXPIRY = date(2027, 1, 31), date(2027, 2, 10)  # تاريخ انتهاء العربية (رخصة السيارة) 31-1-2027، وتاريخ انتهاء بطاقة التشغيل 10-2-2027
REN_FROM, REN_TO, REN = date(2026, 12, 1), OPERATING_EXPIRY, 1.9  # فترة خصم التجديد: تبدأ 1-12-2026 وتنتهي عند انتهاء التشغيل، وقيمة الخصم اليومي للتجديد = 1.9
RENEWAL_STAGES = [  # قائمة مراحل/أقساط التجديد المطلوب تجميعها بالترتيب
    dict(label="التأمين", amount=65, funding=(date(2026, 12, 1), date(2026, 12, 10)), salary=date(2026, 12, 23), window=(date(2027, 1, 1), date(2027, 1, 10)), expires=CAR_EXPIRY),  # المرحلة 1: مبلغها من فترة 1-10 ديسمبر 2026 التي تنزل راتبها 23-12-2026، وتجديده في أول عشرة أيام من يناير قبل انتهاء السيارة 31-1-2027
    dict(label="الشرطة", amount=40, funding=(date(2026, 12, 11), date(2026, 12, 20)), salary=date(2027, 1, 3), window=(date(2027, 1, 11), date(2027, 1, 20)), expires=CAR_EXPIRY),  # المرحلة 2: مبلغها من فترة 11-20 ديسمبر التي تنزل 3-1-2027، وتجديده في العشرة أيام الثانية من يناير قبل 31-1-2027
    dict(label="بطاقة التشغيل", amount=15, funding=(date(2026, 12, 21), date(2026, 12, 31)), salary=date(2027, 1, 13), window=(date(2027, 2, 1), date(2027, 2, 10)), expires=OPERATING_EXPIRY),  # المرحلة 3: مبلغها من فترة 21-31 ديسمبر التي تنزل 13-1-2027، وتجديده من 1 إلى 10 فبراير قبل انتهائه 10-2-2027
]  # نهاية قائمة التجديد
RENEWAL_PARTS = [s["amount"] for s in RENEWAL_STAGES]  # نأخذ مبالغ المراحل فقط: [65, 40, 15]
RENEWAL_GOAL = sum(RENEWAL_PARTS)  # الهدف الكلي للتجديد = مجموع المبالغ = 65+40+15 = 120
SHIP_FROM, SHIP = date(2026, 12, 14), 12  # الشحن/الاشتراك: يبدأ من 14-12-2026 وقيمته 12 (ويتكرر كل 28 يوم)
KEYS = ["hours", "orders", "km", "liters", "fuel", "income", "net", "renewal"]  # أسماء الأعمدة/الحقول اللي هنجمعها في الإجمالي


def hours_text(hours):  # تحول الساعات العشريّة إلى نص "X ساعة تعني X ساعات وY دقائق" للعرض في التفاصيل
    whole = int(math.floor(hours))
    mins = int(round((hours - whole) * 60))
    h_word = "ساعة" if whole == 1 else ("ساعتان" if whole == 2 else f"{whole} ساعات")
    if mins == 0:
        return f"{hours} ساعة تعني {h_word}"
    m_word = "دقيقة" if mins == 1 else ("دقيقتان" if mins == 2 else f"{mins} دقيقة")
    return f"{hours} ساعة تعني {h_word} و{m_word}"

def row(d):  # تعريف دالة row: بتحول بيانات يوم واحد (d) إلى سجل حسابي كامل عن اليوم
    km = d.hours * KMH  # الكيلومترات اليوم = ساعات الشغل × 25 كم/ساعة
    liters = km * L100 / 100  # اللترات المستهلكة = الكيلومترات × 8.5 ÷ 100
    fuel = round(liters * FUEL, 3)  # تكلفة البنزين = اللترات × 0.229، مع التقريب لـ 3 علامات عشرية
    income = round(d.orders * price_for(d.date), 3)  # الدخل = عدد الطلبات × سعر الطلب (1.3 قبل 2027 و1.1 من بداية 2027)، مقربًا لـ 3 علامات
    net = round(income - fuel, 3)  # الصافي = الدخل - البنزين
    per_hour = round(net / d.hours, 3) if d.hours else 0  # متوسط الصافي في الساعة
    return dict(date=d.date, hours=d.hours, orders=d.orders, km=km, liters=round(liters, 3),  # نرجع سجل اليوم: التاريخ، الساعات، الطلبات، الكيلومترات، واللترات مقربة
                fuel=fuel, income=income, net=net, per_hour=per_hour,  # تكلفة البنزين، الدخل، والصافي = الدخل - البنزين، ومتوسط الساعة
                renewal=REN if REN_FROM <= d.date <= REN_TO else 0,  # خصم التجديد 1.9 اليوم لو التاريخ داخل فترة التجديد وإلا 0
                details=getattr(d, "details", "") or "",  # ملاحظات اليوم إن وجدت
                details_display=getattr(d, "details", "") or hours_text(d.hours))  # التفاصيل للعرض: المدخل إن وجد، وإلا تفسير تلقائي للساعات

def total(rows):  # تعريف دالة total: تجمع كل الأdays/السجلات في إجمالي واحد
    return {k: round(sum(r[k] for r in rows), 3) for k in KEYS}  # لكل حقل في KEYS، نجمع قيمته من كل السجلات ونقرّب المجموع لـ 3 علامات عشرية

def next_month(d, day):  # تعريف دالة next_month: تجيب نفس اليوم (day) في الشهر اللي بعده
    return date(d.year + d.month // 12, d.month % 12 + 1, day)  # السنة الجديدة: السنة + (الشهر ÷12)، والشهر الجديد: الشهر %12+1 (علشان ديسمبر يلف لسنة جديدة)

def period(d):  # تعريف دالة period: تحدد فترة الدفع اللي ينتمي لها تاريخ معين
    if d.day <= 10:  # لو اليوم من 1 إلى 10 في الشهر
        return (d.year, d.month, 1)  # الفترة تبدأ من يوم 1 (السنة، الشهر، 1)
    return (d.year, d.month, 11 if d.day <= 20 else 21)  # خلاف كده: لو اليوم 11-20 الفترة تبدأ 11، ولو 21-آخر الشهر الفترة تبدأ 21

def payout(rows, key):  # تعريف دالة payout: تحسب كشف دفع فترة معينة (الوقود بالكارت، الشحن، التجديد، والمتبقي للتحويل)
    y, m, start = key  # نفك مفتاح الفترة: السنة y، الشهر m، ويوم بداية الفترة start (1 أو 11 أو 21)
    first = date(y, m, 1)  # تاريخ أول يوم في شهر الفترة
    pay = date(y, m, 23) if start == 1 else next_month(first, 3 if start == 11 else 13)  # موعد الدفع: فترة يوم 1 تتدفع 23 نفس الشهر، فترة 11 تتدفع يوم 3 الشهر الجاي، وفترة 21 تتدفع يوم 13 الشهر الجاي
    following = (pay.replace(day=13) if pay.day == 3 else pay.replace(day=23) if pay.day == 13  # موعد الدفع اللي بعده: لو الحالي يوم 3 يبقى اللي بعده 13
                 else next_month(pay, 3))  # ولو الحالي 23 أو غيره يبقى اللي بعده يوم 3 في الشهر الجاي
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

def renewal_goal(rows, today=None):  # تعريف دالة renewal_goal: تحسب تقدم تجميع فلوس التجديد بالنسبة للهدف الكلي (120) ونسبة المتبقي والأيام لانتهاء المهلة
    collected = round(sum(r["renewal"] for r in rows), 3)  # اللي اتجمع فعليًا = مجموع خصومات التجديد اليومية من السجلات، مقربًا لـ 3 علامات
    left = round(max(0, RENEWAL_GOAL - collected), 3)  # المتبقي على الهدف = 120 - اللي اتجمع، ولو اتجمع أكثر لا يقل عن 0
    progress = round(min(collected, RENEWAL_GOAL) / RENEWAL_GOAL * 100, 1) if RENEWAL_GOAL else 0  # نسبة الإنجاز % = (المجمّع ÷ الهدف × 100)، بحد أقصى 100%، مقربة لعلامة عشرية واحدة
    remaining_pct = round(left / RENEWAL_GOAL * 100, 1) if RENEWAL_GOAL else 0  # نسبة المتبقي % = (المتبقي ÷ الهدف × 100)، مقربة لعلامة عشرية واحدة
    days_left, deadline_passed = None, False  # الأيام المتبقية لانتهاء مهلة التجميع وحالة انتهائها: تُحسب فقط لو مُرّر تاريخ اليوم
    if today is not None:  # لو عرفنا النهارده نقدر نحسب أيام المهلة المتبقية
        if today > REN_TO:  # النهارده عدّى آخر يوم في مهلة تجميع المبلغ الكامل (10-2-2027)
            days_left, deadline_passed = 0, True  # المهلة انتهت والأيام المتبقية صفر
        else:  # لسه داخل مهلة التجميع
            days_left = (REN_TO - today).days + (0 if any(r["date"] == today for r in rows) else 1)  # أيام متبقية حتى 10-2-2027 شاملة النهارده لو لم يُسجل بعد، وغير شاملة له لو سُجل
    return dict(parts=RENEWAL_PARTS, goal=RENEWAL_GOAL, collected=collected, left=left, progress=progress,  # نرجع: أجزاء التجديد، الهدف، المجمّع، المتبقي، ونسبة الإنجاز
                remaining_pct=remaining_pct, days_left=days_left, deadline=REN_TO, deadline_passed=deadline_passed)  # ونسبة المتبقي، والأيام لانتهاء المهلة وتاريخها وهل فاتت

def split_accounts(amount):  # تقسيم مبلغ على الحساب الأول والثاني بالتساوي تقريبًا بنفس طريقة تقسيم الحسابين في payout، ويعمل مع المبالغ السالبة أيضًا
    total = math.floor(amount * 10 + 0.5) / 10  # تقريب المبلغ لعلامة عشرية واحدة (0.1 ريال) مثل تقسيم الحسابين الحالي
    first = math.floor(total * 5 + 0.5) / 10  # نصيب الحساب الأول ≈ نصف المبلغ مقربًا لعلامة عشرية واحدة
    second = round(total - first, 1)  # نصيب الحساب الثاني = الباقي بعد نصيب الأول، ومجموع النصيبين يساوي المبلغ المقرب كاملًا
    return first, second  # نرجع: نصيب الحساب الأول، ونصيب الحساب الثاني

def renewal_stages(rows, today):  # تعريف دالة renewal_stages: تحسب لكل مرحلة تجديد المتبقي فيها والأيام والساعات/الطلبات المطلوبة يوميًا لإنهائها في موعدها
    collected = renewal_goal(rows)["collected"]  # إجمالي اللي اتجمع للتجديد من الدالة اللي قبلها
    worked = [r for r in rows if r["hours"] > 0]  # أيام اشتغلت فعلًا فقط (ساعات أكبر من 0) علشان نحسب متوسط الأداء عليها
    hours = sum(r["hours"] for r in worked)  # إجمالي ساعات الشغل في الأيام اللي اشتغلت
    orders = sum(r["orders"] for r in worked)  # إجمالي الطلبات في الأيام اللي اشتغلت
    per_hour = sum(r["net"] for r in worked) / hours if hours else 0  # صافي ربح الساعة = مجموع الصافي ÷ إجمالي الساعات، ولو مفيش ساعات يبقى 0
    per_order = sum(r["net"] for r in worked) / orders if orders else 0  # صافي ربح الطلب = مجموع الصافي ÷ إجمالي الطلبات، ولو مفيش طلبات يبقى 0
    has_today = any(r["date"] == today for r in rows)  # هل يوم النهارده (today) موجود أصلًا في السجلات؟ (لو موجود بنحتسبه يوم محسوب)
    cumulative, stages = 0, []  # cumulative = المبلغ التراكمي المطلوب لحد المرحلة الحالية، و stages = قائمة النتائج اللي هنرجعها
    for stage in RENEWAL_STAGES:  # نلف على مراحل التجديد واحدة واحدة بالترتيب: التأمين ثم الشرطة ثم بطاقة التشغيل
        cumulative += stage["amount"]  # نزود المبلغ التراكمي بمبلغ المرحلة دي (65، ثم 105، ثم 120)
        left = round(max(0, cumulative - collected), 3)  # المتبقي للمرحلة دي = المطلوب التراكمي - اللي اتجمع، بحد أدنى 0
        funding_rows = [r for r in rows if stage["funding"][0] <= r["date"] <= stage["funding"][1]]  # أيام فترة تمويل المرحلة نفسها (مثل فترة التأمين من 1 إلى 10 ديسمبر)
        funding_pay = payout(funding_rows, period(stage["funding"][0]))  # كشف راتب فترة التمويل: الدخل وبطاقة البترول والشحن والتجديد والحسابان
        funding_cash = round(funding_pay["income"] - funding_pay["card"] - funding_pay["ship"], 3)  # المتاح نقدًا من راتب فترة التمويل = الدخل - بطاقة البترول - الشحن (ويشمل تجميع التجديد والحسابين)
        funding_left = round(max(0, stage["amount"] - funding_cash), 3)  # الناقص عن مبلغ المرحلة نفسها (غير التراكمي) بعد راتب فترتها، مثل ناقص التأمين عن 65
        funding_surplus = round(max(0, funding_cash - stage["amount"]), 3)  # الفائض عن مبلغ المرحلة لو غطّاه راتب فترتها وزيادة
        remainder_after_stage = round(funding_cash - stage["amount"], 3)  # المتبقي من دخل راتب الفترة بعد البترول والشحن ومبلغ المرحلة: موجب = يظل في الحسابين، وسالب = ناقص عن مبلغ المرحلة
        remainder_first, remainder_second = split_accounts(remainder_after_stage)  # توزيع هذا المتبقي على الحساب الأول والثاني بالتساوي تقريبًا، حتى لو كان سالبًا (مثل متبقي الشرطة)
        deadline = stage["salary"] if today <= stage["salary"] else stage["expires"]  # الموعد الأساسي لتجهيز المبلغ هو تاريخ راتب المرحلة، ولو فات نستخدم تاريخ الانتهاء كآخر مهلة
        days = (deadline - today).days + (0 if has_today else 1)  # عدد الأيام المتبقية لحد الموعد النهائي، ونضيف يوم لو النهارده لم يُسجل بعد
        need_hours = need_orders = None  # في البداية: الساعات والطلبات المطلوبة يوميًا غير محسوبة (None)
        if left == 0:  # لو المرحلة خلصت خلاص (لا يوجد متبقي)
            need_hours = need_orders = 0  # الاحتياج اليومي يبقى 0 ساعات و0 طلبات
        elif days >= 1 and per_hour > 0 and per_order > 0:  # وإلا لو فيه على الأقل يوم متبقي ومتوسط الساعة والطلب موجبين
            daily = left / days + SHIP / 28  # المطلوب كش يوميًا = المتبقي ÷ الأيام المتبقية + حصة الشحن اليومية (12 ÷ 28)
            need_hours = math.ceil(daily / per_hour * 10) / 10  # ساعات الشغل اليومية المطلوبة = المطلوب اليومي ÷ صافي الساعة، مقربة لأعلى لعلامة عشرية واحدة
            need_orders = math.ceil(daily / per_order)  # الطلبات اليومية المطلوبة = المطلوب اليومي ÷ صافي الطلب، مقربة لأعلى لعدد صحيح
        stages.append(dict(stage, cumulative=cumulative, left=left, days=max(days, 0),  # نضيف نتيجة المرحلة: بياناتها الأصلية + التراكمي + المتبقي + أيام متبقية (بحد أدنى 0)
                           progress_pct=round(min(collected, cumulative) / cumulative * 100, 1) if cumulative else 0,  # نسبة منجز المرحلة تراكميًا = المجمّع ÷ المطلوب التراكمي × 100
                           remaining_pct=round(left / cumulative * 100, 1) if cumulative else 0,  # نسبة متبقي المرحلة تراكميًا = متبقي المرحلة ÷ المطلوب التراكمي × 100
                           funding_cash=funding_cash, funding_left=funding_left, funding_surplus=funding_surplus, remainder_after_stage=remainder_after_stage, remainder_first=remainder_first, remainder_second=remainder_second,  # متاح راتب فترة التمويل، وناقص مبلغ المرحلة عنه، وفائضه، والمتبقي من الدخل بعد مبلغ المرحلة (بإشارة) ونصيب كل حساب منه
                           hours=need_hours, orders=need_orders, done=left == 0,  # الساعات والطلبات المطلوبة يوميًا، وهل المرحلة انتهت؟
                           overdue=left > 0 and days < 1))  # وهل تجاوزنا الموعد والمرحلة لسه فيها متبقي؟
    return stages  # نرجع قائمة كل المراحل بنتائجها

def needed_hours(rows, today):  # تعريف دالة needed_hours: حسب آخر متوسط أداء، كام ساعة/طلب كل يوم لازم لتكميل هدف التجديد الكلي (120) قبل انتهاء التشغيل
    worked = [r for r in rows if r["hours"] > 0]  # أيام الشغل الفعلية فقط (ساعات أكبر من 0)
    hours = sum(r["hours"] for r in worked)  # إجمالي ساعات الشغل
    orders = sum(r["orders"] for r in worked)  # إجمالي الطلبات
    per_hour = sum(r["net"] for r in worked) / hours if hours else 0  # متوسط صافي الساعة، أو 0 لو مفيش ساعات
    per_order = sum(r["net"] for r in worked) / orders if orders else 0  # متوسط صافي الطلب، أو 0 لو مفيش طلبات
    left = renewal_goal(rows)["left"]  # المتبقي من هدف التجديد الكلي (120 - اللي اتجمع)
    days = (REN_TO - today).days + (0 if any(r["date"] == today for r in rows) else 1)  # الأيام المتبقية حتى نهاية فترة التجديد (10-2-2027)، مع إضافة يوم لو النهارده غير مسجل
    if per_hour <= 0 or per_order <= 0 or days < 1:  # لو الأداء صفر/سالب أو لا يوجد وقت متبقي
        return None  # لا يمكن الحساب، نرجع None
    daily = left / days + SHIP / 28  # المطلوب كش يوميًا = المتبقي ÷ الأيام + حصة الشحن اليومية (12 ÷ 28)
    hours_exact = daily / per_hour  # الساعات الدقيقة المطلوبة يوميًا = المطلوب اليومي ÷ صافي الساعة
    orders_exact = daily / per_order  # الطلبات الدقيقة المطلوبة يوميًا = المطلوب اليومي ÷ صافي الطلب
    return dict(per_hour=round(per_hour, 3), per_order=round(per_order, 3), left=round(left, 3), days=days,  # نرجع: متوسط الساعة والطلب مقربين، المتبقي مقرب، والأيام المتبقية
                hours=math.ceil(hours_exact * 10) / 10, hours_exact=round(hours_exact, 3),  # الساعات المطلوبة مقربة لأعلى لعلامة عشرية واحدة + القيمة الدقيقة مقربة لـ 3 علامات
                orders=math.ceil(orders_exact), orders_exact=round(orders_exact, 1))  # الطلبات المطلوبة مقربة لأعلى لعدد صحيح + القيمة الدقيقة مقربة لعلامة عشرية واحدة

def manual_collected_by_type(payments):  # المبلغ المسجل يدوياً لكل نوع تجديد (يتغير الدخل عند إضافة دفعة جديدة)
    collected = {t: 0 for t in RENEWAL_TYPE_AMOUNTS}
    for p in payments:  # نلف على كل دفعة يدوية ونضيف قيمتها لنوعها
        collected[p.doc_type] = round(collected.get(p.doc_type, 0) + (p.amount or 0), 3)
    return collected

def renewal_type_summary(payments, today=None):  # تفاصيل المتبقي لكل نوع بنوعه مع المجموع في السطر الأخير
    collected = manual_collected_by_type(payments)  # المجمّع المسجل يدوياً لكل نوع
    rows = []
    total_amount = total_collected = total_remaining = 0
    expiry_by_type = {  # تاريخ انتهاء كل مستند (المدة المتبقية تُحسب منه)
        RENEWAL_TYPE_INSURANCE: CAR_EXPIRY,
        RENEWAL_TYPE_POLICE: CAR_EXPIRY,
        RENEWAL_TYPE_OPERATING: OPERATING_EXPIRY,
    }
    for t in [RENEWAL_TYPE_INSURANCE, RENEWAL_TYPE_POLICE, RENEWAL_TYPE_OPERATING]:  # التأمين، ثم الشرطة، ثم بطاقة التشغيل
        amount = RENEWAL_TYPE_AMOUNTS[t]  # المبلغ المطلوب للنوع
        col = round(collected.get(t, 0), 3)  # اللي اتجمع يدوياً لهذا النوع
        left = round(max(0, amount - col), 3)  # المتبقي للوصول للمبلغ المطلوب
        total_amount += amount
        total_collected += col
        total_remaining += left
        expiry = expiry_by_type[t]  # تاريخ انتهاء المستند
        days = (expiry - today).days if today is not None else None  # المدة المتبقية لانتهاء المستند بالأيام
        rows.append(dict(type=t, label=RENEWAL_TYPE_LABELS[t], amount=amount, collected=col, left=left,  # سطر النوع: الاسم والمبلغ والمجمّع والمتبقي
                         done=left == 0, expiry=expiry, days=days,
                         remaining_pct=round(left / amount * 100, 1) if amount else 0))  # نسبة المتبقي %
    rows.append(dict(type="total", label="المجموع", amount=total_amount, collected=total_collected,  # سطر المجموع: إجماليات كل نوع
                     left=total_remaining, done=total_remaining == 0, expiry=None, days=None,
                     remaining_pct=round(total_remaining / total_amount * 100, 1) if total_amount else 0))
    return rows  # قائمة الأنواع مع سطر المجموع في النهاية

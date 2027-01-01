import math
from datetime import date, datetime, timedelta  # استيراد التاريخ ومدة زمنية
from itertools import groupby  # استيراد groupby: تجمّع السجلات المتجاورة المتشابهة في مجموعات
from django import forms  # استيراد نظام النماذج في Django
from django.http import HttpResponse  # لإرجاع رد HTTP (ملف إكسل)
from django.shortcuts import redirect, render  # تحويل الصفحة أو عرض قالب HTML
from django.utils import timezone  # تاريخ/وقت اليوم الحالي حسب توقيت السيرفر
from django.views.decorators.http import require_POST  # يجبر الدالة على استقبال POST فقط
from openpyxl import Workbook  # لإنشاء ملف Excel من الكود
from . import calc  # ملف calc.py في نفس الباكدج: دوال الحساب
from .models import Day, Setting, Expense  # نماذج قاعدة البيانات

class DayForm(forms.Form):  # تعريف نموذج الإدخال DayForm: يمثل حقول صفحة إدخال/تعديل يوم الشغل (ليس جدول قاعدة بيانات)
    date = forms.DateField(label="التاريخ", widget=forms.DateInput(attrs={"type": "date"}))  # حقل التاريخ: عنوانه "التاريخ"، ويظهر في الصفحة كمنتقي تاريخ HTML5 من نوع date
    hours = forms.FloatField(label="ساعات العمل", min_value=0, max_value=24)  # حقل ساعات العمل: رقم عشري بين 0 و24 ساعة كحد أقصى في اليوم
    orders = forms.IntegerField(label="عدد الطلبات", min_value=0)  # حقل عدد الطلبات: عدد صحيح لا يقل عن 0
    details = forms.CharField(label="التفاصيل", required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def clean_hours(self):
        hours = self.cleaned_data.get("hours")
        if hours is not None:
            if not math.isfinite(hours):
                raise forms.ValidationError("أدخل ساعات عددية صحيحة")
            if hours < 0 or hours > 24:
                raise forms.ValidationError("ساعات العمل يجب أن تكون بين 0 و24")
        return hours

    def clean_orders(self):
        orders = self.cleaned_data.get("orders")
        if orders is not None and orders < 0:
            raise forms.ValidationError("عدد الطلبات لا يمكن أن يكون سالبًا")
        return orders

    def clean(self):
        cleaned = super().clean()
        hours = cleaned.get("hours")
        orders = cleaned.get("orders")
        if hours is not None and (not math.isfinite(hours) or hours < 0 or hours > 24):
            self.add_error("hours", "ساعات العمل يجب أن تكون بين 0 و24")
        if orders is not None and orders < 0:
            self.add_error("orders", "عدد الطلبات لا يمكن أن يكون سالبًا")
        return cleaned


class ExpenseForm(forms.Form):
    date = forms.DateField(label="التاريخ", widget=forms.DateInput(attrs={"type": "date"}))
    category = forms.CharField(label="الفئة", max_length=100)
    amount = forms.FloatField(label="المبلغ", min_value=0)

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")
        if amount is not None:
            if not math.isfinite(amount):
                raise forms.ValidationError("أدخل مبلغًا عدديًا صحيحًا")
            if amount < 0:
                raise forms.ValidationError("المبلغ لا يمكن أن يكون سالبًا")
        return amount

    def clean(self):
        cleaned = super().clean()
        amount = cleaned.get("amount")
        if amount is not None and amount < 0:
            self.add_error("amount", "المبلغ لا يمكن أن يكون سالبًا")
        category = cleaned.get("category")
        if category is not None and not category.strip():
            self.add_error("category", "الفئة مطلوبة")
        return cleaned

def rows():  # تعريف دالة rows: تجهز كل أيام الشغل من قاعدة البيانات محسوبة وجاهزة للعرض أو التصدير
    data = [calc.row(d) for d in Day.objects.order_by("date")]  # نجلب كل سجلات Day مرتبة بالتاريخ تصاعديًا، ونحول كل يوم بسطر calc.row إلى سجل حسابي (كم/لitres/صافي...)
    return data  # نرجع القائمة كلها

def index(request):  # تعريف الصفحة الرئيسية: تستقبل طلب الزائر (request) وتعرض الجدول والنموذج أو تحفظ يومًا / دفعة تجديد
    today = timezone.localdate()  # تاريخ اليوم الحالي (بدون وقت) حسب المنطقة الزمنية للسيرفر
    edit_date = request.GET.get("date")  # تاريخ للتعديل يأتي من التقويم الشهري (اختياري)
    edit_day = request.GET.get("edit")  # تاريخ للتعديل (رابط «تعديل» من الجدول)
    if edit_day:
        edit_date = edit_day
    all_data = rows()  # نجلب كل الأيام المحسوبة من قاعدة البيانات
    edit_record = None
    if edit_date:
        try:
            edit_record = next((r for r in all_data if str(r["date"]) == edit_date), None)
        except Exception:
            pass
    if edit_record:
        initial = {"date": edit_record["date"], "hours": edit_record["hours"], "orders": edit_record["orders"], "details": edit_record.get("details", "")}
    else:
        initial = {"date": edit_date or today}
    day_form = DayForm(request.POST or None, initial=initial)  # نموذج يوم الشغل
    if request.method == "POST":  # طلب إرسال: يوم شغل جديد/معدل
        if day_form.is_valid():  # يوم شغل جديد/معدل
            v = day_form.cleaned_data  # البيانات النظيفة والمتحقق منها من النموذج (تحويل النصوص لأنواع صحيحة)
            Day.objects.update_or_create(date=v["date"], defaults=dict(  # الحفظ أو التحديث: ابحث عن يوم بنفس التاريخ؛ لو موجود حدّثه، ولو غير موجود أنشئ سجلًا جديدًا
                hours=v["hours"], orders=v["orders"], details=v.get("details", "")))  # القيم المحفوظة: ساعات العمل وعدد الطلبات والتفاصيل من النموذج
            return redirect("/")  # بعد الحفظ نعيد توجيه المتصفح لصفحة الرابط الرئيسي "/" لتحديث العرض (تفادي إعادة الإرسال عند التحديث)
    today = timezone.localdate()
    year = request.GET.get("year") or str(today.year)
    month = request.GET.get("month") or str(today.month)
    data = all_data  # في حالة GET (عرض فقط): نجلب كل الأيام المحسوبة من دالة rows
    if year:  # إذا تم تحديد سنة: نفلتر السجلات لتلك السنة
        data = [r for r in data if r["date"].year == int(year)]
    if month:  # إذا تم تحديد شهر: نفلتر السجلات لذلك الشهر
        data = [r for r in data if r["date"].month == int(month)]
    years = sorted({d.date.year for d in Day.objects.all()})  # قائمة السنوات المتوفرة في قاعدة البيانات (للقوائم المنسدلة)
    return render(request, "index.html", dict(
        form=day_form, data=data, all=calc.total(data),
        years=years, selected_year=year or "", selected_month=month or "", months_list=range(1, 13),
        edit_date=edit_date or edit_day))

@require_POST  # ديكوريتر: يمنع فتح دالة الحذف إلا بطلب POST (لأمان الحذف وحمايته من الروابط العشوائية)
def delete(request, day):  # دالة حذف يوم واحد: day هو التاريخ القادم من الرابط كنص مثل 2026-12-01
    Day.objects.filter(date=date.fromisoformat(day)).delete()  # نحول النص لتاريخ حقيقي (fromisoformat)، نفلتر سجل Day بهذا التاريخ، ثم نحذفه من قاعدة البيانات
    return redirect("/")  # بعد الحذف نرجع للصفحة الرئيسية لعرض البيانات المحدثة

def excel(request):  # دالة تصدير إكسل: تستقبل الطلب وتنشئ ملف Excel يحتوي سجلات الأيام اليومية فقط
    wb = Workbook()  # إنشاء مصنف Excel جديد فارغ في الذاكرة
    ws = wb.active  # الورقة الأولى النشطة افتراضيًا هي ورقة البيانات اليومية
    ws.sheet_view.rightToLeft = True  # ضبط اتجاه الورقة من اليمين لليسار لتناسب العربية
    ws.append(["التاريخ", "الساعات", "الطلبات", "التفاصيل", "كم", "اللترات", "البترول", "الدخل", "الصافي", "متوسط الساعة"])  # عناوين أعمدة الورقة
    data = rows()  # نجلب كل الأيام المحسوبة جاهزة (نفس دالة العرض في الصفحة)
    year = request.GET.get("year")  # سنة التصفية (اختيارية من رابط التحميل)
    month = request.GET.get("month")  # شهر التصفية (اختياري)
    if year:  # إذا تم تحديد سنة: نفلتر السجلات لتلك السنة
        data = [r for r in data if r["date"].year == int(year)]
    if month:  # إذا تم تحديد شهر: نفلتر السجلات لذلك الشهر
        data = [r for r in data if r["date"].month == int(month)]
    for r in data:  # نلف على كل سجل يومي لكتابة صف في الإكسل
        ws.append([r["date"], r["hours"], r["orders"], r["details_display"], r["km"], r["liters"], r["fuel"], r["income"], r["net"], r["per_hour"]])
    ws.append(["المجموع", calc.total(data)["hours"], calc.total(data)["orders"], "—", calc.total(data)["km"], calc.total(data)["liters"], calc.total(data)["fuel"], calc.total(data)["income"], calc.total(data)["net"], "—"])
    for sheet in wb:  # ضبط عرض الأعمدة في كل أوراق الملف: نلف على كل ورقة في المصنف
        for col in "ABCDEFGHIJ":  # نلف على أسماء الأعمدة من A إلى J
            sheet.column_dimensions[col].width = 14  # نجعل عرض كل عمود 14 حرفًا تقريبًا لتنسيق مقروء
    res = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")  # إنشاء رد HTTP بنوع محتوى ملف Excel (.xlsx)
    res["Content-Disposition"] = 'attachment; filename="captain-log.xlsx"'  # ترويسة التنزيل: المتصفح سيحفظ الملف باسم captain-log.xlsx بدل عرضه
    wb.save(res)  # كتابة محتويات مصنف Excel داخل جسم الرد (res) نفسه
    return res  # إرجاع ملف الإكسل للمتصفح لتنزيله

def dashboard(request):  # دالة لوحة التحكم: تجمع الإحصائيات والفترات والتنبؤات وتعرض dashboard.html
    today = timezone.localdate()  # تاريخ اليوم الحالي
    data = rows()  # جلب كل الأيام المحسوبة
    year = request.GET.get("year") or str(today.year)  # سنة التصفية (من الرابط أو الحالية)
    month = request.GET.get("month") or str(today.month)  # شهر التصفية (من الرابط أو الحالي)
    if year:  # إذا حُددت سنة: فلترة السجلات لتلك السنة
        data = [r for r in data if r["date"].year == int(year)]
    if month:  # إذا حُدد شهر: فلترة السجلات لذلك الشهر
        data = [r for r in data if r["date"].month == int(month)]
    today = timezone.localdate()  # إعادة حساب تاريخ اليوم (لضمان الاتساق)
    total = calc.total(data)  # إجمالي السجلات المفلترة
    years = sorted({d.date.year for d in Day.objects.all()})  # قائمة السنوات المتوفرة
    all_data = rows()  # جلب كل الأيام (بدون تصفية) للحسابات (فترة حالية، توقع...)
    current_key = calc.period(today)  # مفتاح الفترة الحالية (1/11/21)
    current_items = [r for r in all_data if calc.period(r["date"]) == current_key]  # سجلات الفترة الحالية
    payout = calc.payout(current_items, current_key)  # حساب كشف الدفع للفترة الحالية
    accounts = calc.split_accounts(payout["left"])  # تقسيم المتبقي على حسابين
    dec_data = [r for r in all_data if r["date"].year == today.year and r["date"].month == today.month]  # سجلات الشهر الحالي
    worked = len(dec_data)  # عدد الأيام المعمولة في الشهر
    avg_net = (sum(r["net"] for r in dec_data) / worked) if worked else 0  # متوسط الصافي في اليوم
    import calendar as _calm  # مكتبة التقويم (لعدد أيام الشهر)
    total_days_month = _calm.monthrange(today.year, today.month)[1]  # عدد أيام الشهر الحالي
    remaining = total_days_month - (max((r["date"].day for r in dec_data), default=0))  # الأيام المتبقية (من آخر يوم معمول)
    projected = sum(r["net"] for r in dec_data) + avg_net * remaining  # التوقع (الصافي current + avg * remaining)
    forecast = dict(worked=worked, avg=avg_net, remaining=remaining, projected=projected,  # بطاقة التوقع
                   current=sum(r["net"] for r in dec_data),
                   diff=projected - sum(r["net"] for r in dec_data))

    # تقسيم السجلات لفترات كل عشرة أيام (1-10، 11-20، 21-آخر الشهر) وحساب الدخل والصافي والبترول لكل فترة
    all_expenses = list(Expense.objects.all().order_by("date"))
    periods = []
    for key, group in groupby(data, key=lambda r: calc.period(r["date"])):
        items = list(group)
        t = calc.total(items)
        y, m, start = key
        end = {1: 10, 11: 20, 21: __import__("calendar").monthrange(y, m)[1]}[start]
        # مصروفات الفترة: فقط المصروفات التي تقع داخل نطاق تواريخ الفترة
        period_start = date(y, m, start)
        period_end = date(y, m, end)
        exp_items = [e for e in all_expenses if period_start <= e.date <= period_end]
        exp_total = sum(e.amount for e in exp_items)
        exp_cats = {}
        for e in exp_items:
            exp_cats[e.category] = exp_cats.get(e.category, 0) + e.amount
        # موعد الصرف: فترة 1 → 23 نفس الشهر، فترة 11 → 3 الشهر الجاي، فترة 21 → 13 الشهر الجاي
        if start == 1:
            pay_date = date(y, m, 23)
        elif start == 11:
            pay_date = calc.next_month(date(y, m, 1), 3)
        else:
            pay_date = calc.next_month(date(y, m, 1), 13)
        p = calc.payout(items, key)
        best = max(items, key=lambda r: r["net"]) if items else None
        worst = min(items, key=lambda r: r["net"]) if items else None
        maxnet = max((r["net"] for r in items), default=1) or 1
        avg_net = total["net"] / len(items) if items else 0
        alerts = []
        for r in items:
            if r["orders"] == 0:
                alerts.append(f"يوم {r['date'].day}: صفر طلبات")
            if avg_net and r["net"] < avg_net:
                alerts.append(f"يوم {r['date'].day}: صافي أقل من المتوسط")
        periods.append(dict(
            label=f"{start}-{end} / {m}-{y}",
            income=total["income"],
            net=total["net"],
            fuel=total["fuel"],
            orders=total["orders"],
            hours=t["hours"],
            expenses=round(exp_total, 2),
            net_after_expenses=round(total["net"] - exp_total, 2),
            exp_cats=exp_cats,
            pay_date=pay_date,
            card=p["card"], ship=p["ship"], first=p["first"], second=p["second"],
            left=p["left"], short=p["short"],
            net_per_hour=round(total["net"] / t["hours"], 3) if t["hours"] else 0,
            best_day=best["date"] if best else None,
            worst_day=worst["date"] if worst else None,
            days=[(r["date"], r["net"], round(r["net"]/maxnet*100)) for r in items],
            alerts=alerts,
        ))
    periods.sort(key=lambda p: p["pay_date"])
    prev = None
    for p in periods:
        if prev:
            p["income_growth"] = round((p["income"] - prev["income"]) / prev["income"] * 100, 1) if prev["income"] else 0
            p["net_growth"] = round((p["net"] - prev["net"]) / prev["net"] * 100, 1) if prev["net"] else 0
        else:
            p["income_growth"] = None
            p["net_growth"] = None
        prev = p

    # قسم «أيام الأسبوع»: متوسط الصافي والطلبات والساعات لكل يوم من السبت إلى الجمعة
    day_names = ["السبت", "الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة"]  # أسماء أيام الأسبوع (السبت أولًا)
    buckets = [{"name": n, "net": 0.0, "orders": 0, "hours": 0.0, "count": 0} for n in day_names]  # حاوية لكل يوم (صافي، طلبات، ساعات، عدد)
    for r in data:  # نوزع كل سجل على حاوية يوم الأسبوع المناسب
        idx = (r["date"].weekday() + 2) % 7  # تحويل weekday() (الاثنين=0) إلى فهرس (السبت=0)
        b = buckets[idx]  # حاوية يوم هذا السجل
        b["net"] += r["net"]; b["orders"] += r["orders"]; b["hours"] += r["hours"]; b["count"] += 1  # تجميع القيم
    for b in buckets:  # حساب المعدلات لكل يوم
        c = b["count"] or 1  # مقسوم (تجنب القسمة على صفر)
        b["avg_net"] = round(b["net"] / c, 2) if b["count"] else 0  # متوسط الصافي
        b["avg_orders"] = round(b["orders"] / c, 1) if b["count"] else 0  # متوسط الطلبات
        b["avg_hours"] = round(b["hours"] / c, 1) if b["count"] else 0  # متوسط الساعات
    active = [b for b in buckets if b["count"]]  # الأيام التي لديها بيانات
    best = max(active, key=lambda b: b["avg_net"]) if active else None  # أفضل يوم (أعلى متوسط صافي)
    worst = min(active, key=lambda b: b["avg_net"]) if active else None  # أسوأ يوم (أقل متوسط صافي)

    # بطاقة «الهدف الشهري»
    import calendar as _cal
    goal = calc.get_setting("monthly_goal")  # الهدف الشهري (صافي)
    cm_data = [r for r in all_data if r["date"].year == today.year and r["date"].month == today.month]  # سجلات الشهر الحالي
    cm_net = sum(r["net"] for r in cm_data)  # صافي الشهر الحالي
    total_days = _cal.monthrange(today.year, today.month)[1]  # عدد أيام الشهر
    remaining_days = total_days - today.day  # الأيام المتبقية
    progress = (cm_net / goal * 100) if goal else 0  # نسبة التقدم %
    required_avg = ((goal - cm_net) / remaining_days) if (goal and remaining_days > 0) else 0  # المطلوب في اليوم للوصول للهدف
    expected = goal * (today.day / total_days) if goal else 0  # التقدم المتوقع حسب اليوم
    status = "متقدم" if cm_net >= expected else "متأخر"  # حالة التقدم
    goal_card = dict(goal=goal, current=cm_net, progress=round(progress, 1), remaining=round(goal - cm_net, 2),  # بطاقة الهدف
                     remaining_days=remaining_days, required_avg=round(required_avg, 2), status=status)

    # منحنى الصافي التراكمي + متوسط متحرك 7 أيام
    sorted_data = sorted(data, key=lambda r: r["date"])
    cum = []
    running = 0
    for r in sorted_data:
        running += r["net"]
        cum.append((r["date"], running))
    ma = []
    for i, r in enumerate(sorted_data):
        window = sorted_data[max(0, i - 6):i + 1]
        ma.append((r["date"], sum(x["net"] for x in window) / len(window)))
    w, h = 600, 180
    # scale to 0..100 width/height
    if cum:
        ys = [y for _, y in cum] + [y for _, y in ma]
        ymin, ymax = min(ys), max(ys)
        rng = ymax - ymin or 1
        def pt(i, y):
            x = i / (len(sorted_data) - 1) * w if len(sorted_data) > 1 else w / 2
            yy = h - (y - ymin) / rng * h
            return f"{x:.1f},{yy:.1f}"
        cum_pts = " ".join(pt(i, y) for i, (_, y) in enumerate(cum))
        ma_pts = " ".join(pt(i, y) for i, (_, y) in enumerate(ma))
    else:
        cum_pts = ma_pts = ""
    curve = dict(cum=cum_pts, ma=ma_pts, w=w, h=h)

    # بطاقة «الأسعار المعتمدة»: الثوابت المستخدمة فعلياً في الحساب مع رابط للإعدادات
    rates = {
        "price": calc.get_setting("price"),
        "kmh": calc.get_setting("kmh"),
        "l100": calc.get_setting("l100"),
        "fuel": calc.get_setting("fuel"),
    }

    # تقويم شهري: شبكة 7×5 لأيام الشهر المحدد (أو الشهر الحالي افتراضياً)
    import calendar as _cal
    cal_year = int(year) if year else today.year
    cal_month = int(month) if month else today.month
    cal_data_by_day = {r["date"].day: r for r in data if r["date"].year == cal_year and r["date"].month == cal_month}
    nets = [r["net"] for r in cal_data_by_day.values() if r["net"] is not None]
    net_min = min(nets) if nets else 0
    net_max = max(nets) if nets else 0
    net_range = net_max - net_min or 1
    _cal.setfirstweekday(5)  # السبت أول يوم
    month_weeks = _cal.monthcalendar(cal_year, cal_month)
    cal_grid = []
    for week in month_weeks:
        week_days = []
        for day in week:
            if day == 0:
                week_days.append(None)
            else:
                r = cal_data_by_day.get(day)
                is_today = (day == today.day and cal_year == today.year and cal_month == today.month)
                if r:
                    ratio = (r["net"] - net_min) / net_range
                    week_days.append({
                        "day": day, "net": r["net"], "orders": r["orders"],
                        "ratio": round(max(0.15, ratio), 2), "is_today": is_today,
                        "has_record": True, "zero_orders": r["orders"] == 0,
                    })
                else:
                    week_days.append({
                        "day": day, "net": 0, "orders": 0, "ratio": 0,
                        "is_today": is_today, "has_record": False, "zero_orders": False,
                    })
        cal_grid.append(week_days)

    return render(request, "dashboard.html", dict(
        total=total, years=years,
        selected_year=year or "", selected_month=month or "",
        months_list=range(1, 13), count=len(data), periods=periods,
        payout=payout, accounts=accounts, forecast=forecast,
        weekdays=buckets, best_day=best, worst_day=worst,
        goal=goal_card, curve=curve, rates=rates,
        cal_year=cal_year, cal_month=cal_month, cal_grid=cal_grid,
        cal_month_name=_cal.month_name[cal_month], cal_net_min=net_min, cal_net_max=net_max,
        top5=sorted(data, key=lambda r: r["net"], reverse=True)[:5],
        bottom5=sorted(data, key=lambda r: r["net"])[:5],
        unit=dict(
            income_per_order=round(total["income"] / total["orders"], 2) if total["orders"] else 0,
            fuel_per_order=round(total["fuel"] / total["orders"], 2) if total["orders"] else 0,
            net_per_order=round(total["net"] / total["orders"], 2) if total["orders"] else 0,
        )))

def dashboard_excel(request):
    data = rows()
    year = request.GET.get("year")
    month = request.GET.get("month")
    if year:
        data = [r for r in data if r["date"].year == int(year)]
    if month:
        data = [r for r in data if r["date"].month == int(month)]
    t = calc.total(data)
    wb = Workbook()
    ws = wb.active
    ws.title = "الملخص"
    ws.sheet_view.rightToLeft = True
    ws.append(["العدد", "الساعات", "الطلبات", "الدخل", "البترول", "الصافي"])
    ws.append([len(data), t["hours"], t["orders"], t["income"], t["fuel"], t["net"]])
    ws2 = wb.create_sheet("الفترات")
    ws2.sheet_view.rightToLeft = True
    ws2.append(["الفترة", "الدخل", "الصافي", "البترول", "الطلبات", "الساعات", "موعد الصرف"])
    for key, group in groupby(data, key=lambda r: calc.period(r["date"])):
        items = list(group)
        tt = calc.total(items)
        y, m, start = key
        end = {1: 10, 11: 20, 21: __import__("calendar").monthrange(y, m)[1]}[start]
        if start == 1:
            pay_date = date(y, m, 23)
        elif start == 11:
            pay_date = calc.next_month(date(y, m, 1), 3)
        else:
            pay_date = calc.next_month(date(y, m, 1), 13)
        ws2.append([f"{start}-{end}/{m}-{y}", tt["income"], tt["net"], tt["fuel"], tt["orders"], tt["hours"], pay_date])
    res = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    res["Content-Disposition"] = 'attachment; filename="dashboard-summary.xlsx"'
    wb.save(res)
    return res


class YearField(forms.IntegerField):
    def to_python(self, value):
        if value in (None, ""):
            return None
        text = str(value).strip()
        try:
            return int(float(text))
        except ValueError:
            pass
        try:
            return date.fromisoformat(text).year
        except ValueError:
            pass
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date().year
        except ValueError:
            return super().to_python(value)


class SettingForm(forms.Form):  # نموذج الإعدادات (سعر الطلب، كم/ساعة، لتر/100كم، سعر اللتر، الهدف الشهري، سنة السعر الجديد وسعده)
    price = forms.FloatField(label="سعر الطلب", min_value=0)
    kmh = forms.FloatField(label="كم/ساعة", min_value=0)
    l100 = forms.FloatField(label="لتر/100كم", min_value=0)
    fuel = forms.FloatField(label="سعر اللتر", min_value=0)
    monthly_goal = forms.FloatField(label="الهدف الشهري (صافي)", min_value=0, required=False)
    new_year = YearField(label="سنة السعر الجديد", min_value=1900, max_value=3000, required=False)
    new_year_price = forms.FloatField(label="سعر السنة الجديدة", min_value=0, required=False)


def _setting_initial_value(key, raw):
    try:
        return int(float(raw)) if key == "new_year" else float(raw)
    except (TypeError, ValueError):
        pass
    if key == "new_year":
        try:
            return date.fromisoformat(raw).year
        except (TypeError, ValueError):
            return None
    return None


def settings(request):  # صفحة الإعدادات: عرض وتعديل قيم الإعدادات المخزنة في جدول Setting
    initial = {"price": 1.3, "kmh": 25, "l100": 8.5, "fuel": 0.229,
               "new_year": 2027, "new_year_price": 1.1}
    for s in Setting.objects.all():
        if s.key in initial:
            value = _setting_initial_value(s.key, s.value)
            if value is not None:
                initial[s.key] = value
    form = SettingForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        v = form.cleaned_data
        for k, val in v.items():
            if val is None:
                continue
            Setting.objects.update_or_create(key=k, defaults={"value": str(val)})
        return redirect("/settings/")
    return render(request, "settings.html", {"form": form})


def expenses(request):  # صفحة مصروفات التشغيل: عرض القائمة، إضافة مصروف جديد
    exp_form = ExpenseForm(request.POST or None)
    if request.method == "POST" and exp_form.is_valid():
        v = exp_form.cleaned_data
        Expense.objects.create(date=v["date"], category=v["category"], amount=v["amount"])
        return redirect("/expenses/")
    today = timezone.localdate()
    year = request.GET.get("year") or str(today.year)
    month = request.GET.get("month") or str(today.month)
    exps = Expense.objects.all().order_by("-date")
    if year:
        exps = exps.filter(date__year=int(year))
    if month:
        exps = exps.filter(date__month=int(month))
    total_exp = sum(e.amount for e in exps)
    cats = {}
    for e in exps:
        cats[e.category] = cats.get(e.category, 0) + e.amount
    years = sorted({e.date.year for e in Expense.objects.all()})
    return render(request, "expenses.html", dict(
        form=exp_form, exps=exps, total_exp=total_exp, cats=cats,
        years=years, selected_year=year or "", selected_month=month or "", months_list=range(1, 13)))


@require_POST  # حذف مصروف واحد بطلب POST فقط
def delete_expense(request, exp_id):
    Expense.objects.filter(pk=exp_id).delete()
    return redirect("/expenses/")

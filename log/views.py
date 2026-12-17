from datetime import date  # استيراد نوع التاريخ date من بايثون: نستخدمه لتحويل النص القادم من الرابط إلى تاريخ فعلي عند الحذف
from itertools import groupby  # استيراد groupby: تجمّع السجلات المتجاورة المتشابهة (مثلاً كل أيام نفس الشهر أو نفس فترة الدفع) في مجموعات
from django import forms  # استيراد نظام النماذج في Django: لتعريف وتأكيد صحة نموذج إدخال بيانات اليوم
from django.http import HttpResponse  # استيراد HttpResponse: لإرجاع رد HTTP من السيرفر، ونستخدمه هنا لإرجاع ملف إكسل للتنزيل
from django.shortcuts import redirect, render  # redirect = تحويل الصفحة لرابط آخر، و render = عرض قالب HTML مع بيانات جاهزة
from django.utils import timezone  # استيراد timezone: يعطينا تاريخ/وقت اليوم الحالي حسب توقيت السيرفر المحلي
from django.views.decorators.http import require_POST  # مزخرف (ديكوريتر) يجبر الدالة على استقبال طلب POST فقط، ويرفض أي GET
from openpyxl import Workbook  # استيراد Workbook من مكتبة openpyxl: لإنشاء ملف Excel من الكود
from . import calc  # استيراد ملف calc.py الموجود في نفس المجلد (. تعني نفس الباكدج): يحتوي دوال الحساب مثل row وtotal وpayout
from .models import Day, RenewalPayment, RENEWAL_TYPES  # استيراد نموذج Day من نفس الباكدج: جدول قاعدة البيانات الذي يخزن يوم شغل واحد لكل سجل

class DayForm(forms.Form):  # تعريف نموذج الإدخال DayForm: يمثل حقول صفحة إدخال/تعديل يوم الشغل (ليس جدول قاعدة بيانات)
    date = forms.DateField(label="التاريخ", widget=forms.DateInput(attrs={"type": "date"}))  # حقل التاريخ: عنوانه "التاريخ"، ويظهر في الصفحة كمنتقي تاريخ HTML5 من نوع date
    hours = forms.FloatField(label="ساعات العمل", min_value=0, max_value=24)  # حقل ساعات العمل: رقم عشري بين 0 و24 ساعة كحد أقصى في اليوم
    orders = forms.IntegerField(label="عدد الطلبات", min_value=0)  # حقل عدد الطلبات: عدد صحيح لا يقل عن 0
    bonus = forms.FloatField(label="البونس", min_value=0, required=False)  # حقل البونس: قيمة عشرية لا تقل عن 0 وغير إلزامي (يمكن تركه فارغًا)
    extra = forms.FloatField(label="زيادة المسافة", min_value=0, required=False)  # حقل زيادة المسافة (extra): قيمة عشرية لا تقل عن 0 وغير إلزامي (يمكن تركه فارغًا)

class RenewalPaymentForm(forms.Form):  # نموذج إدخال دفعة تجديد يدوية: يضيفها الكابتن عند تجديد أي مستند للسيارة
    date = forms.DateField(label="التاريخ", widget=forms.DateInput(attrs={"type": "date"}))  # تاريخ الدفع
    doc_type = forms.ChoiceField(label="نوع التجديد", choices=RENEWAL_TYPES)  # نوع المستند: تأمين / شرطة / بطاقة تشغيل
    amount = forms.FloatField(label="المبلغ (ريال)", min_value=0)  # المبلغ المدفوع يدوياً
def rows():  # تعريف دالة rows: تجهز كل أيام الشغل من قاعدة البيانات محسوبة وجاهزة للعرض أو التصدير
    data = [calc.row(d) for d in Day.objects.order_by("date")]  # نجلب كل سجلات Day مرتبة بالتاريخ تصاعديًا، ونحول كل يوم بسطر calc.row إلى سجل حسابي (كم/لترات/صافي...)
    collected = 0  # عداد تجميع مبلغ التجديد حتى الآن أثناء اللف على الأيام (يبدأ بصفر)
    for r in data:  # نلف على كل سجل يومي محسوب بالترتيب الزمني
        collected += r["renewal"]  # نضيف خصم تجديد اليوم الحالي (1.9 داخل الفترة أو 0 خارجها) للمجمّع التراكمي
        r["remaining_goal"] = round(max(0, calc.RENEWAL_GOAL - collected), 3)  # المتبقي على هدف التجديد بعد هذا اليوم = الهدف الكلي 120 - المجمّع التراكمي لحد اليوم (بحد أدنى 0 ومقرب لـ3 علامات)
    return data  # نرجع القائمة كلها مع إضافة حقل المتبقي على الهدف لكل سجل

def index(request):  # تعريف الصفحة الرئيسية: تستقبل طلب الزائر (request) وتعرض الجدول والنموذج أو تحفظ يومًا / دفعة تجديد
    today = timezone.localdate()  # تاريخ اليوم الحالي (بدون وقت) حسب المنطقة الزمنية للسيرفر
    day_form = DayForm(request.POST or None, initial={"date": today})  # نموذج يوم الشغل
    renew_form = RenewalPaymentForm(request.POST or None)  # نموذج دفعة التجديد اليدوية
    if request.method == "POST":  # طلب إرسال: إما يوم شغ ل جديد أو دفعة تجديد يدوية
        if "doc_type" in request.POST and renew_form.is_valid():  # دفعة تجديد يدوية: يتغير الدخل/المجمّع عند إضافتها
            v = renew_form.cleaned_data  # البيانات النظيفة للدفعة اليدوية
            RenewalPayment.objects.create(date=v["date"], doc_type=v["doc_type"], amount=v["amount"] or 0)  # حفظ الدفعة في قاعدة البيانات
            return redirect("/")  # إعادة التوجيه لتحديث العرض
        elif day_form.is_valid():  # يوم شغ ل جديد/معدل
            v = day_form.cleaned_data  # البيانات النظيفة والمتحقق منها من النموذج (تحويل النصوص لأنواع صحيحة)
            old = v["date"] < calc.NO_BONUS_FROM  # هل التاريخ قبل 13-12-2026؟ (الفترة القديمة التي كان فيها البونص والزيادة مسموحين)
            Day.objects.update_or_create(date=v["date"], defaults=dict(  # الحفظ أو التحديث: ابحث عن يوم بنفس التاريخ؛ لو موجود حدّثه، ولو غير موجود أنشئ سجلًا جديدًا
                hours=v["hours"], orders=v["orders"],  # القيم المحفوظة: ساعات العمل وعدد الطلبات من النموذج
                bonus=(v["bonus"] or 0) if old else 0, extra=(v["extra"] or 0) if old else 0))  # البونس والزيادة: لو التاريخ قديم نأخذ القيمة المدخلة أو 0 لو فارغة، ولو التاريخ حديث نفرضهما 0
            return redirect("/")  # بعد الحفظ نعيد توجيه المتصفح لصفحة الرابط الرئيسي "/" لتحديث العرض (تفادي إعادة الإرسال عند التحديث)
    data = rows()  # في حالة GET (عرض فقط): نجلب كل الأيام المحسوبة من دالة rows
    stages_data = calc.renewal_stages(data, today)  # مراحل التجديد المحسوبة مرة واحدة: تُستخدم لجدول المراحل ولتوزيع مبلغ كل مرحلة على راتب فترة تمويلها
    funding_by_period = {calc.period(s["funding"][0]): s for s in stages_data}  # خريطة: مفتاح فترة الدفع ← مرحلة التجديد المموّلة من راتبها (التأمين مثلًا من فترة 1-10)
    payments = list(RenewalPayment.objects.order_by("-date", "-id"))  # كل دفعات التجديد اليدوية المسجلة (الأحدث أولاً)
    type_summary = calc.renewal_type_summary(payments, today)  # تفاصيل المتبقي لكل نوع بنوعه مع المجموع في النهاية
    months = []  # قائمة الشهور التي ستعرض في الصفحة (تبدأ فارغة وسنملؤها)
    for (y, m), items in groupby(data, key=lambda r: (r["date"].year, r["date"].month)):  # نجمع السجلات حسب (السنة، الشهر)؛ y=السنة و m=الشهر، و items كل أيام ذلك الشهر
        items = list(items)  # groupby يعطي مجمّعًا مؤقتًا (iterator) فنحوّله لقائمة فعلية لاستخدامه أكثر من مرة
        periods = [(list(g), k) for k, g in groupby(items, key=lambda r: calc.period(r["date"]))]  # داخل الشهر، نقسم الأيام لفترات دفع (1-10، 11-20، 21-آخر الشهر) ونخزن (سجلات الفترة، مفتاحها)
        months.append(dict(label=f"{m}-{y}", total=calc.total(items),  # عنوان الشهر بصيغة شهر-سنة وإجمالي كل حقول الشهر من calc.total
                           periods=[dict(rows=g, pay=calc.payout(g, k), remaining=g[-1]["remaining_goal"] if g else calc.RENEWAL_GOAL, funding=funding_by_period.get(k)) for g, k in periods]))  # لكل فترة: سجلاتها + حساب كشف الدفع + المتبقي على هدف التجديد عند آخر يوم في الفترة + مرحلة التجديد المموّلة من راتبها إن وجدت (لتوزيع دخلها عليها)
    return render(request, "index.html", dict(form=day_form, renew_form=renew_form, months=months,  # نعرض قالب index.html مع بيانات: النموذجين، والشهور مقسمة لفترات
                  all=calc.total(data), goal=calc.renewal_goal(data, today), stages=stages_data,  # إجمالي الكل، ملخص هدف التجديد (مع النسبة والأيام للمهلة بتاريخ اليوم)، ومراحل التجديد المحسوبة مسبقًا
                  need=calc.needed_hours(data, today), payments=payments, type_summary=type_summary))  # دفعات التجديد اليدوية وتفاصيل المتبقي لكل نوع مع المجموع

@require_POST  # ديكوريتر: يمنع فتح دالة الحذف إلا بطلب POST (لأمان الحذف وحمايته من الروابط العشوائية)
def delete(request, day):  # دالة حذف يوم واحد: day هو التاريخ القادم من الرابط كنص مثل 2026-12-01
    Day.objects.filter(date=date.fromisoformat(day)).delete()  # نحول النص لتاريخ حقيقي (fromisoformat)، نفلتر سجل Day بهذا التاريخ، ثم نحذفه من قاعدة البيانات
    return redirect("/")  # بعد الحذف نرجع للصفحة الرئيسية لعرض البيانات المحدثة

@require_POST  # مزخرف يجبر الدالة على استقبال طلب POST فقط
def delete_renewal(request, pk):  # حذف دفعة تجديد يدوية حسب المعرف הראשي
    RenewalPayment.objects.filter(pk=pk).delete()  # حذف سجل الدفعة اليدوية بالمعرف
    return redirect("/")  # الرجوع للصفحة الرئيسية بعد الحذف

def excel(request):  # دالة تصدير إكسل: تستقبل الطلب وتنشئ ملف Excel جاهزًا للتنزيل يحتوي 3 أوراق (الأيام، الرواتب، هدف التجديد)
    wb = Workbook()  # إنشاء مصنف Excel جديد فارغ في الذاكرة
    ws = wb.active  # الورقة الأولى النشطة افتراضيًا هي ورقة البيانات اليومية
    ws.sheet_view.rightToLeft = True  # ضبط اتجاه الورقة من اليمين لليسار لتناسب العربية
    ws.append(["التاريخ", "الساعات", "الطلبات", "المسافة", "اللترات", "البترول",  # صف عناوين أعمدة الورقة الأولى: أول 6 أعمدة
               "الدخل", "الصافي", "التجديد", "البونس", "زيادة المسافة", "المتبقي للتجديد"])  # بقية عناوين الأعمدة، وآخر عمود هو المتبقي على هدف التجديد بعد كل يوم
    data = rows()  # نجلب كل الأيام المحسوبة جاهزة (نفس دالة العرض في الصفحة)
    for r in data:  # نلف على كل سجل يومي لكتابة صف في الإكسل
        ws.append([r["date"]] + [r[k] for k in calc.KEYS] + [r["remaining_goal"]])  # الصف = التاريخ + قيم الحقول المحسوبة بالترتيب (hours..extra) + المتبقي على الهدف
    ws.append(["المجموع"] + [calc.total(data)[k] for k in calc.KEYS] + [calc.renewal_goal(data)["left"]])  # صف أخير "المجموع": إجمالي كل حقل + المتبقي الكلي على هدف التجديد
    stages = calc.renewal_stages(data, timezone.localdate())  # تفاصيل مراحل التجديد الثلاث وحالة كل مرحلة بتاريخ اليوم (من calc.renewal_stages): تستخدم في ورقتي الرواتب وهدف التجديد
    funding_by_period = {calc.period(s["funding"][0]): s for s in stages}  # خريطة: مفتاح فترة الدفع ← مرحلة التجديد المموّلة من راتبها (لتوزيع دخل كل راتب على مرحلته)
    pays = wb.create_sheet("الرواتب")  # إنشاء ورقة ثانية باسم "الرواتب" لملخص فترات الدفع
    pays.sheet_view.rightToLeft = True  # اتجاه اليمين لليسار لورقة الرواتب أيضًا
    pays.append(["الفترة", "موعد الصرف", "الدخل", "بطاقة البترول", "الشحن", "التجديد", "الحساب 1", "الحساب 2", "العجز", "مبلغ المرحلة من الدخل", "المتبقي بعد مبلغ المرحلة", "المتبقي بعد المرحلة في الحساب 1", "المتبقي بعد المرحلة في الحساب 2"])  # عناوين أعمدة الرواتب: الفترة وموعد الصرف وبنود الخصم والدخل والدفعات والعجز ثم توزيع الدخل على مبلغ مرحلة التجديد المموّلة من هذا الراتب ونصيب كل حساب من المتبقي بعدها
    for k, g in groupby(data, key=lambda r: calc.period(r["date"])):  # نجمع الأيام المتجاورة حسب فترة الدفع؛ k مفتاح الفترة و g سجلاتها
        p = calc.payout(list(g), k)  # حساب كشف دفع الفترة (قائمة لأن groupby مؤقتة) من دالة calc.payout
        funding = funding_by_period.get(k)  # مرحلة التجديد المموّلة من راتب هذه الفترة إن وجدت (مثل التأمين من راتب 1-10 ديسمبر)
        pays.append([p[x] for x in ["label", "pay", "income", "card", "ship", "renewal", "first", "second", "short"]] + [funding["amount"] if funding else "", funding["remainder_after_stage"] if funding else "", funding["remainder_first"] if funding else "", funding["remainder_second"] if funding else ""])  # صف الفترة: عنوانها، موعد صرفها، الدخل، كارت البنزين، الشحن، التجديد، الدفعة الأولى والثانية، والعجز، ثم مبلغ مرحلتها والمتبقي بعدها من الدخل ونصيب كل حساب من هذا المتبقي
    goal = calc.renewal_goal(data, timezone.localdate())  # ملخص هدف التجديد الكلي: المجمّع والمتبقي ونسبته والأيام لانتهاء مهلة التجميع (من calc.renewal_goal)
    goal_sheet = wb.create_sheet("هدف التجديد")  # إنشاء ورقة ثالثة باسم "هدف التجديد" لتفصيل خطة التجميع
    goal_sheet.sheet_view.rightToLeft = True  # اتجاه اليمين لليسار لورقة هدف التجديد
    goal_sheet.append(["هدف تجديد السيارة", "المبلغ (ريال)"])  # عنوان قسم ملخص التجديد: اسم البند ومبلغه بالريال
    for stage in stages:  # نلف على المراحل الثلاث (تأمين، شرطة، بطاقة تشغيل)
        goal_sheet.append([stage["label"], stage["amount"]])  # كل مرحلة في صف: اسمها ومبلغها المطلوب
    goal_sheet.append(["المبلغ الكامل للتجديد", goal["goal"]])  # صف إجمالي الهدف الكلي (120)
    goal_sheet.append(["المجمّع من الجدول حتى الآن", goal["collected"]])  # صف ما تم تجميعه فعلًا من خصومات التجديد اليومية
    goal_sheet.append(["المتبقي للوصول للمبلغ الكامل", goal["left"]])  # صف المتبقي للوصول للهدف الكامل
    goal_sheet.append(["نسبة الاكتمال %", goal["progress"]])  # صف نسبة تقدم التجميع من الهدف الكلي
    goal_sheet.append(["نسبة المتبقي %", goal["remaining_pct"]])  # صف نسبة المبلغ المتبقي من الهدف الكلي
    goal_sheet.append(["تاريخ انتهاء مهلة التجميع", goal["deadline"]])  # صف آخر يوم في مهلة تجميع مبلغ التجديد الكامل (10-2-2027)
    goal_sheet.append(["الأيام المتبقية حتى انتهاء مهلة التجميع", goal["days_left"]])  # صف الأيام المتبقية من اليوم حتى انتهاء مهلة التجميع
    goal_sheet.append([])  # صف فارغ للفصل البصري قبل جدول المراحل التفصيلي
    goal_sheet.append(["المرحلة", "مبلغ المرحلة", "المبلغ التراكمي", "تاريخ الانتهاء", "راتب التجهيز", "بداية فترة التمويل", "نهاية فترة التمويل", "بداية فترة التجديد", "نهاية فترة التجديد", "متاح من راتب الفترة", "متبقي مبلغ المرحلة بعد راتب الفترة",  # عناوين جدول المراحل: الاسم والمبلغ والتراكمي والانتهاء وراتب التمويل وفترتاه (التمويل والتنفيذ) ومتاح الراتب وناقصه
                       "المتبقي لإكمالها", "نسبة المتبقي %", "الأيام لراتب التجهيز", "ساعات دوام يومياً على الأقل", "طلبات توصيل يومياً على الأقل"])  # بقية العناوين: المتبقي التراكمي ونسبته وأيام متبقية لراتب التجهيز والحد اليومي الأدنى من الساعات والطلبات
    for s in stages:  # نلف على مراحل التجديد المحسوبة (كل مرحلة بها الحقول التفصيلية)
        goal_sheet.append([s["label"], s["amount"], s["cumulative"], s["expires"], s["salary"], s["funding"][0], s["funding"][1], s["window"][0], s["window"][1], s["funding_cash"], s["funding_left"], s["left"], s["remaining_pct"], s["days"], s["hours"], s["orders"]])  # صف المرحلة بالتفصيل: الاسم، المبلغ، التراكمي، الانتهاء، راتب التجهيز، فترتا التمويل والتنفيذ، متاح الراتب وناقص المرحلة عنه، المتبقي التراكمي ونسبته، الأيام، الساعات/الطلبات اليومية
    for sheet in wb:  # ضبط عرض الأعمدة في كل أوراق الملف: نلف على كل ورقة في المصنف
        for col in "ABCDEFGHIJKLMNOP":  # نلف على أسماء الأعمدة من A إلى P (16 عمودًا، أوسع ورقة هي ورقة هدف التجديد)
            sheet.column_dimensions[col].width = 14  # نجعل عرض كل عمود 14 حرفًا تقريبًا لتنسيق مقروء
    res = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")  # إنشاء رد HTTP بنوع محتوى ملف Excel (.xlsx)
    res["Content-Disposition"] = 'attachment; filename="captain-log.xlsx"'  # ترويسة التنزيل: المتصفح سيحفظ الملف باسم captain-log.xlsx بدل عرضه
    wb.save(res)  # كتابة محتويات مصنف Excel داخل جسم الرد (res) نفسه
    return res  # إرجاع ملف الإكسل للمتصفح لتنزيله

from django.urls import include, path  # path وinclude لتعريف مسارات URL
from log import views  # استيراد views من تطبيق log
urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),  # ترجمة اللغة
    path("", views.dashboard),  # الصفحة الرئيسية: dashboard
    path("dashboard/", views.dashboard),  # لوحة التحكم
    path("index/", views.index),  # صفحة الإدخال/العرض (index)
    path("delete/<str:day>/", views.delete),  # حذف يوم (POST فقط)
    path("excel/", views.excel),  # تصدير Excel للسجلات (index)
    path("dashboard/excel/", views.dashboard_excel),  # تصدير Excel للوحة التحكم
    path("settings/", views.settings),  # صفحة الإعدادات
    path("expenses/", views.expenses),  # صفحة المصاريف
    path("delete-expense/<int:exp_id>/", views.delete_expense),  # حذف مصروف (POST فقط)
]

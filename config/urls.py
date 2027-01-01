from django.urls import path  # path لتعريف مسار URL
from log import views  # استيراد views من تطبيق log
urlpatterns = [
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

from django.urls import path
from log import views
urlpatterns = [
    path("", views.index),
    path("delete/<str:day>/", views.delete),
    path("excel/", views.excel),
    path("dashboard/excel/", views.dashboard_excel),
    path("dashboard/", views.dashboard),
    path("settings/", views.settings),
    path("expenses/", views.expenses),
    path("delete-expense/<int:exp_id>/", views.delete_expense),
]

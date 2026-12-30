from django.urls import path
from log import views
urlpatterns = [
    path("", views.index),
    path("delete/<str:day>/", views.delete),
    path("excel/", views.excel),
    path("dashboard/", views.dashboard),
    path("settings/", views.settings),
]

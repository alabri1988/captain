from django.urls import path
from log import views
urlpatterns = [
    path("", views.index), 
    path("delete/<str:day>/", views.delete), 
    path("delete_renewal/<int:pk>/", views.delete_renewal),
    path("excel/", views.excel)
]

from django.urls import path
from . import views

app_name = "inicio"
urlpatterns = [
    path("", views.splash, name="splash"),
    path("inicio/", views.home, name="home"),
    path("dashboard/", views.home, name="dashboard"),
    path("salud/", views.salud, name="salud"),
]

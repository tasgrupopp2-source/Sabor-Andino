from django.urls import path
from django.views.generic import RedirectView

# /dashboard/ lleva al panel principal, que está en /inicio/.
app_name = "dashboard"
urlpatterns = [
    path("", RedirectView.as_view(pattern_name="inicio:home", permanent=False), name="home"),
]

from django.urls import path
from . import views

app_name = "clients"
urlpatterns = [
    path("", views.ClienteListView.as_view(), name="list"),
    path("new/", views.ClienteCreateView.as_view(), name="create"),
    path("<int:pk>/", views.ClienteDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.ClienteUpdateView.as_view(), name="update"),
]

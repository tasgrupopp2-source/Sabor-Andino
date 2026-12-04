
from django.urls import path
from . import views

app_name = "products"

# Rutas para la gestión de productos
urlpatterns = [
    path("", views.ProductoListView.as_view(), name="list"),
    path("new/", views.ProductoCreateView.as_view(), name="create"),
    path("<int:pk>/", views.ProductoDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.ProductoUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", views.ProductoDeleteView.as_view(), name="delete"),
]

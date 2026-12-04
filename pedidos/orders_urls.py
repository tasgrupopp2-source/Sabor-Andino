from django.urls import path
from . import views

app_name = "orders"
urlpatterns = [
    path("", views.PedidoListView.as_view(), name="list"),
    path("new/", views.PedidoCreateView.as_view(), name="create"),
    path("<int:pk>/", views.PedidoDetailView.as_view(), name="detail"),
    path("<int:pk>/status/", views.PedidoCambiarEstadoView.as_view(), name="change_status"),
]

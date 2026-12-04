from django.urls import path
from . import views

app_name = "stock"
urlpatterns = [
    path("inventory/", views.StockInventoryView.as_view(), name="inventory"),
    path("", views.StockAlertasView.as_view(), name="alerts"),
    path("movements/", views.MovimientoStockListView.as_view(), name="movements"),
    path("movements/new/", views.MovimientoStockCreateView.as_view(), name="movement_create"),
]

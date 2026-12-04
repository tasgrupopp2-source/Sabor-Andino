from django.urls import path
from . import views

app_name = "suppliers"
urlpatterns = [
    path("", views.SupplierListView.as_view(), name="list"),
    path("new/", views.SupplierCreateView.as_view(), name="create"),
    path("<int:pk>/", views.SupplierDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.SupplierUpdateView.as_view(), name="update"),
    path("orders/", views.PurchaseOrderListView.as_view(), name="purchase_list"),
    path("orders/new/", views.PurchaseOrderCreateView.as_view(), name="purchase_create"),
    path("orders/<int:pk>/", views.PurchaseOrderDetailView.as_view(), name="purchase_detail"),
    path("orders/<int:pk>/receive/", views.PurchaseOrderReceiveView.as_view(), name="purchase_receive"),
]

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("catalogo/", include("catalogo.urls")),
    path("products/", include("catalogo.alias_urls")),
    path("pedidos/", include("pedidos.urls")),
    path("clients/", include("pedidos.alias_urls")),
    path("orders/", include("pedidos.orders_urls")),
    path("stock/", include("pedidos.stock_urls")),
    path("suppliers/", include("suppliers.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("", include("inicio.urls")),
]
admin.site.site_header = "Administración de la organización"
admin.site.site_title = "Administración"

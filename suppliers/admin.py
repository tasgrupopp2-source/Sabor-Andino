from django.contrib import admin
from .models import PurchaseOrder, PurchaseOrderDetail, Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("nombre", "cuit", "activo")
    search_fields = ("nombre", "cuit")


class PurchaseOrderDetailInline(admin.TabularInline):
    model = PurchaseOrderDetail
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "supplier", "estado", "creado", "recibido")
    list_filter = ("estado",)
    inlines = (PurchaseOrderDetailInline,)

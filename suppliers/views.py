from django.contrib import messages
from django.db import transaction
from django.db.models import Count, F, Q
from django.utils.dateparse import parse_date
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin

from catalogo.models import Producto
from pedidos.models import MovimientoStock
from django.views.generic import ListView, DetailView, CreateView, UpdateView

from .forms import PurchaseOrderDetailFormSet, PurchaseOrderForm, SupplierForm
from .models import PurchaseOrder, PurchaseOrderDetail, Supplier


class SupplierListView(LoginRequiredMixin, ListView):
    model = Supplier
    template_name = "suppliers/supplier_list.html"
    paginate_by = 5

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()[:100]
        if q:
            qs = qs.filter(Q(nombre__icontains=q) | Q(cuit__icontains=q))
        estado = self.request.GET.get("estado")
        if estado in ("activo", "inactivo"):
            qs = qs.filter(activo=estado == "activo")
        return qs

    def get_paginate_by(self, queryset):
        size = self.request.GET.get("size", "5")
        return int(size) if size in ("5", "10", "15", "20") else 5

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["total_proveedores"] = Supplier.objects.count()
        ctx["proveedores_activos"] = Supplier.objects.filter(activo=True).count()
        ctx["proveedores_inactivos"] = Supplier.objects.filter(activo=False).count()
        return ctx


class SupplierDetailView(LoginRequiredMixin, DetailView):
    model = Supplier
    template_name = "suppliers/supplier_detail.html"


class SupplierCreateView(LoginRequiredMixin, CreateView):
    model = Supplier
    form_class = SupplierForm
    template_name = "suppliers/supplier_form.html"
    success_url = reverse_lazy("suppliers:list")

    def form_valid(self, form):
        form.instance.creado_por = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Proveedor creado.")
        return response


class SupplierUpdateView(LoginRequiredMixin, UpdateView):
    model = Supplier
    form_class = SupplierForm
    template_name = "suppliers/supplier_form.html"
    success_url = reverse_lazy("suppliers:list")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Proveedor actualizado.")
        return response


class PurchaseOrderListView(LoginRequiredMixin, ListView):
    model = PurchaseOrder
    template_name = "suppliers/purchase_order_list.html"
    paginate_by = 5

    def get_queryset(self):
        qs = super().get_queryset().select_related("supplier", "creado_por")
        q = self.request.GET.get("q", "").strip()[:100]
        if q:
            condition = Q(supplier__nombre__icontains=q)
            number = q.lstrip("#")
            if number.isascii() and number.isdigit() and len(number) <= 18:
                condition |= Q(pk=int(number))
            qs = qs.filter(condition)
        estado = self.request.GET.get("estado")
        if estado in PurchaseOrder.Estado.values:
            qs = qs.filter(estado=estado)
        for param, lookup in (("desde", "creado__date__gte"), ("hasta", "creado__date__lte")):
            try:
                value = parse_date(self.request.GET.get(param, ""))
            except ValueError:
                value = None
            if value:
                qs = qs.filter(**{lookup: value})
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = PurchaseOrder.objects.all()
        ctx["total_ordenes"] = qs.count()
        ctx["ordenes_pendientes"] = qs.filter(estado="pendiente").count()
        ctx["ordenes_completas"] = qs.filter(estado="recibida").count()
        return ctx


class PurchaseOrderCreateView(LoginRequiredMixin, CreateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = "suppliers/purchase_order_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["formset"] = kwargs.get("formset") or PurchaseOrderDetailFormSet(
            self.request.POST or None
        )
        return context

    def form_valid(self, form):
        formset = PurchaseOrderDetailFormSet(self.request.POST)
        if not formset.is_valid():
            return self.render_to_response(self.get_context_data(form=form, formset=formset))
        with transaction.atomic():
            form.instance.creado_por = self.request.user
            self.object = form.save()
            formset.instance = self.object
            formset.save()
        messages.success(self.request, f"Orden de compra #{self.object.pk} creada.")
        return redirect(self.object.get_absolute_url())


class PurchaseOrderDetailView(LoginRequiredMixin, DetailView):
    model = PurchaseOrder
    template_name = "suppliers/purchase_order_detail.html"

    def get_queryset(self):
        return super().get_queryset().select_related("supplier").prefetch_related("detalles__producto")


class PurchaseOrderReceiveView(LoginRequiredMixin, DetailView):
    model = PurchaseOrder
    http_method_names = ("post",)

    def post(self, request, *args, **kwargs):
        with transaction.atomic():
            order = PurchaseOrder.objects.select_for_update().get(pk=kwargs["pk"])
            if order.estado != PurchaseOrder.Estado.PENDIENTE:
                messages.error(request, "La orden ya fue procesada.")
                return redirect(order.get_absolute_url())
            for detail in order.detalles.select_related("producto"):
                producto = detail.producto.__class__.objects.select_for_update().get(
                    pk=detail.producto_id
                )
                Producto.objects.filter(pk=producto.pk).update(
                    stock=F("stock") + detail.cantidad
                )
                MovimientoStock.objects.create(
                    producto=producto,
                    tipo=MovimientoStock.Tipo.ENTRADA,
                    cantidad=detail.cantidad,
                    motivo=f"Orden de compra #{order.pk}",
                    registrado_por=request.user,
                )
            order.recibido_por = request.user
            order.estado = PurchaseOrder.Estado.RECIBIDA
            order.recibido = timezone.now()
            order._estado_anterior = PurchaseOrder.Estado.PENDIENTE
            order.save(update_fields=["estado", "recibido_por", "recibido"])
        messages.success(request, f"Orden de compra #{order.pk} recibida.")
        return redirect(order.get_absolute_url())

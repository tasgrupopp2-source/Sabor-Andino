from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, Q, F
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
)

from catalogo.models import Producto
from .forms import (
    ClienteForm,
    PedidoForm,
    DetallePedidoFormSet,
    CambiarEstadoForm,
    MovimientoStockForm,
)
from .models import Cliente, Pedido, MovimientoStock
from .services import CambioEstadoError, cambiar_estado_pedido


# ── Clientes ──

class ClienteListView(LoginRequiredMixin, ListView):
    model = Cliente
    template_name = "pedidos/cliente_lista.html"
    paginate_by = 15

    def _base_queryset(self):
        return Cliente.objects.select_related("viajante")

    def get_queryset(self):
        qs = self._base_queryset()
        usuario = self.request.user

        # Limita los clientes al viajante que inició sesión.
        if (
            getattr(usuario, "role", None) == "viajante"
            and not usuario.is_staff
            and not usuario.is_superuser
        ):
            qs = qs.filter(viajante=usuario)

        # Busca por nombre, apellido o documento.
        q = self.request.GET.get("q", "").strip()[:100]

        if q:
            qs = qs.filter(
                Q(nombre__icontains=q)
                | Q(apellido__icontains=q)
                | Q(documento__icontains=q)
            )

        # Filtra por estado.
        estado = self.request.GET.get("estado", "").strip()

        if estado == "activo":
            qs = qs.filter(activo=True)
        elif estado == "inactivo":
            qs = qs.filter(activo=False)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        base_qs = self._base_queryset()

        total = base_qs.count()
        activos = base_qs.filter(activo=True).count()
        inactivos = base_qs.filter(activo=False).count()
        asignados = base_qs.filter(viajante__isnull=False).count()
        con_email = base_qs.exclude(email="").count()

        viajantes_qs = list(
            base_qs.filter(viajante__isnull=False)
            .values("viajante__username")
            .annotate(total=Count("pk"))
            .order_by("-total", "viajante__username")[:5]
        )

        max_viajante = max(
            (item["total"] for item in viajantes_qs),
            default=1
        )

        ctx.update(
            total_clientes=total,
            clientes_activos=activos,
            clientes_inactivos=inactivos,
            clientes_asignados=asignados,
            clientes_con_email=con_email,
            actividad_chart=[
                {
                    "label": "Activos",
                    "total": activos,
                    "pct": round((activos / max(total, 1)) * 100),
                    "key": "ok"
                },
                {
                    "label": "Inactivos",
                    "total": inactivos,
                    "pct": round((inactivos / max(total, 1)) * 100),
                    "key": "off"
                },
            ],
            viajantes_chart=[
                {
                    "label": item["viajante__username"],
                    "total": item["total"],
                    "pct": round(
                        (item["total"] / max_viajante) * 100
                    ) if max_viajante else 0,
                }
                for item in viajantes_qs
            ],
        )

        return ctx


class ClienteDetailView(LoginRequiredMixin, DetailView):
    model = Cliente
    template_name = "pedidos/cliente_detalle.html"

    def get_queryset(self):
        return super().get_queryset().prefetch_related("pedidos")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["ultimos_pedidos"] = (
            self.object.pedidos.order_by("-creado")[:10]
        )
        return context


class ClienteCreateView(LoginRequiredMixin, CreateView):
    model = Cliente
    form_class = ClienteForm
    template_name = "pedidos/cliente_form.html"


class ClienteUpdateView(LoginRequiredMixin, UpdateView):
    model = Cliente
    form_class = ClienteForm
    template_name = "pedidos/cliente_form.html"


# ── Pedidos ──

class PedidoListView(LoginRequiredMixin, ListView):
    model = Pedido
    template_name = "pedidos/pedido_lista.html"
    paginate_by = 15

    def _base_queryset(self):
        return Pedido.objects.select_related("cliente", "creado_por")

    def get_queryset(self):
        qs = self._base_queryset()

        estado = self.request.GET.get("estado", "").strip()

        if estado in dict(Pedido.Estado.choices):
            qs = qs.filter(estado=estado)

        q = self.request.GET.get("q", "").strip()[:100]

        if q:
            qs = qs.filter(
                Q(cliente__nombre__icontains=q)
                | Q(cliente__apellido__icontains=q)
            )

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        base_qs = self._base_queryset().exclude(estado="cancelado")

        total = base_qs.count()
        pendientes = base_qs.filter(estado="pendiente").count()
        preparados = base_qs.filter(estado="preparado").count()
        entregados = base_qs.filter(estado="entregado").count()
        facturados = base_qs.filter(estado="facturado").count()

        estado_counts = {
            item["estado"]: item["total"]
            for item in self._base_queryset()
            .values("estado")
            .annotate(total=Count("pk"))
        }

        estado_chart = []

        for key, label in Pedido.Estado.choices:
            total_estado = estado_counts.get(key, 0)

            if total_estado:
                estado_chart.append(
                    {
                        "key": key,
                        "label": label,
                        "total": total_estado,
                        "pct": round(
                            (total_estado / max(sum(estado_counts.values()), 1)) * 100
                        ),
                    }
                )

        ctx.update(
            total_pedidos=total,
            pedidos_pendientes=pendientes,
            pedidos_preparados=preparados,
            pedidos_entregados=entregados,
            pedidos_facturados=facturados,
            estado_choices=Pedido.Estado.choices,
            estado_chart=estado_chart,
        )

        return ctx


class PedidoDetailView(LoginRequiredMixin, DetailView):
    model = Pedido
    template_name = "pedidos/pedido_detalle.html"

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related("cliente", "creado_por")
            .prefetch_related("detalles__producto")
        )


class PedidoCreateView(LoginRequiredMixin, CreateView):
    model = Pedido
    form_class = PedidoForm
    template_name = "pedidos/pedido_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        if self.request.POST:
            ctx["formset"] = DetallePedidoFormSet(self.request.POST)
        else:
            ctx["formset"] = DetallePedidoFormSet()

        return ctx

    def form_valid(self, form):
        ctx = self.get_context_data()
        formset = ctx["formset"]

        if not formset.is_valid():
            return self.form_invalid(form)

        with transaction.atomic():
            form.instance.creado_por = self.request.user
            self.object = form.save()

            formset.instance = self.object
            detalles = formset.save(commit=False)

            for detalle in detalles:
                detalle.precio_unitario = detalle.producto.precio
                detalle.save()

            for obj in formset.deleted_objects:
                obj.delete()

        messages.success(
            self.request,
            f"Pedido #{self.object.pk} creado."
        )

        return redirect(self.object.get_absolute_url())


class PedidoCambiarEstadoView(LoginRequiredMixin, UpdateView):
    http_method_names = ("post",)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["solo_post"] = True
        return context

    def get_queryset(self):
        return super().get_queryset()

    model = Pedido
    form_class = CambiarEstadoForm
    template_name = "pedidos/pedido_cambiar_estado.html"

    def form_valid(self, form):
        pedido = self.get_object()

        try:
            pedido = cambiar_estado_pedido(
                pedido,
                form.cleaned_data["estado"],
                self.request.user
            )

        except CambioEstadoError as exc:
            form.add_error("estado", str(exc))
            return self.form_invalid(form)

        messages.success(
            self.request,
            f"Pedido #{pedido.pk} → {pedido.get_estado_display()}."
        )

        return redirect(pedido.get_absolute_url())


# ── Stock ──

class StockAlertasView(LoginRequiredMixin, ListView):
    template_name = "pedidos/stock_alertas.html"
    paginate_by = 20

    def get_queryset(self):
        return Producto.objects.filter(
            activo=True,
            stock__lte=F("stock_minimo")
        ).select_related("categoria").order_by("stock")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["minimo"] = "stock mínimo por producto"
        return ctx


# ── Movimientos de Stock ──

class MovimientoStockListView(LoginRequiredMixin, ListView):
    model = MovimientoStock
    template_name = "pedidos/movimiento_lista.html"
    paginate_by = 20

    def get_queryset(self):
        # Recupera los movimientos con sus relaciones.
        qs = super().get_queryset().select_related(
            "producto",
            "registrado_por",
            "pedido"
        ).order_by("-fecha")

        # Obtiene el texto ingresado en el buscador.
        q = self.request.GET.get("q", "").strip()[:100]

        # Busca por nombre o código del producto.
        if q:
            qs = qs.filter(
                Q(producto__nombre__icontains=q)
                | Q(producto__codigo__icontains=q)
            )

        return qs

    def get_context_data(self, **kwargs):
        # Obtiene el contexto de la vista.
        ctx = super().get_context_data(**kwargs)

        # Calcula los totales generales.
        qs = MovimientoStock.objects.all()

        ctx["total_movimientos"] = qs.count()
        ctx["total_entradas"] = qs.filter(tipo="entrada").count()
        ctx["total_salidas"] = qs.filter(tipo="salida").count()

        return ctx


class MovimientoStockCreateView(LoginRequiredMixin, CreateView):
    model = MovimientoStock
    form_class = MovimientoStockForm
    template_name = "pedidos/movimiento_form.html"
    success_url = reverse_lazy("pedidos:movimientos")

    def form_valid(self, form):
        mov = form.save(commit=False)
        mov.registrado_por = self.request.user

        with transaction.atomic():
            prod = Producto.objects.select_for_update().get(
                pk=mov.producto_id
            )

            if mov.tipo == MovimientoStock.Tipo.ENTRADA:
                prod.stock = F("stock") + mov.cantidad

            elif mov.tipo == MovimientoStock.Tipo.SALIDA:
                if prod.stock < mov.cantidad:
                    form.add_error(
                        "cantidad",
                        "Stock insuficiente."
                    )
                    return self.form_invalid(form)

                prod.stock = F("stock") - mov.cantidad

            else:
                prod.stock = mov.cantidad

            prod.save(update_fields=["stock"])
            mov.save()

        messages.success(self.request, "Movimiento registrado.")

        return redirect(self.success_url)


# ── Inventario ──

class StockInventoryView(LoginRequiredMixin, ListView):
    model = Producto
    template_name = "stock/inventory.html"
    paginate_by = 10

    def get_queryset(self):
        qs = Producto.objects.filter(
            activo=True
        ).select_related("categoria")

        q = self.request.GET.get("q", "").strip()[:100]

        if q:
            qs = qs.filter(
                Q(nombre__icontains=q)
                | Q(codigo__icontains=q)
            )

        estado = self.request.GET.get("estado")

        if estado == "out":
            qs = qs.filter(stock=0)

        elif estado == "low":
            qs = qs.filter(
                stock__gt=0,
                stock__lte=F("stock_minimo")
            )

        elif estado == "ok":
            qs = qs.filter(
                stock__gt=F("stock_minimo")
            )

        return qs
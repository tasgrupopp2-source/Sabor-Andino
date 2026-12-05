
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Q, ProtectedError
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from .forms import ProductoForm, CategoriaForm
from .models import Producto, Categoria


class GuardadoSeguroMixin:
    # Evita errores de integridad y confirma el guardado.
    def form_valid(self, form):
        try:
            with transaction.atomic():
                response = super().form_valid(form)
        except IntegrityError:
            form.add_error(
                None,
                "No se pudo guardar: otro registro usa esos datos o cambió una relación. Revisá e intentá de nuevo.",
            )
            return self.form_invalid(form)

        messages.success(self.request, "Cambios guardados.")
        return response


class ProductoListView(LoginRequiredMixin, ListView):
    model = Producto
    template_name = "catalogo/lista.html"
    paginate_by = 12

    # Calcula estadísticas y datos para los gráficos del catálogo.
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        productos = Producto.objects.select_related("categoria")
        activos = productos.filter(activo=True)
        disponibles = activos.filter(stock__gt=F("stock_minimo"))
        bajo = activos.filter(stock__gt=0, stock__lte=F("stock_minimo"))
        sin_stock = activos.filter(stock=0)

        categorias_chart_qs = list(
            Categoria.objects.annotate(total=Count("producto"))
            .filter(total__gt=0).order_by("-total", "nombre")[:6]
        )
        max_cat = max((item.total for item in categorias_chart_qs), default=1)

        context.update(
            categorias=Categoria.objects.all(),
            total_productos=activos.count(),
            total_categorias=Categoria.objects.count(),
            productos_inactivos=productos.filter(activo=False).count(),
            stock_bajo=bajo.count(),
            stock_disponible=disponibles.count(),
            sin_stock=sin_stock.count(),
            categorias_chart=[
                {
                    "label": item.nombre,
                    "total": item.total,
                    "pct": round((item.total / max_cat) * 100) if max_cat else 0,
                }
                for item in categorias_chart_qs
            ],
            stock_chart=[
                {
                    "label": "Disponible",
                    "total": disponibles.count(),
                    "pct": round((disponibles.count() / max(activos.count(), 1)) * 100),
                    "key": "ok",
                },
                {
                    "label": "Stock bajo",
                    "total": bajo.count(),
                    "pct": round((bajo.count() / max(activos.count(), 1)) * 100),
                    "key": "low",
                },
                {
                    "label": "Sin stock",
                    "total": sin_stock.count(),
                    "pct": round((sin_stock.count() / max(activos.count(), 1)) * 100),
                    "key": "out",
                },
            ],
        )
        return context

    # Aplica búsqueda y filtros por categoría y estado.
    def get_queryset(self):
        qs = super().get_queryset().select_related("categoria")
        q = self.request.GET.get("q", "").strip()[:100]

        if q:
            qs = qs.filter(Q(nombre__icontains=q) | Q(codigo__icontains=q))

        categoria = self.request.GET.get("categoria", "").strip()
        if categoria.isdigit():
            qs = qs.filter(categoria_id=categoria)

        # HU-02: por defecto se muestran solo los productos activos.
        estado = self.request.GET.get("estado", "").strip()
        if estado == "inactivo":
            qs = qs.filter(activo=False)
        elif estado != "todos":
            qs = qs.filter(activo=True)

        return qs


class ProductoDetailView(LoginRequiredMixin, DetailView):
    model = Producto
    template_name = "catalogo/detalle.html"


class ProductoCreateView(LoginRequiredMixin, GuardadoSeguroMixin, CreateView):
    model = Producto
    form_class = ProductoForm
    template_name = "catalogo/formulario.html"

    # Asigna el usuario responsable de la creación.
    def form_valid(self, form):
        form.instance.creado_por = self.request.user
        form.instance.actualizado_por = self.request.user
        return super().form_valid(form)


class ProductoUpdateView(LoginRequiredMixin, GuardadoSeguroMixin, UpdateView):
    model = Producto
    form_class = ProductoForm
    template_name = "catalogo/formulario.html"

    # Registra quién realizó la última modificación.
    def form_valid(self, form):
        form.instance.actualizado_por = self.request.user
        return super().form_valid(form)


class ProductoDeleteView(LoginRequiredMixin, DeleteView):
    """HU-04: la baja es lógica. El producto queda inactivo y no se borra,
    así se conservan los pedidos y movimientos que lo usan."""

    model = Producto
    template_name = "catalogo/confirmar_baja.html"
    success_url = reverse_lazy("catalogo:lista")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            title="Dar de baja producto",
            panel="productos",
            texto_accion="Dar de baja",
            aviso="El producto deja de aparecer en el catálogo y en los pedidos nuevos, "
            "pero se conserva su historial. Se puede reactivar editándolo.",
            volver_url=self.object.get_absolute_url(),
        )
        return context

    def form_valid(self, form):
        self.object.activo = False
        self.object.actualizado_por = self.request.user
        self.object.save(update_fields=["activo", "actualizado_por", "actualizado"])
        messages.success(self.request, f"Producto «{self.object}» dado de baja.")
        return redirect(self.success_url)


class CategoriaListView(LoginRequiredMixin, ListView):
    model = Categoria
    template_name = "catalogo/categorias.html"
    paginate_by = 20


class CategoriaCreateView(LoginRequiredMixin, GuardadoSeguroMixin, CreateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = "catalogo/categoria_form.html"
    success_url = reverse_lazy("catalogo:categorias")


class CategoriaUpdateView(LoginRequiredMixin, GuardadoSeguroMixin, UpdateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = "catalogo/categoria_form.html"
    success_url = reverse_lazy("catalogo:categorias")


class CategoriaDeleteView(LoginRequiredMixin, DeleteView):
    model = Categoria
    template_name = "catalogo/confirmar_baja.html"
    success_url = reverse_lazy("catalogo:categorias")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            title="Eliminar categoría",
            panel="categorias",
            texto_accion="Eliminar",
            aviso="Solo se pueden eliminar las categorías que no tienen productos.",
            volver_url=reverse_lazy("catalogo:categorias"),
        )
        return context

    # Evita eliminar categorías que todavía tienen productos asociados.
    def form_valid(self, form):
        try:
            with transaction.atomic():
                response = super().form_valid(form)
        except ProtectedError:
            form.add_error(
                None,
                "No se puede eliminar una categoría con productos. Reasignalos primero.",
            )
            return self.form_invalid(form)

        messages.success(self.request, "Categoría eliminada.")
        return response

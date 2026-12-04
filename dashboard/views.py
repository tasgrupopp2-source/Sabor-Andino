from calendar import monthrange

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, F
from django.utils import timezone
from django.views.generic import TemplateView

from catalogo.models import Categoria, Producto
from pedidos.models import Cliente, MovimientoStock, Pedido
from cuentas.models import Usuario


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hoy = timezone.localdate()
        inicio = hoy.replace(day=1)
        fin = hoy.replace(day=monthrange(hoy.year, hoy.month)[1])
        alertas = Producto.objects.filter(
            activo=True, stock__lte=F("stock_minimo")
        ).select_related("categoria")
        context.update(
            total_productos=Producto.objects.filter(activo=True).count(),
            productos=Producto.objects.count(),
            categorias=Categoria.objects.count(),
            pedidos_mes=Pedido.objects.filter(creado__date__range=(inicio, fin)).count(),
            pedidos_count=Pedido.objects.exclude(estado=Pedido.Estado.CANCELADO).count(),
            stock_bajo=alertas.count(),
            clientes_activos=Cliente.objects.filter(activo=True).count(),
            clientes=Cliente.objects.count(),
            ultimos_movimientos=MovimientoStock.objects.select_related(
                "producto", "registrado_por", "pedido"
            ).order_by("-fecha")[:10],
            alertas_stock=alertas.order_by("stock")[:10],
            ultimos_pedidos=Pedido.objects.select_related("cliente").order_by("-creado")[:5],
            ultimos_productos=Producto.objects.select_related("categoria").order_by("-actualizado")[:5],
            pedidos_por_estado=Pedido.objects.values("estado").annotate(total=Count("pk")),
            pendientes=(
                Usuario.objects.filter(estado=Usuario.Estado.PENDIENTE).count()
                if self.request.user.is_superuser
                else None
            ),
        )
        return context

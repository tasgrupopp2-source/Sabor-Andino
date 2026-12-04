from calendar import month_abbr, monthrange

from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Count, F, Sum
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from catalogo.models import Producto, Categoria
from cuentas.models import Usuario
from pedidos.models import Cliente, Pedido


def splash(request):
    next_url = "/inicio/" if request.user.is_authenticated else "/cuentas/ingresar/"
    return render(request, "splash.html", {"splash_next": next_url})


@login_required
def home(request):
    hoy = timezone.localdate()
    inicio = hoy.replace(day=1)
    fin = hoy.replace(day=monthrange(hoy.year, hoy.month)[1])
    alertas = Producto.objects.filter(activo=True, stock__lte=F("stock_minimo"))
    total_stock = Producto.objects.filter(activo=True).aggregate(t=Sum("stock"))["t"] or 0

    categorias_stock = list(
        Categoria.objects.annotate(
            total=Sum("producto__stock"),
            cant=Count("producto"),
        )
        .filter(total__gt=0)
        .order_by("-total", "nombre")[:6]
    )
    max_stock_categoria = max((item.total or 0 for item in categorias_stock), default=1)
    categorias_chart = [
        {
            "label": item.nombre,
            "total": item.total or 0,
            "count": item.cant,
            "pct": round(((item.total or 0) / max_stock_categoria) * 100),
        }
        for item in categorias_stock
    ]

    pedidos_estado_qs = list(
        Pedido.objects.values("estado")
        .annotate(total=Count("pk"))
        .order_by("estado")
    )
    estados_map = dict(Pedido.Estado.choices)
    total_pedidos_chart = sum(item["total"] for item in pedidos_estado_qs) or 1
    pedidos_estado_chart = [
        {
            "key": item["estado"],
            "label": estados_map.get(item["estado"], item["estado"].title()),
            "total": item["total"],
            "pct": round((item["total"] / total_pedidos_chart) * 100),
        }
        for item in pedidos_estado_qs
    ]

    pedidos_mes_qs = list(
        Pedido.objects.filter(creado__date__range=(inicio, fin))
        .extra(select={"dia": "date(creado)"})
        .values("dia")
        .annotate(total=Count("pk"))
        .order_by("dia")
    )
    pedidos_por_dia = {str(item["dia"]): item["total"] for item in pedidos_mes_qs}
    dias_mostrar = []
    max_dia = 1
    for dia in (1, 7, 14, 21, fin.day):
        fecha = hoy.replace(day=dia)
        total = pedidos_por_dia.get(str(fecha), 0)
        max_dia = max(max_dia, total)
        dias_mostrar.append((fecha.strftime("%d/%m"), total))
    pedidos_mes_chart = [
        {"label": label, "total": total, "pct": round((total / max_dia) * 100) if max_dia else 0}
        for label, total in dias_mostrar
    ]

    context = {
        "productos": Producto.objects.count(),
        "categorias": Categoria.objects.count(),
        "clientes": Cliente.objects.count(),
        "pedidos_count": Pedido.objects.exclude(estado="cancelado").count(),
        "pendientes": (
            Usuario.objects.filter(estado="pendiente").count()
            if request.user.is_superuser
            else None
        ),
        "recientes": Producto.objects.select_related("categoria").order_by("-actualizado")[:5],
        "stock_bajo": alertas.count(),
        "total_productos": Producto.objects.filter(activo=True).count(),
        "total_stock": total_stock,
        "pedidos_mes": Pedido.objects.filter(creado__date__range=(inicio, fin)).count(),
        "clientes_activos": Cliente.objects.filter(activo=True).count(),
        "ultimos_pedidos": Pedido.objects.select_related("cliente").order_by("-creado")[:5],
        "ultimos_productos": Producto.objects.select_related("categoria").order_by("-actualizado")[:5],
        "productos_total": Producto.objects.filter(activo=True).count(),
        "clientes_total": Cliente.objects.filter(activo=True).count(),
        "pedidos_total": Pedido.objects.exclude(estado="cancelado").count(),
        "ultimos_movimientos": [],
        "alertas_stock": alertas.select_related("categoria").order_by("stock")[:8],
        "categorias_stock": categorias_stock,
        "categorias_chart": categorias_chart,
        "pedidos_estado_chart": pedidos_estado_chart,
        "pedidos_mes_chart": pedidos_mes_chart,
    }
    return render(request, "inicio/home.html", context)


def salud(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"estado": "no disponible"}, status=503)
    return JsonResponse({"estado": "ok"})

from django.db import transaction
from django.db.models import F

from catalogo.models import Producto

from .models import MovimientoStock, Pedido
from .validators import validar_cambio_estado, validar_stock_disponible


class CambioEstadoError(ValueError):
    """Error de dominio para una transición de pedido inválida."""


def cambiar_estado_pedido(pedido, nuevo_estado, usuario):
    """Cambia un pedido de forma atómica y aplica sus efectos de stock una vez."""
    with transaction.atomic():
        pedido = Pedido.objects.select_for_update().get(pk=pedido.pk)
        valido, mensaje = validar_cambio_estado(pedido, nuevo_estado, usuario)
        if not valido:
            raise CambioEstadoError(mensaje)

        detalles = list(pedido.detalles.select_related("producto"))
        if nuevo_estado == Pedido.Estado.PREPARADO:
            insuficientes = validar_stock_disponible(pedido)
            if insuficientes:
                nombres = ", ".join(producto.nombre for producto in insuficientes)
                raise CambioEstadoError(f"Stock insuficiente para: {nombres}.")
            for detalle in sorted(detalles, key=lambda item: item.producto_id):
                producto = Producto.objects.select_for_update().get(pk=detalle.producto_id)
                if producto.stock < detalle.cantidad:
                    raise CambioEstadoError(f"Stock insuficiente para {producto.nombre}.")
                updated = Producto.objects.filter(
                    pk=producto.pk, stock__gte=detalle.cantidad
                ).update(stock=F("stock") - detalle.cantidad)
                if not updated:
                    raise CambioEstadoError(f"Stock insuficiente para {producto.nombre}.")
                MovimientoStock.objects.create(
                    producto=producto,
                    tipo=MovimientoStock.Tipo.SALIDA,
                    cantidad=detalle.cantidad,
                    motivo=f"Pedido #{pedido.pk}",
                    pedido=pedido,
                    registrado_por=usuario,
                )
        estado_anterior = pedido.estado
        pedido.estado = nuevo_estado
        pedido._estado_anterior = estado_anterior
        pedido._usuario_cambio = usuario
        pedido.save(update_fields=["estado", "actualizado"])
        return pedido

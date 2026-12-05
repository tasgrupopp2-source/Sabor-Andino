from django.conf import settings
from django.core.validators import MinValueValidator

from django.db import models

from .validators import validar_cuit
from django.db.models.functions import Lower
from django.urls import reverse

from catalogo.models import Producto


class Cliente(models.Model):
    nombre = models.CharField(max_length=120)
    apellido = models.CharField(max_length=120)
    documento = models.CharField(
        "DNI / CUIT", max_length=20, unique=True, validators=[validar_cuit]
    )
    telefono = models.CharField("teléfono", max_length=30)
    email = models.EmailField("correo electrónico", blank=True)
    direccion = models.CharField("dirección", max_length=200, blank=True)
    viajante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clientes_asignados",
        limit_choices_to={"role": "viajante"},
    )
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["apellido", "nombre"]
        constraints = [
            models.UniqueConstraint(
                Lower("documento"), name="cliente_documento_unico"
            )
        ]

    def __str__(self):
        return f"{self.apellido}, {self.nombre}"

    def get_absolute_url(self):
        return reverse("pedidos:cliente_detalle", args=[self.pk])


class Pedido(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        PREPARADO = "preparado", "Preparado"
        CONTROLADO = "controlado", "Controlado"
        FACTURADO = "facturado", "Facturado"
        ENTREGADO = "entregado", "Entregado"
        CANCELADO = "cancelado", "Cancelado"

    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name="pedidos"
    )
    estado = models.CharField(
        max_length=16, choices=Estado.choices, default=Estado.PENDIENTE
    )
    observaciones = models.TextField(blank=True, max_length=2000)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pedidos_creados",
    )
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return f"Pedido #{self.pk} — {self.cliente}"

    def get_absolute_url(self):
        return reverse("pedidos:pedido_detalle", args=[self.pk])

    def calcular_total(self):
        """Calcula el total actual de los detalles del pedido."""
        total = sum((detalle.subtotal for detalle in self.detalles.all()), 0)
        self._total_calculado = total
        return total

    @property
    def total(self):
        return sum(d.subtotal for d in self.detalles.all())


class DetallePedido(models.Model):
    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name="detalles"
    )
    producto = models.ForeignKey(
        Producto, on_delete=models.PROTECT, related_name="detalles_pedido"
    )
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(
        max_digits=12, decimal_places=2, default=0
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gte=1),
                name="detalle_cantidad_positiva",
            ),
            # Clave compuesta del DER: un producto aparece una sola vez por pedido.
            models.UniqueConstraint(
                fields=["pedido", "producto"], name="detalle_producto_unico"
            ),
        ]

    def __str__(self):
        return f"{self.producto} x{self.cantidad}"

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario

    def save(self, *args, **kwargs):
        if self.producto_id and not self.precio_unitario:
            self.precio_unitario = self.producto.precio
        super().save(*args, **kwargs)
        self.pedido.calcular_total()


class HistorialEstadoPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="historial_estados")
    estado_anterior = models.CharField(max_length=16)
    estado_nuevo = models.CharField(max_length=16)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]


class MovimientoStock(models.Model):
    class Tipo(models.TextChoices):
        ENTRADA = "entrada", "Entrada"
        SALIDA = "salida", "Salida"
        AJUSTE = "ajuste", "Ajuste"

    producto = models.ForeignKey(
        Producto, on_delete=models.PROTECT, related_name="movimientos"
    )
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    cantidad = models.IntegerField()
    motivo = models.CharField(max_length=200)
    pedido = models.ForeignKey(
        Pedido, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="movimientos",
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.cantidad} — {self.producto}"

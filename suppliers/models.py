from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

from catalogo.models import Producto


class Supplier(models.Model):
    nombre = models.CharField("razón social", max_length=160)
    cuit = models.CharField("CUIT", max_length=20, unique=True)
    telefono = models.CharField("teléfono", max_length=30, blank=True)
    email = models.EmailField("correo electrónico", blank=True)
    direccion = models.CharField("dirección", max_length=200, blank=True)
    activo = models.BooleanField(default=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="proveedores_creados",
    )
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre", "pk"]

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse("suppliers:detail", args=[self.pk])


class PurchaseOrder(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        RECIBIDA = "recibida", "Recibida"
        CANCELADA = "cancelada", "Cancelada"

    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="ordenes_compra"
    )
    estado = models.CharField(
        max_length=12, choices=Estado.choices, default=Estado.PENDIENTE
    )
    observaciones = models.TextField(blank=True, max_length=2000)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ordenes_compra_creadas",
    )
    recibido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ordenes_compra_recibidas",
        null=True,
        blank=True,
    )
    creado = models.DateTimeField(auto_now_add=True)
    recibido = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return f"Orden de compra #{self.pk} — {self.supplier}"

    def get_absolute_url(self):
        return reverse("suppliers:purchase_detail", args=[self.pk])

    def calcular_total(self):
        total = sum((detail.subtotal for detail in self.detalles.all()), 0)
        self._total_calculado = total
        return total

    @property
    def total(self):
        return self.calcular_total()


class PurchaseOrderDetail(models.Model):
    order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name="detalles"
    )
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(
        max_digits=12, decimal_places=2, default=0
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gte=1),
                name="purchase_detail_cantidad_positiva",
            ),
            models.CheckConstraint(
                condition=models.Q(precio_unitario__gte=0),
                name="purchase_detail_precio_no_negativo",
            ),
        ]

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario

    def save(self, *args, **kwargs):
        if self.producto_id and not self.precio_unitario:
            self.precio_unitario = self.producto.precio
        super().save(*args, **kwargs)
        self.order.calcular_total()

    def __str__(self):
        return f"{self.producto} x{self.cantidad}"


# Spanish aliases make the model usable from a Spanish codebase without
# creating duplicate database tables.
Proveedor = Supplier
OrdenCompra = PurchaseOrder
DetalleOrdenCompra = PurchaseOrderDetail

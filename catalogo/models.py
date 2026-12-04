
from django.conf import settings
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse

from .validators import validar_precio_positivo, validar_stock_minimo


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField("descripción", blank=True, max_length=500)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "categoría"
        constraints = [
            models.UniqueConstraint(Lower("nombre"), name="categoria_nombre_sin_mayusculas")
        ]

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    codigo = models.CharField("código", max_length=30, unique=True)
    nombre = models.CharField(max_length=120)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, verbose_name="categoría")
    descripcion = models.TextField("descripción", blank=True, max_length=2000)
    precio = models.DecimalField(max_digits=12, decimal_places=2, validators=[validar_precio_positivo])
    stock = models.PositiveIntegerField(default=0)
    stock_minimo = models.PositiveIntegerField(
        "stock mínimo", default=0, blank=True, validators=[validar_stock_minimo]
    )
    activo = models.BooleanField(default=True)
    fecha_vencimiento = models.DateField("fecha de vencimiento", null=True, blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="productos_creados"
    )
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="productos_actualizados"
    )
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre", "pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(precio__gt=0), name="producto_precio_positivo"),
            models.UniqueConstraint(Lower("codigo"), name="producto_codigo_sin_mayusculas"),
        ]

    def __str__(self):
        return self.nombre

    # Alias para mantener compatibilidad con stock_actual.
    @property
    def stock_actual(self):
        return self.stock

    @stock_actual.setter
    def stock_actual(self, value):
        self.stock = value

    # Devuelve el estado del inventario según el stock disponible.
    @property
    def estado_stock(self):
        if self.stock == 0:
            return "out"
        if self.stock <= self.stock_minimo:
            return "low"
        return "ok"

    # Genera la URL del detalle del producto.
    def get_absolute_url(self):
        return reverse("catalogo:detalle", args=[self.pk])

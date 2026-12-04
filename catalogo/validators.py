
from decimal import Decimal

from django.core.exceptions import ValidationError


# Verifica que el precio sea estrictamente mayor que cero.
def validar_precio_positivo(value):
    if value is None or Decimal(str(value)) <= 0:
        raise ValidationError("El precio debe ser mayor que cero.")
    return value


# Verifica que el stock mínimo no sea negativo.
def validar_stock_minimo(value):
    if value is None or value < 0:
        raise ValidationError("El stock mínimo no puede ser negativo.")
    return value

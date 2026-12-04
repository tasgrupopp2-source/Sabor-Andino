
import re

from django.core.exceptions import ValidationError

# Prefijos habituales de CUIT argentinos.
PREFIJOS_CUIT = {"20", "23", "24", "27", "30", "33", "34"}

# Transiciones permitidas para los estados de pedidos.
TRANSICIONES = {
    "pendiente": {"preparado": ("deposito",)},
    "preparado": {"controlado": ("deposito",)},
    "controlado": {"facturado": ("administracion",)},
    "facturado": {"entregado": ("deposito",)},
}


def validar_cuit(value):
    """Valida DNI argentino o CUIT con dígito verificador."""
    documento = str(value or "").strip()

    # DNI: admite 7 u 8 dígitos, con puntos opcionales.
    dni = documento.replace(".", "")

    if dni.isdigit() and len(dni) in (7, 8):
        return value

    # CUIT: admite guiones o el número sin separadores.
    cuit = documento.replace("-", "").replace(" ", "")

    if not cuit.isdigit() or len(cuit) != 11:
        raise ValidationError(
            "Ingresá un DNI de 7 u 8 dígitos o un CUIT de 11 dígitos."
        )

    if cuit[:2] not in PREFIJOS_CUIT:
        raise ValidationError("El prefijo del CUIT no es válido.")

    # Comprueba el dígito verificador.
    pesos = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)
    suma = sum(
        int(digito) * peso
        for digito, peso in zip(cuit[:10], pesos)
    )
    resto = suma % 11
    verificador = 11 - resto

    if verificador == 11:
        verificador = 0
    elif verificador == 10:
        verificador = 9

    if int(cuit[-1]) != verificador:
        raise ValidationError("El dígito verificador del CUIT es incorrecto.")

    return value


def _roles_usuario(usuario):
    roles = set()

    if usuario is None or not getattr(usuario, "is_authenticated", False):
        return roles

    if getattr(usuario, "is_superuser", False) or getattr(usuario, "is_staff", False):
        roles.add("administracion")

    for attr in ("role", "rol"):
        value = getattr(usuario, attr, None)
        if value:
            roles.add(value)

    return roles


def validar_cambio_estado(pedido, nuevo_estado, usuario):
    if nuevo_estado == pedido.estado:
        return False, "El pedido ya se encuentra en ese estado."

    roles_permitidos = TRANSICIONES.get(pedido.estado, {}).get(nuevo_estado)

    if roles_permitidos is None:
        return False, "El pedido solo puede avanzar al siguiente estado permitido."

    if not _roles_usuario(usuario).intersection(roles_permitidos):
        return False, "No tenés permiso para realizar esta transición."

    return True, ""


def validar_stock_disponible(pedido):
    return [
        detalle.producto
        for detalle in pedido.detalles.select_related("producto")
        if detalle.producto.stock < detalle.cantidad
    ]

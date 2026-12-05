from django import template

from cuentas.permisos import puede as _puede

register = template.Library()


@register.filter
def puede(nombre_url, user):
    """Uso en plantillas: {% if 'catalogo:crear'|puede:user %} ... {% endif %}"""
    return _puede(user, nombre_url)


import logging

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.views.defaults import permission_denied
from django.utils import timezone

from .permisos import INICIO_POR_ROL, PERMISOS, puede


logger = logging.getLogger(__name__)


class RoleMiddleware:
    """Agrega request.user_role como acceso directo al rol del usuario."""

    # Inicializa el middleware.
    def __init__(self, get_response):
        self.get_response = get_response

    # Asigna el rol del usuario a la solicitud.
    def __call__(self, request):
        if hasattr(request, "user") and request.user.is_authenticated:
            request.user_role = getattr(request.user, "role", None)
        else:
            request.user_role = None

        return self.get_response(request)


class ActivityMiddleware:
    """Registra la última actividad del usuario autenticado."""

    # Inicializa el middleware.
    def __init__(self, get_response):
        self.get_response = get_response

    # Registra usuario, ruta y fecha de cada solicitud.
    def __call__(self, request):
        response = self.get_response(request)

        if hasattr(request, "user") and request.user.is_authenticated:
            logger.info(
                "Actividad usuario=%s ruta=%s fecha=%s",
                request.user.username,
                request.path,
                timezone.now(),
            )

        return response


class PermisosPorRolMiddleware:
    """Controla que cada rol entre solo a las pantallas que le corresponden."""

    PANEL = ("inicio:home", "inicio:dashboard")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        user = getattr(request, "user", None)
        match = getattr(request, "resolver_match", None)
        if not match or not user or not user.is_authenticated:
            return None
        nombre = match.view_name
        if nombre not in PERMISOS or puede(user, nombre):
            return None
        # Quien no ve el panel principal va a su pantalla de inicio.
        if nombre in self.PANEL:
            destino = INICIO_POR_ROL.get(getattr(user, "role", None))
            if destino:
                return redirect(destino)
        return permission_denied(request, PermissionDenied())


import logging

from django.utils import timezone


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

from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import LoginRequiredMixin


class RoleRequiredMixin:
    """Require one of the configured business roles, with a 403 response."""

    allowed_roles = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not self.has_role(request.user):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def has_role(self, user):
        return user.is_superuser or getattr(user, "role", None) in self.allowed_roles


class AuthenticatedRoleRequiredMixin(LoginRequiredMixin, RoleRequiredMixin):
    """Convenience base for views requiring authentication and a role."""

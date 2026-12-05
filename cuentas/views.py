from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView
from django.urls import reverse_lazy
from .forms import RegistroForm, AccesoForm, UserCreateForm, UserUpdateForm
from .mixins import RoleRequiredMixin
from .models import Usuario
from .services import resolver_solicitud


class UserAdminRoleMixin(LoginRequiredMixin, RoleRequiredMixin):
    allowed_roles = ("gerencia",)


class UserListView(UserAdminRoleMixin, ListView):
    model = Usuario
    template_name = "accounts/user_list.html"
    paginate_by = 15

    def get_queryset(self):
        qs = Usuario.objects.exclude(estado=Usuario.Estado.PENDIENTE).order_by(
            "-is_active", "role", "last_name", "username"
        )
        q = self.request.GET.get("q", "").strip()[:100]
        if q:
            qs = qs.filter(
                Q(username__icontains=q) | Q(first_name__icontains=q)
                | Q(last_name__icontains=q) | Q(email__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["pendientes"] = Usuario.objects.filter(estado=Usuario.Estado.PENDIENTE).count()
        return ctx


class UserFormMixin(UserAdminRoleMixin):
    model = Usuario
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("cuentas:user_list")

    def get_form_kwargs(self):
        # Pasa quién está editando: solo el administrador puede asignar Gerencia.
        kwargs = super().get_form_kwargs()
        kwargs["request_user"] = self.request.user
        return kwargs


class UserCreateView(UserFormMixin, CreateView):
    form_class = UserCreateForm

    def form_valid(self, form):
        form.instance.estado = Usuario.Estado.APROBADO
        form.instance.is_active = True
        response = super().form_valid(form)
        messages.success(self.request, f"Usuario «{self.object.username}» creado.")
        return response


class UserUpdateView(UserFormMixin, UpdateView):
    form_class = UserUpdateForm

    def get_queryset(self):
        qs = super().get_queryset()
        # Gerencia no puede modificar a un administrador del sistema.
        if not self.request.user.is_superuser:
            qs = qs.filter(is_superuser=False)
        return qs

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Usuario «{self.object.username}» actualizado.")
        return response


@login_required
@require_POST
def user_toggle(request, pk):
    """Da de baja (o vuelve a habilitar) a un usuario sin borrarlo."""
    if not (request.user.is_superuser or request.user.role == Usuario.Role.GERENCIA):
        raise PermissionDenied
    usuario = get_object_or_404(Usuario, pk=pk, estado=Usuario.Estado.APROBADO)
    if usuario == request.user or (usuario.is_superuser and not request.user.is_superuser):
        messages.error(request, "No podés dar de baja a ese usuario.")
        return redirect("cuentas:user_list")
    usuario.is_active = not usuario.is_active
    usuario.save(update_fields=["is_active"])
    messages.success(
        request,
        f"Usuario «{usuario.username}» {'habilitado' if usuario.is_active else 'dado de baja'}.",
    )
    return redirect("cuentas:user_list")


class AccesoView(LoginView):
    template_name = "cuentas/login.html"
    authentication_form = AccesoForm
    redirect_authenticated_user = True


def registro(request):
    if request.user.is_authenticated:
        return redirect("inicio:home")
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(
                None, "El usuario o correo ya fue registrado. Revisá los datos."
            )
        else:
            return redirect("cuentas:pendiente")
    return render(request, "cuentas/registro.html", {"form": form})


def pendiente(request):
    return render(request, "cuentas/pendiente.html")


@login_required
def solicitudes(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    return render(
        request,
        "cuentas/solicitudes.html",
        {
            "solicitudes": Usuario.objects.filter(estado="pendiente").order_by(
                "date_joined"
            )
        },
    )


@login_required
@require_POST
def resolver(request, pk):
    if not request.user.is_superuser:
        raise PermissionDenied
    get_object_or_404(Usuario, pk=pk)
    accion = request.POST.get("accion")
    if accion not in ("aprobar", "rechazar"):
        raise PermissionDenied
    with transaction.atomic():
        changed = resolver_solicitud(
            usuario_id=pk, aprobar=accion == "aprobar", administrador=request.user
        )
    messages.success(
        request,
        "Solicitud resuelta." if changed else "La solicitud ya había sido resuelta.",
    )
    return redirect("cuentas:solicitudes")

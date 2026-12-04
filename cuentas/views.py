from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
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


class UserCreateView(UserAdminRoleMixin, CreateView):
    model = Usuario
    form_class = UserCreateForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("cuentas:user_list")

    def form_valid(self, form):
        form.instance.estado = Usuario.Estado.APROBADO
        form.instance.is_active = True
        response = super().form_valid(form)
        messages.success(self.request, "Usuario creado.")
        return response


class UserUpdateView(UserAdminRoleMixin, UpdateView):
    model = Usuario
    form_class = UserUpdateForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("cuentas:user_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Usuario actualizado.")
        return response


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
    changed = resolver_solicitud(
        usuario_id=pk, aprobar=accion == "aprobar", administrador=request.user
    )
    messages.success(
        request,
        "Solicitud resuelta." if changed else "La solicitud ya había sido resuelta.",
    )
    return redirect("cuentas:solicitudes")

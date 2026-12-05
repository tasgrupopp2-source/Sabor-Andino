from django import forms
from django.forms import inlineformset_factory

from catalogo.models import Producto
from .models import Cliente, Pedido, DetallePedido, MovimientoStock
from cuentas.models import Usuario


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = (
            "nombre", "apellido", "documento", "telefono", "email", "direccion",
            "viajante", "activo",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["viajante"].queryset = Usuario.objects.filter(
            role=Usuario.Role.VIAJANTE, is_active=True
        ).order_by("last_name", "first_name", "username")

        # HU-07: el teléfono es obligatorio para poder contactar al cliente.
        self.fields["telefono"].required = True
        # Administración tiene que elegir el viajante (al viajante se le asigna solo).
        self.fields["viajante"].required = True

    def clean_documento(self):
        doc = self.cleaned_data["documento"].strip()
        if (
            Cliente.objects.filter(documento__iexact=doc)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("Ya existe un cliente con ese documento.")
        return doc


class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ("cliente", "observaciones")
        widgets = {"observaciones": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cliente"].queryset = Cliente.objects.filter(activo=True).order_by(
            "apellido", "nombre"
        )


class ProductoSelect(forms.Select):
    """Select de productos que lleva el precio y el stock de cada opción,
    para mostrarlos en pantalla mientras se arma el pedido."""

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        instance = getattr(value, "instance", None)
        if instance is not None:
            option["attrs"]["data-precio"] = str(instance.precio)
            option["attrs"]["data-stock"] = str(instance.stock)
        return option


class ProductoChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.nombre} (stock: {obj.stock})"


class DetallePedidoForm(forms.ModelForm):
    producto = ProductoChoiceField(
        queryset=Producto.objects.none(), widget=ProductoSelect, label="Producto"
    )

    class Meta:
        model = DetallePedido
        fields = ("producto", "cantidad")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["producto"].queryset = Producto.objects.filter(activo=True).order_by(
            "nombre"
        )
        self.fields["cantidad"].widget.attrs.update(min=1)

    def clean_cantidad(self):
        """HU-09: no se puede pedir más de lo que hay en stock."""
        cantidad = self.cleaned_data.get("cantidad")
        if cantidad is not None and cantidad < 1:
            raise forms.ValidationError("La cantidad debe ser al menos 1.")
        producto = self.cleaned_data.get("producto")
        if producto is not None and cantidad is not None and cantidad > producto.stock:
            raise forms.ValidationError(
                f"Solo hay {producto.stock} unidades de {producto.nombre} en stock."
            )
        return cantidad


class BaseDetallePedidoFormSet(forms.BaseInlineFormSet):
    def clean(self):
        """Controla que cada producto esté una sola vez y que no supere el stock."""
        if any(self.errors):
            return
        pedido = {}
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get("DELETE"):
                continue
            producto = form.cleaned_data.get("producto")
            cantidad = form.cleaned_data.get("cantidad") or 0
            if producto:
                if producto in pedido:
                    raise forms.ValidationError(
                        f"{producto.nombre} está cargado dos veces. Dejalo en una sola línea y sumá la cantidad."
                    )
                pedido[producto] = cantidad
        super().clean()
        for producto, total in pedido.items():
            if total > producto.stock:
                raise forms.ValidationError(
                    f"Pediste {total} de {producto.nombre} y hay {producto.stock} en stock."
                )


DetallePedidoFormSet = inlineformset_factory(
    Pedido,
    DetallePedido,
    form=DetallePedidoForm,
    formset=BaseDetallePedidoFormSet,
    extra=0,
    can_delete=True,
    min_num=1,
    validate_min=True,
)


class CambiarEstadoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ("estado",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            siguiente = {
                Pedido.Estado.PENDIENTE: Pedido.Estado.PREPARADO,
                Pedido.Estado.PREPARADO: Pedido.Estado.CONTROLADO,
                Pedido.Estado.CONTROLADO: Pedido.Estado.FACTURADO,
                Pedido.Estado.FACTURADO: Pedido.Estado.ENTREGADO,
            }.get(self.instance.estado)
            self.fields["estado"].choices = (
                [(siguiente, dict(Pedido.Estado.choices)[siguiente])]
                if siguiente else []
            )


class MovimientoStockForm(forms.ModelForm):
    class Meta:
        model = MovimientoStock
        fields = ("producto", "tipo", "cantidad", "motivo")

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get("cantidad")
        if cantidad is not None and cantidad <= 0:
            raise forms.ValidationError("La cantidad debe ser mayor a cero.")
        return cantidad

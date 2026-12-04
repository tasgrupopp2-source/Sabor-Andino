from django import forms
from django.forms import inlineformset_factory

from catalogo.models import Producto
from .models import PurchaseOrder, PurchaseOrderDetail, Supplier


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ("nombre", "cuit", "telefono", "email", "direccion", "activo")

    def clean_cuit(self):
        return self.cleaned_data["cuit"].strip()


class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ("supplier", "observaciones")
        widgets = {"observaciones": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["supplier"].queryset = Supplier.objects.filter(activo=True)


class PurchaseOrderDetailForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrderDetail
        fields = ("producto", "cantidad", "precio_unitario")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["producto"].queryset = Producto.objects.filter(activo=True)


PurchaseOrderDetailFormSet = inlineformset_factory(
    PurchaseOrder,
    PurchaseOrderDetail,
    form=PurchaseOrderDetailForm,
    extra=3,
    min_num=1,
    validate_min=True,
    can_delete=True,
)

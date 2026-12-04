from django.conf import settings
from django.db import migrations, models
import django.core.validators
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [("catalogo", "0003_producto_stock_minimo_activo_fecha_vencimiento_categoria_descripcion"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="Supplier",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=160, verbose_name="razón social")),
                ("cuit", models.CharField(max_length=20, unique=True, verbose_name="CUIT")),
                ("telefono", models.CharField(blank=True, max_length=30, verbose_name="teléfono")),
                ("email", models.EmailField(blank=True, max_length=254, verbose_name="correo electrónico")),
                ("direccion", models.CharField(blank=True, max_length=200, verbose_name="dirección")),
                ("activo", models.BooleanField(default=True)),
                ("creado", models.DateTimeField(auto_now_add=True)),
                ("actualizado", models.DateTimeField(auto_now=True)),
                ("creado_por", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="proveedores_creados", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["nombre", "pk"]},
        ),
        migrations.CreateModel(
            name="PurchaseOrder",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("estado", models.CharField(choices=[("pendiente", "Pendiente"), ("recibida", "Recibida"), ("cancelada", "Cancelada")], default="pendiente", max_length=12)),
                ("observaciones", models.TextField(blank=True, max_length=2000)),
                ("recibido", models.DateTimeField(blank=True, null=True)),
                ("creado", models.DateTimeField(auto_now_add=True)),
                ("creado_por", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ordenes_compra_creadas", to=settings.AUTH_USER_MODEL)),
                ("recibido_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="ordenes_compra_recibidas", to=settings.AUTH_USER_MODEL)),
                ("supplier", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ordenes_compra", to="suppliers.supplier")),
            ],
            options={"ordering": ["-creado"]},
        ),
        migrations.CreateModel(
            name="PurchaseOrderDetail",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("cantidad", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
                ("precio_unitario", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="detalles", to="suppliers.purchaseorder")),
                ("producto", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="catalogo.producto")),
            ],
            options={"constraints": [models.CheckConstraint(condition=models.Q(cantidad__gte=1), name="purchase_detail_cantidad_positiva"), models.CheckConstraint(condition=models.Q(precio_unitario__gte=0), name="purchase_detail_precio_no_negativo")]},
        ),
    ]

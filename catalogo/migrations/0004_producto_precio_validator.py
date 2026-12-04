from django.db import migrations, models

from catalogo.validators import validar_precio_positivo


class Migration(migrations.Migration):
    dependencies = [("catalogo", "0003_producto_stock_minimo_activo_fecha_vencimiento_categoria_descripcion")]

    operations = [
        migrations.AlterField(
            model_name="producto",
            name="precio",
            field=models.DecimalField(
                decimal_places=2,
                max_digits=12,
                validators=[validar_precio_positivo],
            ),
        ),
    ]

from django.db import migrations, models

from pedidos.validators import validar_cuit


class Migration(migrations.Migration):
    dependencies = [("pedidos", "0003_detalle_precio_default")]

    operations = [
        migrations.AlterField(
            model_name="cliente",
            name="documento",
            field=models.CharField(
                max_length=20,
                unique=True,
                validators=[validar_cuit],
                verbose_name="DNI / CUIT",
            ),
        ),
    ]

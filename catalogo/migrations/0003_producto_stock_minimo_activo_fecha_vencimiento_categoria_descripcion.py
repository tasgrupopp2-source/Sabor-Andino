from django.db import migrations, models

from catalogo.validators import validar_precio_positivo, validar_stock_minimo


class Migration(migrations.Migration):
    dependencies = [("catalogo", "0002_initial")]

    operations = [
        migrations.AddField(
            model_name="categoria",
            name="descripcion",
            field=models.TextField(blank=True, max_length=500, verbose_name="descripción"),
        ),
        migrations.AddField(
            model_name="producto",
            name="stock_minimo",
            field=models.PositiveIntegerField(
                default=0,
                validators=[validar_stock_minimo],
                verbose_name="stock mínimo",
            ),
        ),
        migrations.AddField(
            model_name="producto",
            name="activo",
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name="producto",
            name="fecha_vencimiento",
            field=models.DateField(blank=True, null=True, verbose_name="fecha de vencimiento"),
        ),
        migrations.RemoveConstraint(
            model_name="producto", name="producto_precio_no_negativo"
        ),
        migrations.AddConstraint(
            model_name="producto",
            constraint=models.CheckConstraint(
                condition=models.Q(precio__gt=0), name="producto_precio_positivo"
            ),
        ),
    ]

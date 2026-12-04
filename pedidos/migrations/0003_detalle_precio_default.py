from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("pedidos", "0002_cliente_viajante_pedido_estados_historial")]

    operations = [
        migrations.AlterField(
            model_name="detallepedido",
            name="precio_unitario",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
    ]

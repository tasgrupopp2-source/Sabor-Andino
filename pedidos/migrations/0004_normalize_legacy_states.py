from django.db import migrations


def normalize_states(apps, schema_editor):
    Pedido = apps.get_model("pedidos", "Pedido")
    Pedido.objects.filter(estado="en_preparacion").update(estado="preparado")
    Pedido.objects.filter(estado="listo").update(estado="controlado")


class Migration(migrations.Migration):
    dependencies = [("pedidos", "0003_detalle_precio_default")]
    operations = [migrations.RunPython(normalize_states, migrations.RunPython.noop)]

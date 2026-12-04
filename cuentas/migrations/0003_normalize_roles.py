from django.db import migrations


def normalize_roles(apps, schema_editor):
    Usuario = apps.get_model("cuentas", "Usuario")
    Usuario.objects.filter(is_superuser=True).update(role="gerencia")


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0002_usuario_role")]
    operations = [migrations.RunPython(normalize_roles, migrations.RunPython.noop)]

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="usuario",
            name="role",
            field=models.CharField(
                choices=[
                    ("viajante", "Viajante"),
                    ("administracion", "Administración"),
                    ("deposito", "Depósito"),
                    ("gerencia", "Gerencia"),
                ],
                default="administracion",
                max_length=20,
                verbose_name="rol",
            ),
        ),
    ]

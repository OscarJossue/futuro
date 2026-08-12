from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="EmailLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("recipient", models.EmailField(max_length=254, verbose_name="Destinatario")),
                ("subject", models.CharField(max_length=255, verbose_name="Asunto")),
                ("status", models.CharField(choices=[("sent","Enviado"),("failed","Falló")], max_length=20, verbose_name="Estado")),
                ("error", models.TextField(blank=True, verbose_name="Error")),
                ("reference", models.CharField(blank=True, max_length=120, verbose_name="Referencia")),
            ],
            options={"verbose_name":"registro de correo","verbose_name_plural":"registros de correo","ordering":["-created_at"]},
        ),
    ]

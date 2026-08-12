from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Client",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("first_name", models.CharField(max_length=100, verbose_name="Nombres")),
                ("last_name", models.CharField(max_length=100, verbose_name="Apellidos")),
                ("identification", models.CharField(db_index=True, max_length=30, unique=True, verbose_name="Cédula o identificación")),
                ("email", models.EmailField(max_length=254, verbose_name="Correo electrónico")),
                ("phone", models.CharField(max_length=40, verbose_name="Teléfono")),
                ("address", models.CharField(max_length=255, verbose_name="Dirección domiciliaria")),
                ("city", models.CharField(blank=True, max_length=100, verbose_name="Ciudad")),
                ("province", models.CharField(blank=True, max_length=100, verbose_name="Provincia")),
                ("reference", models.CharField(blank=True, max_length=255, verbose_name="Referencia de ubicación")),
                ("notes", models.TextField(blank=True, verbose_name="Notas internas")),
            ],
            options={"verbose_name": "cliente", "verbose_name_plural": "clientes", "ordering": ["first_name", "last_name"]},
        ),
    ]

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [("contracts", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="Technician",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=180, verbose_name="Nombre")),
                ("email", models.EmailField(max_length=254, verbose_name="Correo electrónico")),
                ("phone", models.CharField(blank=True, max_length=40, verbose_name="Teléfono")),
                ("active", models.BooleanField(default=True, verbose_name="Activo")),
                ("notes", models.TextField(blank=True, verbose_name="Notas")),
            ],
            options={"verbose_name":"técnico","verbose_name_plural":"técnicos","ordering":["name"]},
        ),
        migrations.CreateModel(
            name="Installation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("number", models.CharField(blank=True, max_length=30, unique=True, verbose_name="Número")),
                ("scheduled_date", models.DateField(verbose_name="Fecha programada")),
                ("scheduled_time", models.TimeField(verbose_name="Hora programada")),
                ("status", models.CharField(choices=[("pending","Pendiente"),("assigned","Asignada"),("on_way","En camino"),("in_progress","En instalación"),("completed","Completada"),("cancelled","Cancelada")], default="assigned", max_length=20, verbose_name="Estado")),
                ("notes", models.TextField(blank=True, verbose_name="Indicaciones para el técnico")),
                ("completion_notes", models.TextField(blank=True, verbose_name="Notas de finalización")),
                ("assigned_at", models.DateTimeField(blank=True, null=True)),
                ("reminder_sent_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("contract", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="installation", to="contracts.contract", verbose_name="Contrato")),
                ("technician", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="installations", to="installations.technician", verbose_name="Técnico")),
            ],
            options={"verbose_name":"instalación","verbose_name_plural":"instalaciones","ordering":["scheduled_date","scheduled_time","-created_at"]},
        ),
    ]

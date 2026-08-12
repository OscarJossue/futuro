import decimal
import uuid
import apps.contracts.models
import apps.contracts.storage
from django.db import migrations, models
import django.db.models.deletion
import django.core.validators
import django.utils.timezone


class Migration(migrations.Migration):
    initial = True
    dependencies = [("clients", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="Contract",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("number", models.CharField(blank=True, max_length=30, unique=True, verbose_name="Número")),
                ("status", models.CharField(choices=[("draft","Borrador"),("ready","Listo para enviar"),("sent","Enviado"),("viewed","Visto"),("signed","Firmado"),("declined","Rechazado"),("cancelled","Cancelado")], default="draft", max_length=20, verbose_name="Estado")),
                ("revision", models.PositiveIntegerField(default=1, verbose_name="Revisión")),
                ("customer_type", models.CharField(choices=[("home","Hogar"),("business","Negocio")], default="home", max_length=20, verbose_name="Tipo de servicio")),
                ("installation_address", models.CharField(max_length=255, verbose_name="Dirección de instalación")),
                ("location_reference", models.CharField(blank=True, max_length=255, verbose_name="Referencia de ubicación")),
                ("plan_name", models.CharField(max_length=120, verbose_name="Plan contratado")),
                ("speed", models.CharField(help_text="Ej.: 500 Mbps", max_length=80, verbose_name="Velocidad")),
                ("monthly_fee", models.DecimalField(decimal_places=2, max_digits=10, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0"))], verbose_name="Mensualidad")),
                ("installation_fee", models.DecimalField(decimal_places=2, default=0, max_digits=10, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0"))], verbose_name="Costo de instalación")),
                ("equipment_description", models.CharField(blank=True, max_length=255, verbose_name="Equipos entregados")),
                ("equipment_type", models.CharField(choices=[("loan","Comodato / préstamo"),("sale","Venta"),("customer","Equipo del cliente"),("none","Sin equipo")], default="loan", max_length=20, verbose_name="Modalidad del equipo")),
                ("estimated_installation_date", models.DateField(blank=True, null=True, verbose_name="Fecha estimada de instalación")),
                ("commercial_notes", models.TextField(blank=True, verbose_name="Observaciones comerciales")),
                ("issue_date", models.DateField(default=django.utils.timezone.localdate, verbose_name="Fecha del contrato")),
                ("valid_until", models.DateField(blank=True, null=True, verbose_name="Válido hasta")),
                ("terms_and_conditions", models.TextField(verbose_name="Términos y condiciones")),
                ("public_token", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("link_sent_at", models.DateTimeField(blank=True, null=True)),
                ("viewed_at", models.DateTimeField(blank=True, null=True)),
                ("link_used_at", models.DateTimeField(blank=True, null=True)),
                ("send_count", models.PositiveIntegerField(default=0)),
                ("identity_front", models.ImageField(blank=True, storage=apps.contracts.storage.private_storage, upload_to=apps.contracts.models.private_document_path, validators=[django.core.validators.FileExtensionValidator(["jpg","jpeg","png","webp"])], verbose_name="Cédula frontal")),
                ("identity_back", models.ImageField(blank=True, storage=apps.contracts.storage.private_storage, upload_to=apps.contracts.models.private_document_path, validators=[django.core.validators.FileExtensionValidator(["jpg","jpeg","png","webp"])], verbose_name="Cédula posterior")),
                ("chest_photo", models.ImageField(blank=True, storage=apps.contracts.storage.private_storage, upload_to=apps.contracts.models.private_document_path, validators=[django.core.validators.FileExtensionValidator(["jpg","jpeg","png","webp"])], verbose_name="Fotografía a la altura del pecho")),
                ("documents_uploaded_at", models.DateTimeField(blank=True, null=True)),
                ("signed_name", models.CharField(blank=True, max_length=180, verbose_name="Nombre del firmante")),
                ("signature_data", models.TextField(blank=True, verbose_name="Firma")),
                ("signed_ip", models.GenericIPAddressField(blank=True, null=True)),
                ("signed_user_agent", models.TextField(blank=True)),
                ("signed_at", models.DateTimeField(blank=True, null=True)),
                ("electronic_consent_at", models.DateTimeField(blank=True, null=True)),
                ("privacy_consent_at", models.DateTimeField(blank=True, null=True)),
                ("decline_reason", models.TextField(blank=True, verbose_name="Motivo de rechazo")),
                ("integrity_hash", models.CharField(blank=True, editable=False, max_length=64)),
                ("client_name_snapshot", models.CharField(blank=True, max_length=180)),
                ("client_email_snapshot", models.EmailField(blank=True, max_length=254)),
                ("client_identification_snapshot", models.CharField(blank=True, max_length=40)),
                ("client_phone_snapshot", models.CharField(blank=True, max_length=40)),
                ("client_address_snapshot", models.CharField(blank=True, max_length=500)),
                ("company_name_snapshot", models.CharField(blank=True, max_length=180)),
                ("company_legal_name_snapshot", models.CharField(blank=True, max_length=180)),
                ("company_ruc_snapshot", models.CharField(blank=True, max_length=30)),
                ("company_address_snapshot", models.CharField(blank=True, max_length=500)),
                ("terms_snapshot", models.TextField(blank=True)),
                ("client", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="contracts", to="clients.client", verbose_name="Cliente")),
            ],
            options={"verbose_name":"contrato","verbose_name_plural":"contratos","ordering":["-created_at"]},
        ),
    ]

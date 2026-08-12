from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="CompanyProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company_name", models.CharField(default="Navegare D Tech", max_length=180, verbose_name="Nombre comercial")),
                ("legal_name", models.CharField(blank=True, max_length=180, verbose_name="Razón social")),
                ("logo", models.ImageField(blank=True, upload_to="empresa/", verbose_name="Logo")),
                ("ruc", models.CharField(blank=True, max_length=30, verbose_name="RUC")),
                ("address", models.CharField(blank=True, max_length=255, verbose_name="Dirección")),
                ("city", models.CharField(blank=True, default="Quito", max_length=100, verbose_name="Ciudad")),
                ("province", models.CharField(blank=True, default="Pichincha", max_length=100, verbose_name="Provincia")),
                ("phone", models.CharField(blank=True, max_length=40, verbose_name="Teléfono")),
                ("public_email", models.EmailField(blank=True, max_length=254, verbose_name="Correo público")),
                ("notification_email", models.EmailField(blank=True, max_length=254, verbose_name="Correo para alertas internas")),
                ("website", models.URLField(blank=True, verbose_name="Sitio web")),
                ("contract_prefix", models.CharField(default="NAV", max_length=10, verbose_name="Prefijo de contratos")),
                ("installation_prefix", models.CharField(default="INS", max_length=10, verbose_name="Prefijo de instalaciones")),
                ("default_contract_terms", models.TextField(blank=True, default="El cliente declara que la información entregada es correcta y autoriza la instalación del servicio de internet en la dirección indicada. La velocidad contratada se entrega de acuerdo con la disponibilidad técnica, cobertura y condiciones de la red. Los equipos entregados en comodato o préstamo continúan siendo propiedad del proveedor cuando así se indique en el contrato. El cliente se compromete a mantener sus datos de contacto actualizados y a cumplir las condiciones comerciales y técnicas acordadas.", verbose_name="Términos predeterminados del servicio")),
            ],
            options={"verbose_name": "empresa", "verbose_name_plural": "empresa"},
        ),
        migrations.CreateModel(
            name="EmailConfiguration",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("host", models.CharField(blank=True, max_length=180, verbose_name="Servidor SMTP")),
                ("port", models.PositiveIntegerField(default=587, verbose_name="Puerto")),
                ("username", models.CharField(blank=True, max_length=180, verbose_name="Usuario")),
                ("password_encrypted", models.TextField(blank=True, db_column="password_encrypted")),
                ("use_tls", models.BooleanField(default=True, verbose_name="Usar TLS")),
                ("use_ssl", models.BooleanField(default=False, verbose_name="Usar SSL")),
                ("from_email", models.EmailField(blank=True, max_length=254, verbose_name="Correo remitente")),
                ("from_name", models.CharField(default="Navegare D Tech", max_length=180, verbose_name="Nombre remitente")),
                ("reply_to", models.EmailField(blank=True, max_length=254, verbose_name="Responder a")),
                ("is_enabled", models.BooleanField(default=False, verbose_name="Habilitar correo")),
            ],
            options={"verbose_name": "configuración de correo", "verbose_name_plural": "configuración de correo"},
        ),
    ]

from django.db import models
from apps.common.models import TimeStampedModel
from .crypto import decrypt_secret, encrypt_secret


class SingletonModel(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        return super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class CompanyProfile(SingletonModel, TimeStampedModel):
    company_name = models.CharField("Nombre comercial", max_length=180, default="Navegare D Tech")
    legal_name = models.CharField("Razón social", max_length=180, blank=True)
    logo = models.ImageField("Logo", upload_to="empresa/", blank=True)
    ruc = models.CharField("RUC", max_length=30, blank=True)
    address = models.CharField("Dirección", max_length=255, blank=True)
    city = models.CharField("Ciudad", max_length=100, default="Quito", blank=True)
    province = models.CharField("Provincia", max_length=100, default="Pichincha", blank=True)
    phone = models.CharField("Teléfono", max_length=40, blank=True)
    public_email = models.EmailField("Correo público", blank=True)
    notification_email = models.EmailField("Correo para alertas internas", blank=True)
    website = models.URLField("Sitio web", blank=True)
    contract_prefix = models.CharField("Prefijo de contratos", max_length=10, default="NAV")
    installation_prefix = models.CharField("Prefijo de instalaciones", max_length=10, default="INS")
    default_contract_terms = models.TextField(
        "Términos predeterminados del servicio",
        blank=True,
        default=(
            "El cliente declara que la información entregada es correcta y autoriza la instalación del servicio de internet en la dirección indicada. "
            "La velocidad contratada se entrega de acuerdo con la disponibilidad técnica, cobertura y condiciones de la red. "
            "Los equipos entregados en comodato o préstamo continúan siendo propiedad del proveedor cuando así se indique en el contrato. "
            "El cliente se compromete a mantener sus datos de contacto actualizados y a cumplir las condiciones comerciales y técnicas acordadas."
        ),
    )

    class Meta:
        verbose_name = "empresa"
        verbose_name_plural = "empresa"

    def __str__(self):
        return self.company_name


class EmailConfiguration(SingletonModel, TimeStampedModel):
    host = models.CharField("Servidor SMTP", max_length=180, blank=True)
    port = models.PositiveIntegerField("Puerto", default=587)
    username = models.CharField("Usuario", max_length=180, blank=True)
    password_encrypted = models.TextField(db_column="password_encrypted", blank=True)
    use_tls = models.BooleanField("Usar TLS", default=True)
    use_ssl = models.BooleanField("Usar SSL", default=False)
    from_email = models.EmailField("Correo remitente", blank=True)
    from_name = models.CharField("Nombre remitente", max_length=180, default="Navegare D Tech")
    reply_to = models.EmailField("Responder a", blank=True)
    is_enabled = models.BooleanField("Habilitar correo", default=False)

    def set_password(self, value: str):
        if value:
            self.password_encrypted = encrypt_secret(value, "smtp-password")

    def get_password(self) -> str:
        return decrypt_secret(self.password_encrypted, "smtp-password") if self.password_encrypted else ""

    @property
    def has_password(self):
        return bool(self.password_encrypted)

    class Meta:
        verbose_name = "configuración de correo"
        verbose_name_plural = "configuración de correo"

    def __str__(self):
        return self.from_name or "Correo SMTP"

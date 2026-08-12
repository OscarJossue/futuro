from django.db import models
from apps.common.models import TimeStampedModel


class Client(TimeStampedModel):
    first_name = models.CharField("Nombres", max_length=100)
    last_name = models.CharField("Apellidos", max_length=100)
    identification = models.CharField("Cédula o identificación", max_length=30, unique=True, db_index=True)
    email = models.EmailField("Correo electrónico")
    phone = models.CharField("Teléfono", max_length=40)
    address = models.CharField("Dirección domiciliaria", max_length=255)
    city = models.CharField("Ciudad", max_length=100, blank=True)
    province = models.CharField("Provincia", max_length=100, blank=True)
    reference = models.CharField("Referencia de ubicación", max_length=255, blank=True)
    notes = models.TextField("Notas internas", blank=True)

    class Meta:
        ordering = ["first_name", "last_name"]
        verbose_name = "cliente"
        verbose_name_plural = "clientes"

    @property
    def display_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def full_address(self):
        return ", ".join(v for v in [self.address, self.city, self.province] if v)

    @property
    def can_delete(self):
        return not self.contracts.exists()

    def __str__(self):
        return f"{self.display_name} — {self.identification}"

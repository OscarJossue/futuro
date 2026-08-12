from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel
from apps.common.numbering import next_document_number
from apps.company.models import CompanyProfile
from apps.contracts.models import Contract


class Technician(TimeStampedModel):
    name = models.CharField("Nombre", max_length=180)
    email = models.EmailField("Correo electrónico")
    phone = models.CharField("Teléfono", max_length=40, blank=True)
    active = models.BooleanField("Activo", default=True)
    notes = models.TextField("Notas", blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "técnico"
        verbose_name_plural = "técnicos"

    def __str__(self):
        return self.name


class Installation(TimeStampedModel):
    STATUS = [
        ("pending", "Pendiente"),
        ("assigned", "Asignada"),
        ("on_way", "En camino"),
        ("in_progress", "En instalación"),
        ("completed", "Completada"),
        ("cancelled", "Cancelada"),
    ]

    number = models.CharField("Número", max_length=30, unique=True, blank=True)
    contract = models.OneToOneField(Contract, on_delete=models.PROTECT, related_name="installation", verbose_name="Contrato")
    technician = models.ForeignKey(Technician, on_delete=models.PROTECT, related_name="installations", verbose_name="Técnico")
    scheduled_date = models.DateField("Fecha programada")
    scheduled_time = models.TimeField("Hora programada")
    status = models.CharField("Estado", max_length=20, choices=STATUS, default="assigned")
    notes = models.TextField("Indicaciones para el técnico", blank=True)
    completion_notes = models.TextField("Notas de finalización", blank=True)
    assigned_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["scheduled_date", "scheduled_time", "-created_at"]
        verbose_name = "instalación"
        verbose_name_plural = "instalaciones"

    def __str__(self):
        return f"{self.number} · {self.contract.display_client_name}"

    def clean(self):
        errors = {}
        if self.contract_id and self.contract.status != "signed":
            errors["contract"] = "Solo puedes programar instalaciones para contratos firmados."
        if self.scheduled_date and self.scheduled_date < timezone.localdate() and self.status not in {"completed", "cancelled"}:
            errors["scheduled_date"] = "La fecha programada no puede estar en el pasado."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self.number:
            company = CompanyProfile.load()
            self.number = next_document_number(label="installation", prefix=company.installation_prefix or "INS")
        if self.technician_id and not self.assigned_at:
            self.assigned_at = timezone.now()
        if self.status == "completed" and not self.completed_at:
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)

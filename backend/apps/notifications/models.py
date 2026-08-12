from django.db import models
from apps.common.models import TimeStampedModel


class EmailLog(TimeStampedModel):
    STATUS = [("sent", "Enviado"), ("failed", "Falló")]
    recipient = models.EmailField("Destinatario")
    subject = models.CharField("Asunto", max_length=255)
    status = models.CharField("Estado", max_length=20, choices=STATUS)
    error = models.TextField("Error", blank=True)
    reference = models.CharField("Referencia", max_length=120, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "registro de correo"
        verbose_name_plural = "registros de correo"

    def __str__(self):
        return f"{self.recipient} · {self.subject}"

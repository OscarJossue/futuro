from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.installations.models import Installation
from apps.installations.services import send_reminder_email


class Command(BaseCommand):
    help = "Envía recordatorios por correo a los técnicos para instalaciones programadas para el día siguiente."

    def handle(self, *args, **options):
        tomorrow = timezone.localdate() + timedelta(days=1)
        qs = Installation.objects.select_related("contract", "contract__client", "technician").filter(
            scheduled_date=tomorrow,
            status__in=["assigned", "pending"],
            reminder_sent_at__isnull=True,
        )
        sent = 0
        failed = 0
        for installation in qs:
            result = send_reminder_email(installation)
            if result:
                installation.reminder_sent_at = timezone.now()
                installation.save(update_fields=["reminder_sent_at", "updated_at"])
                sent += 1
            else:
                failed += 1
                self.stderr.write(f"No se pudo enviar {installation.number}: {result.error}")
        self.stdout.write(self.style.SUCCESS(f"Recordatorios enviados: {sent}. Fallidos: {failed}."))

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.auditlog.models import AuditLog
from apps.clients.models import Client
from apps.common.models import DocumentSequence
from apps.contracts.models import Contract
from apps.installations.models import Installation, Technician
from apps.notifications.models import EmailLog


class Command(BaseCommand):
    help = "Elimina datos operativos del CRM. No elimina usuarios ni configuración de empresa/correo."

    def add_arguments(self, parser):
        parser.add_argument("--confirmar", action="store_true", help="Confirma el borrado irreversible.")

    def handle(self, *args, **options):
        if not options["confirmar"]:
            self.stderr.write("Operación cancelada. Ejecuta nuevamente con --confirmar si realmente deseas limpiar el CRM.")
            return
        with transaction.atomic():
            Installation.objects.all().delete()
            Contract.objects.all().delete()
            Technician.objects.all().delete()
            Client.objects.all().delete()
            EmailLog.objects.all().delete()
            AuditLog.objects.all().delete()
            DocumentSequence.objects.all().delete()
        self.stdout.write(self.style.SUCCESS("Datos operativos eliminados y numeración reiniciada."))

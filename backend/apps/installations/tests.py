from datetime import timedelta
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from apps.clients.models import Client
from apps.contracts.models import Contract
from .models import Installation, Technician


class InstallationModelTests(TestCase):
    def test_only_signed_contract_can_be_scheduled(self):
        client = Client.objects.create(first_name="Ana", last_name="Pérez", identification="0102030405", email="ana@example.com", phone="0990000000", address="Quito")
        contract = Contract.objects.create(client=client, installation_address="Quito", plan_name="Fibra 500", speed="500 Mbps", monthly_fee=30, terms_and_conditions="Condiciones")
        tech = Technician.objects.create(name="Técnico", email="tecnico@example.com")
        installation = Installation(contract=contract, technician=tech, scheduled_date=timezone.localdate()+timedelta(days=1), scheduled_time="10:00")
        with self.assertRaises(ValidationError):
            installation.full_clean()

from django.test import TestCase
from apps.clients.models import Client
from .models import Contract


class ContractModelTests(TestCase):
    def test_contract_number_is_generated(self):
        client = Client.objects.create(first_name="Ana", last_name="Pérez", identification="0102030405", email="ana@example.com", phone="0990000000", address="Quito")
        contract = Contract.objects.create(client=client, installation_address="Quito", plan_name="Fibra 500", speed="500 Mbps", monthly_fee=30, installation_fee=0, terms_and_conditions="Condiciones")
        self.assertTrue(contract.number.startswith("NAV-"))

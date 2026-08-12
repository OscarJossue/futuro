from datetime import timedelta
from decimal import Decimal
from django import forms
from django.utils import timezone
from apps.clients.models import Client
from apps.common.forms import StyledModelForm
from apps.company.models import CompanyProfile
from .models import Contract


class ContractForm(StyledModelForm):
    class Meta:
        model = Contract
        fields = (
            "client", "customer_type", "installation_address", "location_reference",
            "plan_name", "speed", "monthly_fee", "installation_fee",
            "equipment_description", "equipment_type", "estimated_installation_date",
            "issue_date", "valid_until", "commercial_notes", "terms_and_conditions",
        )
        widgets = {
            "installation_address": forms.TextInput(attrs={"autocomplete": "street-address"}),
            "issue_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "valid_until": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "estimated_installation_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "commercial_notes": forms.Textarea(attrs={"rows": 4}),
            "terms_and_conditions": forms.Textarea(attrs={"rows": 10}),
            "monthly_fee": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "installation_fee": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["client"].queryset = Client.objects.order_by("first_name", "last_name")
        if not self.is_bound and not self.instance.pk:
            today = timezone.localdate()
            self.fields["issue_date"].initial = today
            self.fields["valid_until"].initial = today + timedelta(days=15)
            self.fields["terms_and_conditions"].initial = CompanyProfile.load().default_contract_terms
        if not self.is_bound and not self.instance.pk and self.initial.get("client"):
            try:
                client = self.initial["client"] if isinstance(self.initial["client"], Client) else Client.objects.get(pk=self.initial["client"])
                self.fields["installation_address"].initial = client.address
                self.fields["location_reference"].initial = client.reference
            except (Client.DoesNotExist, ValueError, TypeError):
                pass

    def clean_monthly_fee(self):
        return (self.cleaned_data.get("monthly_fee") or Decimal("0")).quantize(Decimal("0.01"))

    def clean_installation_fee(self):
        return (self.cleaned_data.get("installation_fee") or Decimal("0")).quantize(Decimal("0.01"))

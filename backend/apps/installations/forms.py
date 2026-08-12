from django import forms
from django.db import models
from apps.common.forms import StyledModelForm
from apps.contracts.models import Contract
from .models import Installation, Technician


class TechnicianForm(StyledModelForm):
    class Meta:
        model = Technician
        fields = ("name", "email", "phone", "active", "notes")
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}


class InstallationForm(StyledModelForm):
    class Meta:
        model = Installation
        fields = ("contract", "technician", "scheduled_date", "scheduled_time", "status", "notes", "completion_notes")
        widgets = {
            "scheduled_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "scheduled_time": forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
            "notes": forms.Textarea(attrs={"rows": 4}),
            "completion_notes": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        contracts = Contract.objects.filter(status="signed").select_related("client")
        if self.instance.pk:
            contracts = contracts.filter(models.Q(installation__isnull=True) | models.Q(pk=self.instance.contract_id))
        else:
            contracts = contracts.filter(installation__isnull=True)
        self.fields["contract"].queryset = contracts
        self.fields["technician"].queryset = Technician.objects.filter(active=True)

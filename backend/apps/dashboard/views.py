from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from apps.contracts.models import Contract
from apps.installations.models import Installation


@login_required
def index(request):
    contracts = Contract.objects.select_related("client")
    installations = Installation.objects.select_related("contract", "contract__client", "technician")
    today = timezone.localdate()
    context = {
        "today": today,
        "metrics": {
            "contracts_month": contracts.filter(created_at__year=today.year, created_at__month=today.month).count(),
            "pending_signature": contracts.filter(status__in=["sent", "viewed"]).count(),
            "documents_pending": contracts.filter(status__in=["sent", "viewed"], documents_uploaded_at__isnull=True).count(),
            "signed": contracts.filter(status="signed").count(),
            "scheduled": installations.filter(status__in=["pending", "assigned", "on_way", "in_progress"]).count(),
            "today": installations.filter(scheduled_date=today).exclude(status="cancelled").count(),
        },
        "recent_contracts": contracts[:7],
        "upcoming_installations": installations.filter(scheduled_date__gte=today).exclude(status__in=["completed", "cancelled"])[:7],
    }
    return render(request, "dashboard/index.html", context)

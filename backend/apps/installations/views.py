from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.auditlog.services import record
from .forms import InstallationForm, TechnicianForm
from .models import Installation, Technician
from .services import send_assignment_email, send_reminder_email


@login_required
def installation_list(request):
    qs = Installation.objects.select_related("contract", "contract__client", "technician")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("estado", "").strip()
    if q:
        qs = qs.filter(Q(number__icontains=q) | Q(contract__client__first_name__icontains=q) | Q(contract__client__last_name__icontains=q) | Q(technician__name__icontains=q))
    if status:
        qs = qs.filter(status=status)
    return render(request, "installations/installation_list.html", {"objects": qs, "q": q, "status": status, "statuses": Installation.STATUS})


@login_required
def installation_create(request):
    initial = {}
    contract_id = request.GET.get("contrato")
    if contract_id:
        initial["contract"] = contract_id
    form = InstallationForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        result = send_assignment_email(obj)
        record(request, "instalacion.creada", obj, {"tecnico": obj.technician.name})
        if result:
            messages.success(request, "Instalación creada y asignación enviada al técnico.")
        else:
            messages.warning(request, f"Instalación creada, pero el correo no se pudo enviar: {result.error}")
        return redirect("installations:detail", pk=obj.pk)
    return render(request, "installations/installation_form.html", {"form": form, "title": "Nueva instalación"})


@login_required
def installation_update(request, pk):
    obj = get_object_or_404(Installation, pk=pk)
    previous = (obj.technician_id, obj.scheduled_date, obj.scheduled_time)
    form = InstallationForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        changed_assignment = previous != (obj.technician_id, obj.scheduled_date, obj.scheduled_time)
        if changed_assignment:
            obj.reminder_sent_at = None
            obj.save(update_fields=["reminder_sent_at", "updated_at"])
            send_assignment_email(obj)
        record(request, "instalacion.actualizada", obj, {"estado": obj.status})
        messages.success(request, "Instalación actualizada.")
        return redirect("installations:detail", pk=pk)
    return render(request, "installations/installation_form.html", {"form": form, "title": "Editar instalación", "object": obj})


@login_required
def installation_detail(request, pk):
    obj = get_object_or_404(Installation.objects.select_related("contract", "contract__client", "technician"), pk=pk)
    return render(request, "installations/installation_detail.html", {"object": obj})


@login_required
@require_POST
def installation_remind(request, pk):
    obj = get_object_or_404(Installation.objects.select_related("contract", "contract__client", "technician"), pk=pk)
    result = send_reminder_email(obj)
    if result:
        from django.utils import timezone
        obj.reminder_sent_at = timezone.now()
        obj.save(update_fields=["reminder_sent_at", "updated_at"])
        messages.success(request, "Recordatorio enviado al técnico.")
    else:
        messages.error(request, f"No se pudo enviar el recordatorio: {result.error}")
    return redirect("installations:detail", pk=pk)


@login_required
def technician_list(request):
    return render(request, "installations/technician_list.html", {"objects": Technician.objects.all()})


@login_required
def technician_create(request):
    form = TechnicianForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        record(request, "tecnico.creado", obj)
        messages.success(request, "Técnico guardado.")
        return redirect("installations:technicians")
    return render(request, "installations/technician_form.html", {"form": form, "title": "Nuevo técnico"})


@login_required
def technician_update(request, pk):
    obj = get_object_or_404(Technician, pk=pk)
    form = TechnicianForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request, "tecnico.actualizado", obj)
        messages.success(request, "Técnico actualizado.")
        return redirect("installations:technicians")
    return render(request, "installations/technician_form.html", {"form": form, "title": "Editar técnico", "object": obj})

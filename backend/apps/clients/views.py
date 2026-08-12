from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.auditlog.services import record
from .forms import ClientForm
from .models import Client


@login_required
def client_list(request):
    qs = Client.objects.all()
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(identification__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
        )
    return render(request, "clients/client_list.html", {"objects": qs, "q": q})


@login_required
def client_create(request):
    form = ClientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        record(request, "cliente.creado", obj)
        messages.success(request, "Cliente guardado correctamente. Ahora puedes crear su contrato.")
        return redirect(f"/contratos/nuevo/?cliente={obj.pk}")
    return render(request, "clients/client_form.html", {"form": form, "title": "Nuevo cliente"})


@login_required
def client_update(request, pk):
    obj = get_object_or_404(Client, pk=pk)
    form = ClientForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request, "cliente.actualizado", obj)
        messages.success(request, "Cliente actualizado.")
        return redirect("clients:detail", pk=pk)
    return render(request, "clients/client_form.html", {"form": form, "title": "Editar cliente", "object": obj})


@login_required
def client_detail(request, pk):
    obj = get_object_or_404(Client, pk=pk)
    contracts = obj.contracts.all()[:10]
    return render(request, "clients/client_detail.html", {"object": obj, "contracts": contracts})


@login_required
@require_POST
def client_delete(request, pk):
    obj = get_object_or_404(Client, pk=pk)
    if not obj.can_delete:
        messages.error(request, "No puedes eliminar un cliente que ya tiene contratos relacionados.")
    else:
        record(request, "cliente.eliminado", obj)
        obj.delete()
        messages.success(request, "Cliente eliminado.")
    return redirect("clients:list")

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import redirect, render
from .forms import CompanyProfileForm, EmailConfigurationForm
from .models import CompanyProfile, EmailConfiguration
from apps.notifications.models import EmailLog
from apps.notifications.services import send_email


@staff_member_required
def general_settings(request):
    obj = CompanyProfile.load()
    form = CompanyProfileForm(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Configuración de la empresa guardada.")
        return redirect("company:general")
    return render(request, "company/general_settings.html", {"form": form})


@staff_member_required
def email_settings(request):
    obj = EmailConfiguration.load()
    form = EmailConfigurationForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Configuración SMTP guardada de forma cifrada.")
        return redirect("company:email")
    logs = EmailLog.objects.all()[:10]
    return render(request, "company/email_settings.html", {"form": form, "config": obj, "email_logs": logs})


@staff_member_required
def test_email(request):
    if request.method != "POST":
        return redirect("company:email")
    destination = request.POST.get("destination", "").strip()
    if not destination:
        messages.error(request, "Ingresa un correo de destino.")
        return redirect("company:email")
    result = send_email(
        recipient=destination,
        subject="Prueba SMTP de Navegare D Tech",
        heading="Configuración SMTP confirmada",
        body="La configuración SMTP funciona correctamente y el CRM puede enviar contratos, asignaciones y recordatorios.",
        reference="smtp-prueba",
    )
    if result:
        messages.success(request, "Correo de prueba enviado correctamente.")
    else:
        messages.error(request, f"No se pudo enviar: {result.error}")
    return redirect("company:email")

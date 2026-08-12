import hashlib
import uuid
import mimetypes
from decimal import Decimal
from PIL import Image, UnidentifiedImageError
from django.core.files.base import ContentFile
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.auditlog.services import record
from apps.company.models import CompanyProfile
from apps.notifications.services import send_internal_notification
from .facial_verification import FacialVerificationError, analyze_live_frame, verify_identity
from .forms import ContractForm
from .models import Contract
from .pdf import build_contract_pdf
from .services import send_contract_email, send_signed_copy
from .utils import SIGNATURE_PATTERN, request_ip


def _validate_public_image(uploaded):
    if uploaded.size > 8 * 1024 * 1024:
        raise ValueError("Cada imagen debe pesar máximo 8 MB.")
    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if getattr(uploaded, "content_type", "") not in allowed_types:
        raise ValueError("Solo se permiten imágenes JPG, PNG o WEBP.")
    try:
        position = uploaded.tell()
        image = Image.open(uploaded)
        image.verify()
        uploaded.seek(position)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        try:
            uploaded.seek(0)
        except Exception:
            pass
        raise ValueError("Uno de los archivos no es una imagen válida.") from exc



@login_required
def contract_list(request):
    qs = Contract.objects.select_related("client")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("estado", "").strip()
    if q:
        from django.db.models import Q
        qs = qs.filter(Q(number__icontains=q) | Q(client__first_name__icontains=q) | Q(client__last_name__icontains=q) | Q(client__identification__icontains=q))
    if status:
        qs = qs.filter(status=status)
    return render(request, "contracts/contract_list.html", {"objects": qs, "q": q, "status": status, "statuses": Contract.STATUS})


@login_required
def contract_create(request):
    initial = {}
    client_id = request.GET.get("cliente")
    if client_id:
        initial["client"] = client_id
    form = ContractForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.status = "draft" if request.POST.get("submit_action") == "draft" else "ready"
        obj.save()
        record(request, "contrato.creado", obj, {"estado": obj.status})
        messages.success(request, "Contrato guardado correctamente.")
        return redirect("contracts:detail", pk=obj.pk)
    return render(request, "contracts/contract_form.html", {"form": form, "title": "Nuevo contrato"})


@login_required
def contract_update(request, pk):
    obj = get_object_or_404(Contract.objects.select_related("client"), pk=pk)
    if not obj.can_edit:
        messages.error(request, "Este contrato está bloqueado porque ya fue enviado o firmado.")
        return redirect("contracts:detail", pk=pk)
    form = ContractForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        updated.revision += 1
        updated.status = "draft" if request.POST.get("submit_action") == "draft" else "ready"
        updated.public_token = uuid.uuid4()
        updated.link_sent_at = None
        updated.viewed_at = None
        updated.link_used_at = None
        updated.save()
        record(request, "contrato.actualizado", updated, {"revision": updated.revision})
        messages.success(request, "Contrato actualizado.")
        return redirect("contracts:detail", pk=pk)
    return render(request, "contracts/contract_form.html", {"form": form, "title": "Editar contrato", "object": obj})


@login_required
def contract_detail(request, pk):
    obj = get_object_or_404(Contract.objects.select_related("client"), pk=pk)
    return render(request, "contracts/contract_detail.html", {"object": obj})


@login_required
@require_POST
def contract_send(request, pk):
    obj = get_object_or_404(Contract.objects.select_related("client"), pk=pk)
    resend = obj.can_resend
    if not (obj.can_send or resend):
        messages.error(request, "El contrato no está disponible para envío.")
        return redirect("contracts:detail", pk=pk)
    now = timezone.now()
    if not resend:
        obj.capture_snapshot(CompanyProfile.load())
    obj.public_token = uuid.uuid4()
    public_url = request.build_absolute_uri(reverse("contracts:public", args=[obj.public_token]))
    result = send_contract_email(obj, public_url, resend=resend)
    if not result:
        messages.error(request, f"No se pudo enviar el correo: {result.error}")
        return redirect("contracts:detail", pk=pk)
    obj.status = "sent"
    obj.link_sent_at = now
    obj.viewed_at = None
    obj.link_used_at = None
    obj.send_count += 1
    obj.save()
    record(request, "contrato.reenviado" if resend else "contrato.enviado", obj)
    messages.success(request, "Enlace seguro enviado al cliente correctamente.")
    return redirect("contracts:detail", pk=pk)


@login_required
def contract_pdf(request, pk):
    obj = get_object_or_404(Contract.objects.select_related("client"), pk=pk)
    if obj.status == "signed" and obj.signed_pdf:
        try:
            return FileResponse(obj.signed_pdf.open("rb"), content_type="application/pdf", as_attachment=False, filename=f"{obj.number}-firmado.pdf")
        except FileNotFoundError:
            pass
    return HttpResponse(build_contract_pdf(obj), content_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{obj.number}.pdf"'})


@login_required
def protected_document(request, pk, kind):
    obj = get_object_or_404(Contract, pk=pk)
    field_map = {
        "cedula-frontal": obj.identity_front,
        "cedula-posterior": obj.identity_back,
        "foto": obj.chest_photo,
        "captura-facial": obj.facial_capture,
        "pdf-firmado": obj.signed_pdf,
    }
    file_field = field_map.get(kind)
    if not file_field:
        raise Http404
    try:
        handle = file_field.open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    record(request, "contrato.documento_visualizado", obj, {"tipo": kind})
    content_type = mimetypes.guess_type(file_field.name)[0] or "application/octet-stream"
    return FileResponse(handle, content_type=content_type, as_attachment=False, filename=file_field.name.rsplit("/", 1)[-1])


def contract_public(request, token):
    obj = get_object_or_404(Contract.objects.select_related("client"), public_token=token)
    if not obj.public_link_active:
        return render(request, "contracts/contract_link_inactive.html", {"object": obj}, status=410)

    if request.method == "GET" and obj.status == "sent":
        obj.status = "viewed"
        obj.viewed_at = timezone.now()
        obj.save(update_fields=["status", "viewed_at", "updated_at"])
        record(request, "contrato.enlace_visto", obj)

    if request.method == "POST":
        action = request.POST.get("action")
        now = timezone.now()
        if action == "upload_documents":
            try:
                uploads = []
                for key, field_name in (("identity_front", "identity_front"), ("identity_back", "identity_back"), ("chest_photo", "chest_photo")):
                    uploaded = request.FILES.get(key)
                    if uploaded:
                        _validate_public_image(uploaded)
                        uploads.append((field_name, uploaded))
                if not uploads:
                    raise ValueError("Selecciona al menos una imagen antes de guardar.")
                for field_name, uploaded in uploads:
                    setattr(obj, field_name, uploaded)
                if uploads:
                    # Toda sustitución documental invalida la verificación biométrica previa.
                    obj.facial_verification_status = "pending"
                    obj.facial_liveness_status = "pending"
                    obj.facial_match_score = None
                    obj.facial_liveness_score = None
                    obj.facial_verification_method = ""
                    obj.facial_verified_at = None
                    obj.facial_manual_reviewed_by = None
                    obj.facial_manual_reviewed_at = None
                    obj.facial_manual_review_reason = ""
                    obj.facial_capture = ""
                obj.full_clean(exclude=["number"])
                if obj.identity_front and obj.identity_back and obj.chest_photo:
                    obj.documents_uploaded_at = now
                obj.save()
                record(request, "contrato.documentos_cargados", obj, {"completos": obj.documents_complete})
                messages.success(request, "Documentos guardados de forma segura.")
            except Exception as exc:
                messages.error(request, f"No se pudieron guardar los documentos: {exc}")
            return redirect("contracts:public", token=token)

        if action == "face_probe":
            if not obj.documents_complete:
                return JsonResponse({"ok": False, "ready": False, "message": "Primero completa la documentación de identidad."}, status=400)
            if request.POST.get("biometric_consent") != "on":
                return JsonResponse({"ok": False, "ready": False, "message": "Debes autorizar la verificación biométrica."}, status=400)
            try:
                reference_yaw_raw = request.POST.get("reference_yaw", "").strip()
                reference_yaw = float(reference_yaw_raw) if reference_yaw_raw else None
                probe = analyze_live_frame(
                    frame_data_url=request.POST.get("frame", ""),
                    pose=request.POST.get("pose", "center"),
                    reference_yaw=reference_yaw,
                )
                return JsonResponse({
                    "ok": True,
                    "ready": probe.ready,
                    "message": probe.message,
                    "yaw": round(probe.yaw, 5),
                    "face_ratio": round(probe.face_ratio, 5),
                })
            except FacialVerificationError as exc:
                return JsonResponse({"ok": True, "ready": False, "message": str(exc)})
            except (TypeError, ValueError):
                return JsonResponse({"ok": True, "ready": False, "message": "Mantén el rostro visible dentro del óvalo."})
            except Exception:
                return JsonResponse({"ok": False, "ready": False, "message": "No pudimos analizar la cámara. Intenta nuevamente."}, status=500)

        if action == "verify_face":
            if not obj.documents_complete:
                messages.error(request, "Primero debes completar las tres fotografías de identidad.")
                return redirect("contracts:public", token=token)
            if request.POST.get("biometric_consent") != "on":
                messages.error(request, "Debes autorizar expresamente la verificación biométrica antes de usar la cámara.")
                return redirect("contracts:public", token=token)
            try:
                result, center_raw = verify_identity(
                    identity_front=obj.identity_front,
                    center_data_url=request.POST.get("face_center", ""),
                    side_a_data_url=request.POST.get("face_side_a", ""),
                    side_b_data_url=request.POST.get("face_side_b", ""),
                )
                old_capture_name = obj.facial_capture.name if obj.facial_capture else ""
                obj.facial_capture.save(f"rostro-{obj.public_token}.jpg", ContentFile(center_raw), save=False)
                obj.facial_verification_status = result.status
                obj.facial_liveness_status = result.liveness_status
                obj.facial_match_score = Decimal(str(round(result.match_score, 5)))
                obj.facial_liveness_score = Decimal(str(round(result.liveness_score, 5)))
                obj.facial_verification_method = result.method
                obj.facial_verification_attempts += 1
                obj.biometric_consent_at = now
                obj.facial_verified_at = now if result.status == "verified" and result.liveness_status == "passed" else None
                obj.facial_manual_reviewed_by = None
                obj.facial_manual_reviewed_at = None
                obj.facial_manual_review_reason = ""
                obj.save()
                if old_capture_name and old_capture_name != obj.facial_capture.name:
                    try:
                        obj.facial_capture.storage.delete(old_capture_name)
                    except Exception:
                        pass
                record(request, "contrato.verificacion_facial", obj, {
                    "estado": result.status,
                    "liveness": result.liveness_status,
                    "score": round(result.match_score, 5),
                    "intento": obj.facial_verification_attempts,
                })
                if obj.identity_verified:
                    messages.success(request, "Identidad verificada correctamente. Ya puedes firmar el contrato.")
                elif result.status == "review_required":
                    messages.warning(request, "La prueba de vida fue superada, pero la coincidencia facial requiere revisión de Navegare D Tech.")
                elif result.liveness_status == "failed":
                    messages.error(request, "No pudimos validar la prueba de vida. Repite el escaneo siguiendo las indicaciones en pantalla.")
                else:
                    messages.error(request, "El rostro escaneado no coincide suficientemente con la fotografía principal de la cédula. Intenta nuevamente con buena iluminación.")
            except FacialVerificationError as exc:
                obj.facial_verification_attempts += 1
                obj.facial_verification_status = "failed"
                obj.facial_liveness_status = "failed"
                obj.save(update_fields=["facial_verification_attempts", "facial_verification_status", "facial_liveness_status", "updated_at"])
                record(request, "contrato.verificacion_facial_error", obj, {"error": str(exc)[:300]})
                messages.error(request, str(exc))
            except Exception:
                record(request, "contrato.verificacion_facial_error", obj, {"error": "error_interno"})
                messages.error(request, "No pudimos completar la verificación facial. Intenta nuevamente.")
            return redirect("contracts:public", token=token)

        if action == "sign":
            name = request.POST.get("name", "").strip()
            signature = request.POST.get("signature_data", "")
            consent = all(request.POST.get(field) == "on" for field in ("electronic_consent", "agreement_consent", "privacy_consent"))
            if not obj.documents_complete:
                messages.error(request, "Primero debes subir las tres fotografías solicitadas.")
            elif not obj.identity_verified:
                messages.error(request, "Debes completar y aprobar la verificación facial antes de firmar.")
            elif not name:
                messages.error(request, "Escribe tu nombre completo.")
            elif not SIGNATURE_PATTERN.match(signature) or len(signature) > 750000:
                messages.error(request, "Dibuja una firma válida dentro del recuadro.")
            elif not consent:
                messages.error(request, "Debes aceptar las confirmaciones antes de firmar.")
            else:
                with transaction.atomic():
                    locked = Contract.objects.select_for_update().get(pk=obj.pk, public_token=token)
                    if not locked.public_link_active:
                        return render(request, "contracts/contract_link_inactive.html", {"object": locked}, status=410)
                    locked.status = "signed"
                    locked.signed_name = name
                    locked.signature_data = signature
                    locked.signed_ip = request_ip(request)
                    locked.signed_user_agent = request.META.get("HTTP_USER_AGENT", "")[:2000]
                    locked.signed_at = now
                    locked.electronic_consent_at = now
                    locked.privacy_consent_at = now
                    locked.link_used_at = now
                    locked.integrity_hash = locked.compute_integrity_hash()
                    locked.save()
                    pdf_bytes = build_contract_pdf(locked)
                    locked.signed_pdf_sha256 = hashlib.sha256(pdf_bytes).hexdigest()
                    locked.signed_pdf.save(f"{locked.number}-firmado.pdf", ContentFile(pdf_bytes), save=False)
                    locked.save(update_fields=["signed_pdf", "signed_pdf_sha256", "updated_at"])
                    obj = locked
                record(request, "contrato.firmado", obj, {
                    "documentos_completos": obj.documents_complete,
                    "identidad_verificada": obj.identity_verified,
                    "pdf_sha256": obj.signed_pdf_sha256,
                })
                result = send_signed_copy(obj)
                if result:
                    messages.success(request, "Contrato firmado correctamente. Enviamos una copia a tu correo.")
                else:
                    messages.success(request, "Contrato firmado correctamente. La copia por correo quedó pendiente de envío.")
                return render(request, "contracts/contract_link_inactive.html", {"object": obj}, status=410)

        elif action == "decline":
            name = request.POST.get("name", "").strip()
            reason = request.POST.get("reason", "").strip()
            if not name or not reason:
                messages.error(request, "Escribe tu nombre y el motivo del rechazo.")
            else:
                obj.status = "declined"
                obj.signed_name = name
                obj.decline_reason = reason
                obj.link_used_at = now
                obj.save()
                record(request, "contrato.rechazado", obj, {"motivo": reason[:300]})
                send_internal_notification(f"{name} rechazó el contrato {obj.number}. Motivo: {reason}")
                return render(request, "contracts/contract_link_inactive.html", {"object": obj}, status=410)
        return redirect("contracts:public", token=token)

    return render(request, "contracts/contract_public.html", {"object": obj})


@login_required
@permission_required("contracts.change_contract", raise_exception=True)
@require_POST
def approve_facial_review(request, pk):
    obj = get_object_or_404(Contract.objects.select_related("client"), pk=pk)
    if obj.facial_verification_status != "review_required" or obj.facial_liveness_status != "passed":
        messages.error(request, "Este contrato no está disponible para aprobación facial manual.")
        return redirect("contracts:detail", pk=pk)
    reason = request.POST.get("reason", "").strip()
    if len(reason) < 8:
        messages.error(request, "Escribe una observación breve que justifique la revisión manual.")
        return redirect("contracts:detail", pk=pk)
    now = timezone.now()
    obj.facial_verification_status = "manual_approved"
    obj.facial_verified_at = now
    obj.facial_manual_reviewed_by = request.user
    obj.facial_manual_reviewed_at = now
    obj.facial_manual_review_reason = reason[:2000]
    obj.save()
    record(request, "contrato.verificacion_facial_aprobada_manual", obj, {"motivo": reason[:300]})
    messages.success(request, "Verificación facial aprobada manualmente. El cliente ya puede firmar.")
    return redirect("contracts:detail", pk=pk)


def contract_public_pdf(request, token):
    obj = get_object_or_404(Contract.objects.select_related("client"), public_token=token)
    if not obj.public_link_active:
        raise Http404
    return HttpResponse(build_contract_pdf(obj), content_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{obj.number}.pdf"'})

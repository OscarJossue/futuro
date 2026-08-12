from apps.notifications.services import EmailAttachment, send_email, send_internal_notification
from .pdf import build_contract_pdf


def _final_pdf_bytes(contract):
    if contract.signed_pdf:
        try:
            with contract.signed_pdf.open("rb") as handle:
                return handle.read()
        except (FileNotFoundError, OSError):
            pass
    return build_contract_pdf(contract)


def send_contract_email(contract, public_url, *, resend=False):
    pdf = build_contract_pdf(contract)
    result = send_email(
        recipient=contract.display_client_email,
        subject=f"Contrato {contract.number} — Navegare D Tech",
        heading="Tu contrato de servicio está listo",
        body=(
            f"Hola {contract.display_client_name}. Navegare D Tech te ha enviado el contrato {contract.number}. "
            "Abre el enlace seguro, revisa tus datos, carga la parte frontal y posterior de tu cédula, "
            "una fotografía personal, completa la verificación facial con prueba de vida y firma electrónicamente."
        ),
        action_url=public_url,
        action_label="Revisar y firmar contrato",
        action_hint="Este enlace es personal y no debes compartirlo con terceros.",
        reference=contract.number,
        attachments=[EmailAttachment(f"{contract.number}-contrato.pdf", pdf, "application/pdf")],
    )
    if result:
        send_internal_notification(
            f"El contrato {contract.number} fue {'reenviado' if resend else 'enviado'} a {contract.display_client_email}."
        )
    return result


def send_signed_copy(contract):
    pdf = _final_pdf_bytes(contract)
    result = send_email(
        recipient=contract.display_client_email,
        subject=f"Contrato firmado {contract.number} — Navegare D Tech",
        heading="Contrato firmado correctamente",
        body=(
            f"Gracias, {contract.signed_name}. Tu contrato {contract.number} fue firmado correctamente. "
            "Adjuntamos la copia final del expediente contractual para tus registros."
        ),
        reference=contract.number,
        attachments=[EmailAttachment(f"{contract.number}-firmado.pdf", pdf, "application/pdf")],
    )
    send_internal_notification(
        f"{contract.display_client_name} firmó el contrato {contract.number} con identidad verificada. Ya puede programarse la instalación."
    )
    return result

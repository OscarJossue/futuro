import logging
from dataclasses import dataclass
from typing import Iterable

from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives, get_connection
from django.core.validators import validate_email
from django.template.loader import render_to_string

from apps.company.models import CompanyProfile, EmailConfiguration
from .models import EmailLog

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailAttachment:
    filename: str
    content: bytes
    mimetype: str = "application/octet-stream"


@dataclass(frozen=True)
class EmailSendResult:
    success: bool
    error: str = ""

    def __bool__(self):
        return self.success


def _clean_recipient(recipient: str) -> str:
    value = (recipient or "").strip()
    if not value:
        raise ValueError("El destinatario no tiene un correo configurado.")
    try:
        validate_email(value)
    except ValidationError as exc:
        raise ValueError("El correo del destinatario no es válido.") from exc
    return value


def configured_connection():
    config = EmailConfiguration.load()
    if not config.is_enabled:
        raise RuntimeError("SMTP está deshabilitado en Configuración → Correo SMTP.")
    if config.use_tls and config.use_ssl:
        raise RuntimeError("La configuración SMTP no puede usar TLS y SSL al mismo tiempo.")
    missing = []
    if not config.host: missing.append("servidor SMTP")
    if not config.port: missing.append("puerto")
    if not config.username: missing.append("usuario")
    if not config.has_password: missing.append("contraseña")
    if not config.from_email: missing.append("correo remitente")
    if missing:
        raise RuntimeError("Falta configurar: " + ", ".join(missing) + ".")
    connection = get_connection(
        backend="django.core.mail.backends.smtp.EmailBackend",
        host=config.host.strip(),
        port=config.port,
        username=config.username.strip(),
        password=config.get_password(),
        use_tls=config.use_tls,
        use_ssl=config.use_ssl,
        timeout=30,
        fail_silently=False,
    )
    return connection, config


def send_email(*, recipient, subject, heading, body, action_url="", action_label="", action_hint="", reference="", attachments: Iterable[EmailAttachment] | None = None):
    company = CompanyProfile.load()
    safe_recipient = (recipient or "").strip()
    connection = None
    try:
        safe_recipient = _clean_recipient(safe_recipient)
        connection, config = configured_connection()
        attachment_list = list(attachments or ())
        html = render_to_string("notifications/email_base.html", {
            "company": company,
            "heading": heading,
            "body": body,
            "action_url": action_url,
            "action_label": action_label,
            "action_hint": action_hint,
            "has_attachments": bool(attachment_list),
        })
        plain = body
        if action_url:
            plain += f"\n\n{action_label}: {action_url}"
        message = EmailMultiAlternatives(
            subject=subject,
            body=plain,
            from_email=f"{config.from_name or company.company_name} <{config.from_email}>",
            to=[safe_recipient],
            connection=connection,
            reply_to=[config.reply_to] if config.reply_to else None,
        )
        message.attach_alternative(html, "text/html")
        for attachment in attachment_list:
            if not attachment.content:
                raise RuntimeError(f"El archivo {attachment.filename} está vacío.")
            message.attach(attachment.filename, attachment.content, attachment.mimetype)
        sent_count = message.send(fail_silently=False)
        if sent_count != 1:
            raise RuntimeError("El servidor SMTP no confirmó el envío del correo.")
        EmailLog.objects.create(recipient=safe_recipient, subject=subject, status="sent", reference=reference)
        return EmailSendResult(True)
    except Exception as exc:
        error = str(exc).strip() or exc.__class__.__name__
        logger.exception("Error enviando correo '%s' a %s", subject, safe_recipient or "sin destinatario")
        EmailLog.objects.create(
            recipient=safe_recipient or "invalid@example.invalid",
            subject=subject,
            status="failed",
            error=error[:4000],
            reference=reference,
        )
        return EmailSendResult(False, error)
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                logger.debug("No se pudo cerrar la conexión SMTP", exc_info=True)


def send_internal_notification(text):
    company = CompanyProfile.load()
    if not company.notification_email:
        return EmailSendResult(False, "No hay correo interno de notificaciones configurado.")
    return send_email(
        recipient=company.notification_email,
        subject="Alerta de Navegare D Tech CRM",
        heading="Nueva alerta del CRM",
        body=text,
        reference="alerta-interna",
    )

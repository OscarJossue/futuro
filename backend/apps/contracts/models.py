from __future__ import annotations

import hashlib
import json
import os
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.clients.models import Client
from apps.common.models import TimeStampedModel
from apps.common.numbering import next_document_number
from apps.company.models import CompanyProfile
from .storage import private_storage


ALLOWED_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]


def private_document_path(instance, filename):
    ext = os.path.splitext(filename or "")[1].lower() or ".jpg"
    return f"contratos/{instance.public_token}/{uuid.uuid4().hex}{ext}"


def private_signed_pdf_path(instance, filename):
    return f"contratos/{instance.public_token}/final/{instance.number or uuid.uuid4().hex}-firmado.pdf"


class Contract(TimeStampedModel):
    STATUS = [
        ("draft", "Borrador"),
        ("ready", "Listo para enviar"),
        ("sent", "Enviado"),
        ("viewed", "Visto"),
        ("signed", "Firmado"),
        ("declined", "Rechazado"),
        ("cancelled", "Cancelado"),
    ]
    CUSTOMER_TYPES = [("home", "Hogar"), ("business", "Negocio")]
    EQUIPMENT_TYPES = [
        ("loan", "Comodato / préstamo"),
        ("sale", "Venta"),
        ("customer", "Equipo del cliente"),
        ("none", "Sin equipo"),
    ]
    FACIAL_STATUS = [
        ("pending", "Pendiente"),
        ("verified", "Verificado automáticamente"),
        ("review_required", "Requiere revisión"),
        ("manual_approved", "Aprobado manualmente"),
        ("failed", "No verificado"),
    ]
    LIVENESS_STATUS = [
        ("pending", "Pendiente"),
        ("passed", "Superada"),
        ("failed", "No superada"),
    ]

    number = models.CharField("Número", max_length=30, unique=True, blank=True)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="contracts", verbose_name="Cliente")
    status = models.CharField("Estado", max_length=20, choices=STATUS, default="draft")
    revision = models.PositiveIntegerField("Revisión", default=1)

    customer_type = models.CharField("Tipo de servicio", max_length=20, choices=CUSTOMER_TYPES, default="home")
    installation_address = models.CharField("Dirección de instalación", max_length=255)
    location_reference = models.CharField("Referencia de ubicación", max_length=255, blank=True)
    plan_name = models.CharField("Plan contratado", max_length=120)
    speed = models.CharField("Velocidad", max_length=80, help_text="Ej.: 500 Mbps")
    monthly_fee = models.DecimalField("Mensualidad", max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    installation_fee = models.DecimalField("Costo de instalación", max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(Decimal("0"))])
    equipment_description = models.CharField("Equipos entregados", max_length=255, blank=True)
    equipment_type = models.CharField("Modalidad del equipo", max_length=20, choices=EQUIPMENT_TYPES, default="loan")
    estimated_installation_date = models.DateField("Fecha estimada de instalación", null=True, blank=True)
    commercial_notes = models.TextField("Observaciones comerciales", blank=True)

    issue_date = models.DateField("Fecha del contrato", default=timezone.localdate)
    valid_until = models.DateField("Válido hasta", null=True, blank=True)
    terms_and_conditions = models.TextField("Términos y condiciones")

    public_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    link_sent_at = models.DateTimeField(null=True, blank=True)
    viewed_at = models.DateTimeField(null=True, blank=True)
    link_used_at = models.DateTimeField(null=True, blank=True)
    send_count = models.PositiveIntegerField(default=0)

    identity_front = models.ImageField(
        "Cédula frontal", upload_to=private_document_path, storage=private_storage, blank=True,
        validators=[FileExtensionValidator(ALLOWED_IMAGE_EXTENSIONS)],
    )
    identity_back = models.ImageField(
        "Cédula posterior", upload_to=private_document_path, storage=private_storage, blank=True,
        validators=[FileExtensionValidator(ALLOWED_IMAGE_EXTENSIONS)],
    )
    chest_photo = models.ImageField(
        "Fotografía a la altura del pecho", upload_to=private_document_path, storage=private_storage, blank=True,
        validators=[FileExtensionValidator(ALLOWED_IMAGE_EXTENSIONS)],
    )
    documents_uploaded_at = models.DateTimeField(null=True, blank=True)

    facial_capture = models.ImageField(
        "Captura facial de verificación", upload_to=private_document_path, storage=private_storage, blank=True,
        validators=[FileExtensionValidator(ALLOWED_IMAGE_EXTENSIONS)],
    )
    facial_verification_status = models.CharField("Verificación facial", max_length=24, choices=FACIAL_STATUS, default="pending")
    facial_liveness_status = models.CharField("Prueba de vida", max_length=16, choices=LIVENESS_STATUS, default="pending")
    facial_match_score = models.DecimalField("Puntaje facial", max_digits=7, decimal_places=5, null=True, blank=True)
    facial_liveness_score = models.DecimalField("Puntaje de prueba de vida", max_digits=7, decimal_places=5, null=True, blank=True)
    facial_verification_method = models.CharField(max_length=80, blank=True)
    facial_verification_attempts = models.PositiveSmallIntegerField(default=0)
    facial_verified_at = models.DateTimeField(null=True, blank=True)
    biometric_consent_at = models.DateTimeField(null=True, blank=True)
    facial_manual_reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="facial_contract_reviews", verbose_name="Revisado por",
    )
    facial_manual_reviewed_at = models.DateTimeField(null=True, blank=True)
    facial_manual_review_reason = models.TextField(blank=True)

    signed_name = models.CharField("Nombre del firmante", max_length=180, blank=True)
    signature_data = models.TextField("Firma", blank=True)
    signed_ip = models.GenericIPAddressField(null=True, blank=True)
    signed_user_agent = models.TextField(blank=True)
    signed_at = models.DateTimeField(null=True, blank=True)
    electronic_consent_at = models.DateTimeField(null=True, blank=True)
    privacy_consent_at = models.DateTimeField(null=True, blank=True)
    decline_reason = models.TextField("Motivo de rechazo", blank=True)
    integrity_hash = models.CharField(max_length=64, blank=True, editable=False)
    signed_pdf = models.FileField("PDF final firmado", upload_to=private_signed_pdf_path, storage=private_storage, blank=True)
    signed_pdf_sha256 = models.CharField(max_length=64, blank=True, editable=False)

    client_name_snapshot = models.CharField(max_length=180, blank=True)
    client_email_snapshot = models.EmailField(blank=True)
    client_identification_snapshot = models.CharField(max_length=40, blank=True)
    client_phone_snapshot = models.CharField(max_length=40, blank=True)
    client_address_snapshot = models.CharField(max_length=500, blank=True)
    company_name_snapshot = models.CharField(max_length=180, blank=True)
    company_legal_name_snapshot = models.CharField(max_length=180, blank=True)
    company_ruc_snapshot = models.CharField(max_length=30, blank=True)
    company_address_snapshot = models.CharField(max_length=500, blank=True)
    terms_snapshot = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "contrato"
        verbose_name_plural = "contratos"

    def __str__(self):
        return f"{self.number} · {self.client.display_name}"

    def clean(self):
        errors = {}
        if self.valid_until and self.issue_date and self.valid_until < self.issue_date:
            errors["valid_until"] = "La fecha de vigencia no puede ser anterior a la fecha del contrato."
        if self.estimated_installation_date and self.issue_date and self.estimated_installation_date < self.issue_date:
            errors["estimated_installation_date"] = "La instalación estimada no puede ser anterior a la fecha del contrato."
        for field_name in ("identity_front", "identity_back", "chest_photo", "facial_capture"):
            image = getattr(self, field_name, None)
            if image and getattr(image, "size", 0) > 8 * 1024 * 1024:
                errors[field_name] = "La imagen no puede superar 8 MB."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self.number:
            company = CompanyProfile.load()
            self.number = next_document_number(label="contract", prefix=company.contract_prefix or "NAV")
        if not self.terms_and_conditions:
            self.terms_and_conditions = CompanyProfile.load().default_contract_terms
        super().save(*args, **kwargs)

    @property
    def can_edit(self):
        return self.status in {"draft", "ready", "declined"}

    @property
    def can_send(self):
        return self.status == "ready"

    @property
    def can_resend(self):
        return self.status in {"sent", "viewed"}

    @property
    def public_link_active(self):
        return self.status in {"sent", "viewed"} and self.link_used_at is None

    @property
    def documents_complete(self):
        return bool(self.identity_front and self.identity_back and self.chest_photo)

    @property
    def document_progress(self):
        return sum(bool(v) for v in (self.identity_front, self.identity_back, self.chest_photo))

    @property
    def identity_verified(self):
        return self.facial_liveness_status == "passed" and self.facial_verification_status in {"verified", "manual_approved"}

    @property
    def display_client_name(self):
        return self.client_name_snapshot or self.client.display_name

    @property
    def display_client_email(self):
        return self.client_email_snapshot or self.client.email

    @property
    def display_client_identification(self):
        return self.client_identification_snapshot or self.client.identification

    @property
    def display_client_phone(self):
        return self.client_phone_snapshot or self.client.phone

    @property
    def display_client_address(self):
        return self.client_address_snapshot or self.client.full_address

    @property
    def display_terms(self):
        return self.terms_snapshot or self.terms_and_conditions

    def capture_snapshot(self, company=None):
        company = company or CompanyProfile.load()
        self.client_name_snapshot = self.client.display_name
        self.client_email_snapshot = self.client.email
        self.client_identification_snapshot = self.client.identification
        self.client_phone_snapshot = self.client.phone
        self.client_address_snapshot = self.client.full_address
        self.company_name_snapshot = company.company_name
        self.company_legal_name_snapshot = company.legal_name
        self.company_ruc_snapshot = company.ruc
        self.company_address_snapshot = ", ".join(v for v in [company.address, company.city, company.province] if v)
        self.terms_snapshot = self.terms_and_conditions

    @staticmethod
    def _file_sha256(file_field):
        if not file_field:
            return ""
        digest = hashlib.sha256()
        try:
            with file_field.open("rb") as handle:
                for chunk in iter(lambda: handle.read(64 * 1024), b""):
                    digest.update(chunk)
        except (FileNotFoundError, OSError, ValueError):
            return ""
        return digest.hexdigest()

    def compute_integrity_hash(self):
        signature_hash = hashlib.sha256((self.signature_data or "").encode("utf-8")).hexdigest() if self.signature_data else ""
        payload = {
            "number": self.number,
            "revision": self.revision,
            "client_name": self.display_client_name,
            "identification": self.display_client_identification,
            "email": self.display_client_email,
            "phone": self.display_client_phone,
            "installation_address": self.installation_address,
            "plan_name": self.plan_name,
            "speed": self.speed,
            "monthly_fee": str(self.monthly_fee),
            "installation_fee": str(self.installation_fee),
            "equipment": self.equipment_description,
            "equipment_type": self.equipment_type,
            "terms": self.display_terms,
            "identity_front_sha256": self._file_sha256(self.identity_front),
            "identity_back_sha256": self._file_sha256(self.identity_back),
            "chest_photo_sha256": self._file_sha256(self.chest_photo),
            "facial_capture_sha256": self._file_sha256(self.facial_capture),
            "facial_status": self.facial_verification_status,
            "liveness_status": self.facial_liveness_status,
            "facial_match_score": str(self.facial_match_score or ""),
            "facial_liveness_score": str(self.facial_liveness_score or ""),
            "facial_method": self.facial_verification_method,
            "biometric_consent_at": self.biometric_consent_at.isoformat() if self.biometric_consent_at else "",
            "signed_name": self.signed_name,
            "signature_sha256": signature_hash,
            "signed_at": self.signed_at.isoformat() if self.signed_at else "",
            "signed_ip": self.signed_ip or "",
            "electronic_consent_at": self.electronic_consent_at.isoformat() if self.electronic_consent_at else "",
            "privacy_consent_at": self.privacy_consent_at.isoformat() if self.privacy_consent_at else "",
            "documents_complete": self.documents_complete,
        }
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

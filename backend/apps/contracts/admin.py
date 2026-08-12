from django.contrib import admin
from .models import Contract


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ("number", "client", "plan_name", "status", "facial_verification_status", "issue_date", "signed_at")
    list_filter = ("status", "customer_type", "facial_verification_status", "facial_liveness_status")
    search_fields = ("number", "client__first_name", "client__last_name", "client__identification", "plan_name")
    readonly_fields = (
        "public_token", "integrity_hash", "signed_pdf_sha256", "signed_at", "signed_ip", "viewed_at",
        "documents_uploaded_at", "facial_verification_status", "facial_liveness_status", "facial_match_score",
        "facial_liveness_score", "facial_verification_method", "facial_verification_attempts", "facial_verified_at", "biometric_consent_at",
        "facial_manual_reviewed_by", "facial_manual_reviewed_at",
    )

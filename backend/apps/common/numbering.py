from django.db import transaction
from django.utils import timezone
from .models import DocumentSequence


def next_document_number(*, label: str, prefix: str) -> str:
    year = timezone.localdate().year
    key = f"{label}:{prefix}:{year}"
    with transaction.atomic():
        sequence, _ = DocumentSequence.objects.select_for_update().get_or_create(key=key)
        sequence.value += 1
        sequence.save(update_fields=["value", "updated_at"])
    return f"{prefix}-{year}-{sequence.value:05d}"

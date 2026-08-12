import apps.contracts.models
import apps.contracts.storage
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("contracts", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="contract",
            name="facial_capture",
            field=models.ImageField(blank=True, storage=apps.contracts.storage.private_storage, upload_to=apps.contracts.models.private_document_path, validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])], verbose_name="Captura facial de verificación"),
        ),
        migrations.AddField(
            model_name="contract",
            name="facial_verification_status",
            field=models.CharField(choices=[("pending", "Pendiente"), ("verified", "Verificado automáticamente"), ("review_required", "Requiere revisión"), ("manual_approved", "Aprobado manualmente"), ("failed", "No verificado")], default="pending", max_length=24, verbose_name="Verificación facial"),
        ),
        migrations.AddField(
            model_name="contract",
            name="facial_liveness_status",
            field=models.CharField(choices=[("pending", "Pendiente"), ("passed", "Superada"), ("failed", "No superada")], default="pending", max_length=16, verbose_name="Prueba de vida"),
        ),
        migrations.AddField(model_name="contract", name="facial_match_score", field=models.DecimalField(blank=True, decimal_places=5, max_digits=7, null=True, verbose_name="Puntaje facial")),
        migrations.AddField(model_name="contract", name="facial_liveness_score", field=models.DecimalField(blank=True, decimal_places=5, max_digits=7, null=True, verbose_name="Puntaje de prueba de vida")),
        migrations.AddField(model_name="contract", name="facial_verification_method", field=models.CharField(blank=True, max_length=80)),
        migrations.AddField(model_name="contract", name="facial_verification_attempts", field=models.PositiveSmallIntegerField(default=0)),
        migrations.AddField(model_name="contract", name="facial_verified_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="contract", name="biometric_consent_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="contract", name="facial_manual_reviewed_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="contract", name="facial_manual_review_reason", field=models.TextField(blank=True)),
        migrations.AddField(
            model_name="contract",
            name="facial_manual_reviewed_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="facial_contract_reviews", to=settings.AUTH_USER_MODEL, verbose_name="Revisado por"),
        ),
        migrations.AddField(
            model_name="contract",
            name="signed_pdf",
            field=models.FileField(blank=True, storage=apps.contracts.storage.private_storage, upload_to=apps.contracts.models.private_signed_pdf_path, verbose_name="PDF final firmado"),
        ),
        migrations.AddField(model_name="contract", name="signed_pdf_sha256", field=models.CharField(blank=True, editable=False, max_length=64)),
    ]

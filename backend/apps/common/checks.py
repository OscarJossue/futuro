import base64
import os
from django.conf import settings
from django.core.checks import Error, Warning, register


@register()
def security_configuration_check(app_configs, **kwargs):
    issues = []
    settings_module = os.getenv("DJANGO_SETTINGS_MODULE", "config.settings.local")
    is_production = settings_module.endswith(".production")
    key = settings.FIELD_ENCRYPTION_KEY
    if not key:
        issues.append(Warning(
            "FIELD_ENCRYPTION_KEY no está configurada; no podrás guardar la contraseña SMTP desde el panel.",
            id="navegare.W001",
        ))
    else:
        try:
            decoded = base64.urlsafe_b64decode(key.encode())
        except Exception:
            decoded = b""
        if len(decoded) != 32:
            issues.append(Error(
                "FIELD_ENCRYPTION_KEY debe ser Base64 URL-safe y representar 32 bytes.",
                id="navegare.E001",
            ))
    if is_production and settings.SECRET_KEY == "unsafe-development-key-change-me":
        issues.append(Error("SECRET_KEY insegura en producción.", id="navegare.E002"))
    if is_production and not settings.PUBLIC_BASE_URL.startswith("https://"):
        issues.append(Error("PUBLIC_BASE_URL debe usar HTTPS en producción.", id="navegare.E003"))
    return issues

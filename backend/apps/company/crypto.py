import base64
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

VERSION = "v1"
HKDF_SALT = b"navegare-d-tech-crm-v1"


def _decode_master(raw: str) -> bytes:
    if not raw:
        raise ImproperlyConfigured("FIELD_ENCRYPTION_KEY no está configurada.")
    try:
        key = base64.urlsafe_b64decode(raw.encode())
    except Exception as exc:
        raise ImproperlyConfigured("FIELD_ENCRYPTION_KEY debe ser Base64 URL-safe.") from exc
    if len(key) != 32:
        raise ImproperlyConfigured("FIELD_ENCRYPTION_KEY debe representar exactamente 32 bytes.")
    return key


def _derive(master: bytes, purpose: str) -> bytes:
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=HKDF_SALT,
        info=f"navegare-crm:{purpose}".encode(),
    ).derive(master)


def encrypt_secret(value: str, purpose: str) -> str:
    if not value:
        return ""
    master = _decode_master(settings.FIELD_ENCRYPTION_KEY)
    key = _derive(master, purpose)
    nonce = os.urandom(12)
    associated_data = f"{VERSION}:{purpose}".encode()
    ciphertext = AESGCM(key).encrypt(nonce, value.encode(), associated_data)
    return f"{VERSION}:{base64.urlsafe_b64encode(nonce + ciphertext).decode()}"


def _decrypt_with(raw_key: str, token: str, purpose: str) -> str:
    master = _decode_master(raw_key)
    key = _derive(master, purpose)
    version, payload = token.split(":", 1)
    if version != VERSION:
        raise ValueError("Versión de cifrado no soportada.")
    data = base64.urlsafe_b64decode(payload.encode())
    if len(data) < 29:
        raise ValueError("Secreto cifrado inválido.")
    associated_data = f"{version}:{purpose}".encode()
    return AESGCM(key).decrypt(data[:12], data[12:], associated_data).decode()


def decrypt_secret(token: str, purpose: str) -> str:
    if not token:
        return ""
    last_error = None
    for raw_key in filter(None, [settings.FIELD_ENCRYPTION_KEY, settings.FIELD_ENCRYPTION_KEY_PREVIOUS]):
        try:
            return _decrypt_with(raw_key, token, purpose)
        except Exception as exc:
            last_error = exc
    raise ValueError("No fue posible descifrar el secreto.") from last_error

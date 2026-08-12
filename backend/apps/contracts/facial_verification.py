from __future__ import annotations

import base64
import binascii
import io
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError


class FacialVerificationError(ValueError):
    """Error esperado durante la validación facial del cliente."""


@dataclass(frozen=True)
class FacialVerificationResult:
    status: str
    liveness_status: str
    match_score: float
    liveness_score: float
    method: str = "opencv_sface_active_v2"


@dataclass(frozen=True)
class LiveFaceProbeResult:
    ready: bool
    message: str
    yaw: float
    face_ratio: float


COSINE_REVIEW_THRESHOLD = 0.363  # Umbral de referencia publicado por OpenCV SFace.


def _model_path(setting_name: str, default_name: str) -> str:
    configured = getattr(settings, setting_name, "")
    if configured:
        path = Path(configured)
    else:
        path = Path(settings.BASE_DIR) / "apps" / "contracts" / "face_models" / default_name
    if not path.exists():
        raise FacialVerificationError(
            "Los modelos de verificación facial no están instalados. Reconstruye la imagen Docker con --build."
        )
    return str(path)


@lru_cache(maxsize=1)
def _detector():
    return cv2.FaceDetectorYN.create(
        _model_path("FACE_DETECTION_MODEL", "face_detection_yunet_2023mar.onnx"),
        "",
        (320, 320),
        float(getattr(settings, "FACE_DETECTION_THRESHOLD", 0.85)),
        0.3,
        5000,
    )


@lru_cache(maxsize=1)
def _recognizer():
    return cv2.FaceRecognizerSF.create(
        _model_path("FACE_RECOGNITION_MODEL", "face_recognition_sface_2021dec.onnx"),
        "",
    )


def _pil_to_cv(raw: bytes) -> np.ndarray:
    try:
        pil = Image.open(io.BytesIO(raw))
        pil = ImageOps.exif_transpose(pil).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise FacialVerificationError("La captura facial no es una imagen válida.") from exc
    if max(pil.size) > 1800:
        pil.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def image_field_to_cv(file_field) -> np.ndarray:
    if not file_field:
        raise FacialVerificationError("Falta la fotografía frontal de la cédula.")
    try:
        with file_field.open("rb") as handle:
            raw = handle.read()
    except (FileNotFoundError, OSError) as exc:
        raise FacialVerificationError("No se pudo leer la fotografía frontal de la cédula.") from exc
    return _pil_to_cv(raw)


def data_url_to_bytes(data_url: str, *, max_bytes: int = 3 * 1024 * 1024) -> bytes:
    prefix = "data:image/jpeg;base64,"
    if not data_url or not data_url.startswith(prefix):
        raise FacialVerificationError("La captura de cámara no tiene un formato válido.")
    encoded = data_url[len(prefix):]
    if len(encoded) > (max_bytes * 4 // 3) + 16:
        raise FacialVerificationError("Una captura facial es demasiado grande.")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise FacialVerificationError("No se pudo interpretar una captura de cámara.") from exc
    if not raw or len(raw) > max_bytes:
        raise FacialVerificationError("Una captura facial supera el tamaño permitido.")
    return raw


def _face_area(face: np.ndarray) -> float:
    return max(1.0, float(face[2] * face[3]))


def _detect_face(image: np.ndarray, *, source_label: str, document_mode: bool = False) -> np.ndarray:
    """Detecta el rostro principal.

    Las cédulas ecuatorianas pueden contener la fotografía principal y una
    segunda miniatura/imagen de seguridad. En ``document_mode`` no tratamos
    esa miniatura como una segunda persona: seleccionamos el rostro dominante.
    Para capturas de cámara sí exigimos una sola persona.
    """
    height, width = image.shape[:2]
    if width < 180 or height < 180:
        raise FacialVerificationError(f"La imagen de {source_label} tiene muy poca resolución.")

    detector = _detector()
    detector.setInputSize((width, height))
    _, faces = detector.detect(image)
    if faces is None or len(faces) == 0:
        raise FacialVerificationError(f"No se detectó un rostro en {source_label}.")

    faces = sorted(faces, key=_face_area, reverse=True)

    if document_mode:
        # Una cédula puede tener un retrato principal + miniatura de seguridad.
        # Si hay dos rostros de tamaño similar, sí lo consideramos ambiguo.
        if len(faces) > 1:
            primary_area = _face_area(faces[0])
            secondary_area = _face_area(faces[1])
            dominance = primary_area / max(secondary_area, 1.0)
            min_dominance = float(getattr(settings, "FACE_ID_PRIMARY_DOMINANCE", 1.8))
            if dominance < min_dominance:
                raise FacialVerificationError(
                    "No se pudo identificar con claridad la fotografía principal de la cédula. "
                    "Sube una imagen completa, recta y sin otras personas alrededor."
                )
        face = faces[0]
    else:
        if len(faces) > 1:
            raise FacialVerificationError("Debe aparecer una sola persona frente a la cámara.")
        face = faces[0]

    face_area = _face_area(face)
    image_area = float(width * height)
    if not document_mode and face_area / image_area < 0.075:
        raise FacialVerificationError("Acércate un poco más a la cámara.")
    return face


def _feature(image: np.ndarray, face: np.ndarray) -> np.ndarray:
    recognizer = _recognizer()
    aligned = recognizer.alignCrop(image, face)
    return recognizer.feature(aligned)


def _cosine(feature_a: np.ndarray, feature_b: np.ndarray) -> float:
    return float(_recognizer().match(feature_a, feature_b, cv2.FaceRecognizerSF_FR_COSINE))


def _yaw_proxy(face: np.ndarray) -> float:
    # YuNet: ojos en 4:8 y nariz en 8:10. El desplazamiento horizontal de la
    # nariz respecto al punto medio de los ojos sirve como señal simple para
    # el challenge-response de giro de cabeza.
    right_eye_x = float(face[4])
    left_eye_x = float(face[6])
    nose_x = float(face[8])
    eye_mid = (right_eye_x + left_eye_x) / 2.0
    eye_distance = max(abs(left_eye_x - right_eye_x), 1.0)
    return (nose_x - eye_mid) / eye_distance


def analyze_live_frame(*, frame_data_url: str, pose: str = "center", reference_yaw: float | None = None) -> LiveFaceProbeResult:
    """Analiza un frame temporal para el escaneo automático tipo Face ID.

    No almacena el frame. Solo devuelve si la posición del rostro es adecuada
    para la fase actual y una señal de giro aproximada.
    """
    raw = data_url_to_bytes(frame_data_url, max_bytes=2 * 1024 * 1024)
    image = _pil_to_cv(raw)
    height, width = image.shape[:2]
    face = _detect_face(image, source_label="la cámara", document_mode=False)

    x, y, w, h = map(float, face[:4])
    face_ratio = (w * h) / float(width * height)
    center_x = (x + w / 2.0) / float(width)
    center_y = (y + h / 2.0) / float(height)

    if face_ratio < float(getattr(settings, "FACE_AUTO_MIN_RATIO", 0.095)):
        return LiveFaceProbeResult(False, "Acércate un poco más.", 0.0, face_ratio)
    if face_ratio > float(getattr(settings, "FACE_AUTO_MAX_RATIO", 0.58)):
        return LiveFaceProbeResult(False, "Aléjate un poco para que se vea tu rostro completo.", 0.0, face_ratio)
    if abs(center_x - 0.5) > float(getattr(settings, "FACE_AUTO_CENTER_X", 0.18)) or abs(center_y - 0.48) > float(getattr(settings, "FACE_AUTO_CENTER_Y", 0.21)):
        return LiveFaceProbeResult(False, "Centra tu rostro dentro del óvalo.", 0.0, face_ratio)

    yaw = _yaw_proxy(face)
    center_limit = float(getattr(settings, "FACE_AUTO_CENTER_YAW", 0.12))
    side_limit = float(getattr(settings, "FACE_AUTO_SIDE_YAW", 0.16))

    if pose == "center":
        if abs(yaw) > center_limit:
            return LiveFaceProbeResult(False, "Mira directamente al frente.", yaw, face_ratio)
        return LiveFaceProbeResult(True, "Rostro centrado.", yaw, face_ratio)

    if pose == "side_any":
        if abs(yaw) < side_limit:
            return LiveFaceProbeResult(False, "Gira ligeramente la cabeza hacia un lado.", yaw, face_ratio)
        return LiveFaceProbeResult(True, "Primer giro detectado.", yaw, face_ratio)

    if pose == "side_opposite":
        if abs(yaw) < side_limit:
            return LiveFaceProbeResult(False, "Gira la cabeza hacia el lado contrario.", yaw, face_ratio)
        if reference_yaw is None or abs(reference_yaw) < 0.01:
            return LiveFaceProbeResult(False, "Mantén el rostro dentro del óvalo.", yaw, face_ratio)
        if yaw * reference_yaw >= -0.012:
            return LiveFaceProbeResult(False, "Ahora gira hacia el lado contrario.", yaw, face_ratio)
        return LiveFaceProbeResult(True, "Segundo giro detectado.", yaw, face_ratio)

    raise FacialVerificationError("La etapa de verificación facial no es válida.")


def verify_identity(*, identity_front, center_data_url: str, side_a_data_url: str, side_b_data_url: str) -> tuple[FacialVerificationResult, bytes]:
    """Compara cédula vs rostro y ejecuta una prueba de vida activa básica.

    Las tres capturas se obtienen automáticamente durante el escaneo. Las
    capturas laterales se procesan en memoria y NO se almacenan; únicamente se
    conserva la captura frontal como evidencia.
    """
    center_raw = data_url_to_bytes(center_data_url)
    side_a_raw = data_url_to_bytes(side_a_data_url)
    side_b_raw = data_url_to_bytes(side_b_data_url)

    id_image = image_field_to_cv(identity_front)
    center_image = _pil_to_cv(center_raw)
    side_a_image = _pil_to_cv(side_a_raw)
    side_b_image = _pil_to_cv(side_b_raw)

    id_face = _detect_face(id_image, source_label="la cédula", document_mode=True)
    center_face = _detect_face(center_image, source_label="la captura frontal")
    side_a_face = _detect_face(side_a_image, source_label="el primer giro")
    side_b_face = _detect_face(side_b_image, source_label="el segundo giro")

    id_feature = _feature(id_image, id_face)
    center_feature = _feature(center_image, center_face)
    side_a_feature = _feature(side_a_image, side_a_face)
    side_b_feature = _feature(side_b_image, side_b_face)

    match_score = _cosine(id_feature, center_feature)
    same_a = _cosine(center_feature, side_a_feature)
    same_b = _cosine(center_feature, side_b_feature)

    center_yaw = _yaw_proxy(center_face)
    side_a_yaw = _yaw_proxy(side_a_face)
    side_b_yaw = _yaw_proxy(side_b_face)
    side_span = abs(side_a_yaw - side_b_yaw)
    center_delta = max(abs(side_a_yaw - center_yaw), abs(side_b_yaw - center_yaw))
    liveness_score = min(1.0, max(0.0, (side_span + center_delta) / 0.55))

    min_same_person = float(getattr(settings, "FACE_LIVENESS_SAME_PERSON_THRESHOLD", COSINE_REVIEW_THRESHOLD))
    min_side_span = float(getattr(settings, "FACE_LIVENESS_SIDE_SPAN", 0.20))
    min_center_delta = float(getattr(settings, "FACE_LIVENESS_CENTER_DELTA", 0.10))
    liveness_passed = (
        same_a >= min_same_person
        and same_b >= min_same_person
        and side_span >= min_side_span
        and center_delta >= min_center_delta
    )

    verified_threshold = float(getattr(settings, "FACE_MATCH_THRESHOLD", 0.42))
    review_threshold = float(getattr(settings, "FACE_MATCH_REVIEW_THRESHOLD", COSINE_REVIEW_THRESHOLD))

    if not liveness_passed:
        status = "failed"
        liveness_status = "failed"
    elif match_score >= verified_threshold:
        status = "verified"
        liveness_status = "passed"
    elif match_score >= review_threshold:
        status = "review_required"
        liveness_status = "passed"
    else:
        status = "failed"
        liveness_status = "passed"

    return FacialVerificationResult(
        status=status,
        liveness_status=liveness_status,
        match_score=max(-1.0, min(1.0, match_score)),
        liveness_score=liveness_score,
    ), center_raw

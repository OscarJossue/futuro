FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpq5 \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt

RUN pip install --upgrade pip \
    && pip install -r /app/requirements.txt

COPY backend /app

# Verificamos que los modelos faciales hayan sido copiados correctamente.
# Ya NO se descargan durante el build de Docker.
RUN test -f /app/apps/contracts/face_models/face_detection_yunet_2023mar.onnx \
    && test -f /app/apps/contracts/face_models/face_recognition_sface_2021dec.onnx \
    && test "$(wc -c < /app/apps/contracts/face_models/face_detection_yunet_2023mar.onnx)" -gt 100000 \
    && test "$(wc -c < /app/apps/contracts/face_models/face_recognition_sface_2021dec.onnx)" -gt 1000000

COPY entrypoint.sh /app/entrypoint.sh

RUN chmod +x /app/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-"]
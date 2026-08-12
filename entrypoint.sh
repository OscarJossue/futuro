#!/bin/sh
set -e

if [ "${USE_SQLITE:-false}" != "true" ] && [ "${USE_SQLITE:-false}" != "True" ]; then
python - <<'PY'
import os
import time
import psycopg

host = os.getenv("POSTGRES_HOST", "db")
port = os.getenv("POSTGRES_PORT", "5432")
name = os.getenv("POSTGRES_DB", "navegare_crm")
user = os.getenv("POSTGRES_USER", "navegare_user")
password = os.getenv("POSTGRES_PASSWORD", "change_me")

for attempt in range(40):
    try:
        with psycopg.connect(host=host, port=port, dbname=name, user=user, password=password):
            print("PostgreSQL disponible")
            break
    except Exception as exc:
        if attempt == 39:
            raise
        print(f"Esperando PostgreSQL: {exc}")
        time.sleep(2)
PY
fi

mkdir -p /app/media /app/private_media

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    python manage.py migrate --noinput
    python manage.py collectstatic --noinput
fi

exec "$@"

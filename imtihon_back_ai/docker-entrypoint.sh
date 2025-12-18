#!/usr/bin/env sh
set -eu

# Run Alembic migrations before starting the app.
# We retry a few times because Postgres might not be ready when the container starts.

echo "[entrypoint] Running database migrations (alembic upgrade head)..."

attempts=30
sleep_s=2

while [ $attempts -gt 0 ]; do
  if alembic upgrade head; then
    echo "[entrypoint] Migrations applied."
    break
  fi
  attempts=$((attempts - 1))
  echo "[entrypoint] Alembic failed; retrying in ${sleep_s}s... (${attempts} attempts left)"
  sleep $sleep_s

  if [ $attempts -eq 0 ]; then
    echo "[entrypoint] Alembic migrations failed after retries." >&2
    exit 1
  fi
done

echo "[entrypoint] Starting gunicorn..."
exec gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8001


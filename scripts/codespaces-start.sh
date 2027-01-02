#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "Starting PostgreSQL..."
docker compose up -d db

echo "Waiting for PostgreSQL..."
python - <<'PY'
import socket
import time

deadline = time.time() + 90
while time.time() < deadline:
    try:
        with socket.create_connection(("127.0.0.1", 5432), timeout=2):
            print("PostgreSQL is ready.")
            break
    except OSError:
        time.sleep(2)
else:
    raise SystemExit("PostgreSQL did not become ready within 90 seconds.")
PY

echo "Applying database migrations..."
(cd backend && .venv/bin/alembic upgrade head)

echo "Starting FastAPI on port 8000..."
(cd backend && nohup .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 > ../backend/codespaces-api.log 2>&1 < /dev/null &)

echo "Starting Vite on port 5173..."
cd frontend
npm run dev -- --host 0.0.0.0

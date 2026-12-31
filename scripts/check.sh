#!/usr/bin/env bash
# Everything to run before calling a change finished. Needs PostgreSQL with the waremind and waremind_test databases.
set -euo pipefail
cd "$(dirname "$0")/../backend"
PY="${PYTHON:-.venv/bin/python}"
"$PY" -m pytest -q
"$PY" -m alembic check
cd ../frontend
npm run build
echo "All checks passed."

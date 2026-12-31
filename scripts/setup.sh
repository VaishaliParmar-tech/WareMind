#!/usr/bin/env bash
# First-time setup on Linux (Mint/Ubuntu) or a cloud workspace. Needs Python 3.11+, Node 20.19+ and PostgreSQL.
set -euo pipefail
cd "$(dirname "$0")/.."
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
if [ ! -f .env ]; then
  key=$(python3 -c "import secrets; print(secrets.token_urlsafe(48))")
  sed "s|^SECRET_KEY=.*|SECRET_KEY=$key|" .env.example > .env
fi
.venv/bin/alembic upgrade head
cd ../frontend
npm ci
echo "Done. See README.md to start the app."

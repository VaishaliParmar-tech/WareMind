#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "Installing WareMind backend dependencies..."
python -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt

echo "Installing WareMind frontend dependencies..."
cd frontend
npm ci
cd "$ROOT"

if [ ! -f backend/.env ]; then
  SECRET_KEY="$(python -c "import secrets; print(secrets.token_urlsafe(48))")"
  sed "s|^SECRET_KEY=.*|SECRET_KEY=$SECRET_KEY|" backend/.env.example > backend/.env
fi

echo "WareMind dependencies are installed."
echo "The PostgreSQL container starts when the Codespace starts."
echo "After setup, run database migrations and start the backend/frontend as described in README.md."

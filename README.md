# WareMind
Inventory and warehouse management. React + Vite + Tailwind, FastAPI, PostgreSQL.

**Live demo:** https://waremind-4vrd.onrender.com/ (free hosting, so the first load can take a minute)

**Working:** login and roles, warehouses, locations, products, stock actions, transfers, suppliers and purchase
orders, sales orders with reservation, part dispatch and part receipt, rejected goods, stock counts, write-off approval,
notifications, CSV reports, history with reversal, activity log, dashboard.
**Not built yet:** AI features, chatbot, integrations (see documentation/DEVELOPMENT_PROGRESS.md).

## Run it (Linux or a cloud workspace; not Windows 7)
1. PostgreSQL: `docker compose up -d db`, or install it and create user/database `waremind` (password `waremind`):

       sudo -u postgres psql -c "create user waremind password 'waremind' createdb"
       sudo -u postgres createdb -O waremind waremind
       sudo -u postgres createdb -O waremind waremind_test

2. `bash scripts/setup.sh`
3. Terminal 1: `cd backend && .venv/bin/uvicorn app.main:app --reload`
4. Terminal 2: `cd frontend && npm run dev`, then open http://localhost:5173
5. Choose "Create a new company account". The first user is the Admin.

First steps in the app: add a warehouse, then locations, then products, then receive stock.

## Run it on Windows 10 or 11
Install Python 3.11+ (tick "Add to PATH"), Node.js LTS and PostgreSQL 16. In "SQL Shell (psql)":

    create user waremind password 'waremind' createdb;
    create database waremind owner waremind;

First time only, in Command Prompt inside the project folder:

    cd backend
    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    copy .env.example .env
    python -c "import secrets; print(secrets.token_urlsafe(48))"
    notepad .env          (paste that text after SECRET_KEY= and save)
    .venv\Scripts\alembic upgrade head
    cd ..\frontend
    npm ci

Every time: one window `cd backend` then `.venv\Scripts\python -m uvicorn app.main:app --reload`,
a second window `cd frontend` then `npm run dev`. Open http://localhost:5173

## Tests
    bash scripts/check.sh

or only the backend tests:

    cd backend && .venv/bin/pytest -q
The test database (`waremind_test`) is ERASED on each run. With Docker create it once:
`docker compose exec db createdb -U waremind waremind_test`

Screen tests in a real browser: see `e2e/README.md`.
Putting it online: see `documentation/DEPLOYMENT.md`.

## Continuing with Claude
Upload the whole zip and say: "Read CLAUDE.md and continue from NEXT_STEPS.md."

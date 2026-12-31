---
name: add-module
description: Add a new business screen to WareMind (table, API, page) using the existing reusable pieces.
---
Read "Reuse before writing" in CLAUDE.md first.
1. Model in backend/app/models (use pk, org_fk, tenant, ref), then `alembic revision --autogenerate`; read the file.
2. Request shape in app/schemas; rules in app/services; thin endpoint in app/routers. Register a new router in main.py.
3. Lists: `Page`, `Size`, `matches()`, `paged()` from core/query.py; child rows with `with_lines()`.
4. Protect with `require("<permission>")`. New permission: add to services/accounts.py AND grant it to existing
   companies in the migration (see 0002).
5. Page in frontend/src/pages using useList, DataTable, Pager, CreateForm, Panel, LineItems, RowActions; add one line
   to routes/index.js.
6. Data with useGet, changes with usePost (handles retries and cache refresh).
7. Numbers for the top of the screen: one function in services/highlights.py.
8. Tests in backend/tests, including another organization and a user without permission; then `bash scripts/check.sh`.

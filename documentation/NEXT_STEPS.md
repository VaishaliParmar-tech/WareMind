# Next steps (updated 3 Jan 2027)

**3 Jan:** saving a warehouse or location opens a read-only preview with Back and Edit; codes have their own column
and can be edited; SKU shown read-only; no yellow underlines; money written "Rs"; new email design
(`services/alert_email.py`, not yet seen with the real Brevo service). Waiting for the owner to check it.

**2 Jan:** Warehouses page rebuilt (tabs, report tables, full-page forms, automatic codes). Waiting for the owner to check it.

**2 Jan (later):** product add/edit are full pages with tabs, SKU made by the server, optional usual place
(migration 0008, run `alembic upgrade head`), reports read on screen with a Download button.

**2 Jan (evening):** low-stock emails through Brevo (`services/alerts.py`, migration 0009). Off until BREVO_API_KEY
and ALERT_FROM_EMAIL are set. The owner has received an email from the live site.

**Now:** design round 1 is done (theme, sidebar, Dashboard, Warehouses). After the owner has checked it,
round 2: the other pages and the login page with a real app screenshot. Windows 10/11 run steps are in README (not tested on Windows).

## Where the project stands
All non-AI features are built (list in DEVELOPMENT_PROGRESS.md). Migrations 0001-0007.
29 Dec (later): Operations menu (Receipts, Deliveries, Transfers, Adjustments), stock report by product with
export, light and dark mode, "Overview" renamed to "Dashboard". The old "Move stock" screen is gone.
29 Dec: animations added; code cleaned up (shared query helpers, `useList`, `Panel`, long functions split,
reserving a sales order now takes a fixed number of queries). Backend and browser tests pass.

Not tested on real services: Docker image, Render, docker-compose, scripts/setup.sh, Codespaces, real phones.

## Next task
Deploy with DEPLOYMENT.md (the owner does the account steps), then check the live site.

## Waiting for the owner
- GitHub Actions (automatic checks on GitHub): later.
- AI features (forecasting, Stock Detective, What-if, camera audit, documents, chatbot, voice, external APIs).
- Batch and expiry-date tracking: not decided.
- No sample data button (decided).

## Warehouse and location plan (approved in phases)
Phase 1 DONE (30 Dec): honest used/free capacity, one low-stock rule everywhere, inactive warehouses not counted,
lists show warehouse with location, a waiting write-off blocks switching a location off.
Phase 2 DONE (30 Dec): summary for each warehouse (used/free, locations, products, stock value, address),
Capacity / Used / Available columns for locations, one Edit form each (`features/EditPlace.jsx`) instead of
the Rename and Capacity buttons, `GET /api/warehouses/summary`.
Phase 3 DONE (30 Dec): warehouse/location filters on History, Reports and Dashboard (`features/placeFilters.js`),
space-used panel on the Dashboard (`services/dashboard.py`), warehouse + location picker on Counts and purchase receiving.
Running low stays company-wide on the Dashboard: reorder points are per product, not per place.
Phase 4 (optional, migration 0010): choose a warehouse on a sales order.
Hierarchy stays Warehouse -> Location only.

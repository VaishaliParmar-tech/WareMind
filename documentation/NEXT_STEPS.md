# Next steps (updated 1 Jan 2027)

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
Phase 4 (optional, migration 0008): choose a warehouse on a sales order.
Hierarchy stays Warehouse -> Location only.

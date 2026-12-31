# Testing (29 Dec 2026)
Run everything: `bash scripts/check.sh`, then the screen tests (e2e/README.md).

## Automated: 72 tests in backend/tests, run on PostgreSQL 16, all passing
Stock flows, retries, simultaneous requests, rollback, reversal, append-only history, company isolation, permissions,
login and recovery-code limits, edit/deactivate rules, purchases, sales, prices, counts, capacity, CSV import.
test_code_shape.py keeps functions short and list helpers in one place.

## Migrations
Upgrade, downgrade, upgrade on an empty database; `alembic check` reports no differences.

## Screen tests (headless Chromium)
e2e/screens.py clicks through every screen and flow. e2e/phone.py checks every screen at 320, 360 and 768 px wide.

## Requests and queries (29 Dec, local machine)
Each screen makes 1-3 API requests on first visit and none when revisited. Reserving a 50-line sales order takes 11
database queries (it was 158). Many simultaneous users were not load-tested.

# WareMind: instructions for any Claude or developer continuing this project

WareMind is an inventory and warehouse management website: FastAPI + PostgreSQL (backend/), React + Vite +
Tailwind (frontend/). It is the owner's portfolio project.

## Read first, in this order
1. documentation/NEXT_STEPS.md (current state and next task)
2. "Reuse before writing" below
3. documentation/DECISIONS.md (do not undo these without asking the owner)

## Owner's wishes
- Reusable, lightweight code: extend the shared pieces, do not write a second version of anything.
- Small functions, well structured, cheap for the server. Few API calls.
- Plain, simple screens that work on phones. All forms share one theme.
- Build and test one step at a time; explain code so she can defend it in interviews.
- No AI or chatbot until she asks. Low-stock email (Brevo) was asked for on 2 Jan 2027. CI: .github/workflows/ci.yml.
- Structure is Warehouse -> Location only. No racks, shelves or bins.
- Her PC runs Windows 7: she runs the project in GitHub Codespaces.
- Never use company code or data.

## Reuse before writing

### Backend (backend/app)
| Need | Use |
|---|---|
| List with search and pages | core/query.py: `Page`, `Size`, `Search`, `matches()`, `paged()` |
| Count rows of this company | core/query.py: `count()` |
| Attach order lines to a list | routers/orders.py: `with_lines()` (one query for the page) |
| Change stock | services/stock.py: `post()` inside `commit_or_replay()` |
| Stock report, CSV reports, low stock, over capacity | services/reports.py |
| Numbers at the top of a screen | services/highlights.py: add one function to `PAGES` |
| Space and capacity | services/space.py, services/capacity.py |
| Order lines, create and edit | services/orders.py: `set_lines()` |
| Audit entry | services/catalog.py: `audit()`; services/orders.py: `log()` |
| Errors shown to the user | core/errors.py: `AppError`, `not_found()` |
| Permission | core/security.py: `require()` |

### Frontend (frontend/src)
| Need | Use |
|---|---|
| Read data / save data | api/hooks.js: `useGet`, `usePost` (retry key, messages, refresh), `useLookups` |
| Filtered, paged list | components/useList.js, with `FilterBar` (Filters.jsx), `DataTable`, `Pager` |
| Add or edit form | components/CreateForm.jsx (`CreateForm`, `Fields`) |
| Choose warehouse then location | components/PlacePicker.jsx |
| Product rows in a form | components/LineItems.jsx, ProductPicker.jsx |
| Rename, deactivate, delete buttons | components/RowActions.jsx |
| Stock in, out or between places | features/StockForm.jsx: pass `title` and `actions` |
| Receipts, deliveries, adjustments screen | features/OperationPage.jsx |
| History columns | features/movementColumns.jsx |
| Stock filters | features/stockFilters.js; `useFiltered` when two views share filters |
| Titled box, form buttons, row button | components/ui.jsx: `Panel`, `Disclosure`, `FormActions`, `RowButton` |
| Text and number display | components/ui.jsx: `money`, `qty`, `when`, `words`, `status`, `Field`, `ErrorText` |
| Pop-up message, "are you sure?" | features/feedback.jsx: `toast`, `confirmAction` |
| Motion (.page-in and .pop only) | index.css |
| Colours | tokens in tokens.css only (side, deep, signal, card, paper, rule, line, in, warn, out). Surfaces `bg-card`, headings `text-heading`, no hex in components |
| Status label, stat tile, red button | `status()` (.badge-*), `.tile`, `.btn-danger` |
| New screen | page in pages/, one line in routes/index.js |

## Rules that must not be broken
- Only backend/app/services/stock.py changes on_hand. Reservations (orders.py) change only `reserved`, under row locks.
- Balance, ledger, document update and audit log commit in ONE transaction.
- Every stock POST takes an Idempotency-Key.
- The ledger and audit log are append-only. Correct mistakes with a reversal or a new count.
- Every query filters by organization_id.
- Deactivate instead of delete once a record is used; refuse if stock or open work depends on it.
- Never query inside a loop over rows; fetch them in one query.
- Schema changes need a new Alembic migration; `alembic check` must be clean.
- Python functions stay under 40 lines (tests/test_code_shape.py fails otherwise).

## Before saying a task is done
    bash scripts/check.sh                 # backend tests, migration check, frontend build
    python e2e/screens.py && python e2e/phone.py     # app running; see e2e/README.md
Then update documentation/NEXT_STEPS.md, DEVELOPMENT_PROGRESS.md and any document the change affects.

## Skills
- .claude/skills/add-module: adding a screen with its API
- .claude/skills/change-stock: anything that moves or reserves stock

## Design (Hallmark redesign, round 1, 1 Jan 2027)
Flat surfaces, no shadows, no decorative animation. Figures use `.strip`/`.figure` (`Highlights` in components/ui.jsx).
Warehouses page (2 Jan 2027, owner's design): 4 figures, tabs Warehouses | Locations, one report table each
(`features/PlaceReports.jsx`); add and edit are full pages (`features/PlaceForms.jsx`), never in-place panels.
Warehouse and location codes are made by the server (WH-1, LOC-1) when the request has none.
Products (2 Jan): `features/ProductForm.jsx` full page; `products.location_id` is the usual place (null = default) and only
preselects StockForm. Reports: `features/ReportTable.jsx` shows `?preview=true` (100 rows). CSV import still requires a SKU.
Low-stock email: `core/email.py` (Brevo), `services/alerts.py` runs after POSTs on stock, orders and extras routers.
Saving a warehouse or location opens its read-only page (`features/PlacePreview.jsx`) with Back and Edit; codes are editable.
No yellow underlines (owner, 3 Jan). Money is written "Rs" because her Windows 7 fonts lack the rupee sign.
Email text and layout: `services/alert_email.py`.

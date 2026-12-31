# Decisions
| Decision | Reason |
| --- | --- |
| Warehouse -> Location only | Owner's choice |
| Ledger plus balance table | Fast reads and full history, checkable against each other |
| One base unit per product; unit locked after first use | Changing it would change the meaning of old quantities |
| One organization per user | Simple permissions |
| Composite keys with organization_id | Database blocks cross-company links |
| Deactivate, never delete | History must keep pointing at real records |
| Cannot deactivate while stock or open work exists | Stock must never be stranded |
| Transfer = create and ship in one step | No draft state needed yet |
| Count applies the difference, not the counted number | Keeps movements made after counting |
| Counts are blind | The counter cannot copy the system figure |
| Own count needs someone else, except Admin | A one-person company must still be able to approve |
| Reservation takes the fullest locations first, all or nothing | Simple and predictable |
| Reversing a receipt/dispatch updates its order | Order and stock stay in agreement |
| Counts and transfers cannot be reversed | Recount, or transfer back |
| Direct receive/dispatch allowed beside orders | Small businesses also have stock without paperwork |
| Lists paginated; one request per screen where possible; 30 s cache | Speed and few calls |

## Changes from the first database proposal
Only the columns needed so far were built: no unit price on order lines, no partial sales status, goods receipts
are posted immediately. Unbuilt tables: supplier_products, discrepancy_cases, approval_requests, notifications and
the AI tables. DATABASE_SCHEMA.md describes what really exists.

## Interface (27 Dec 2026)
Ink #17282d, signal yellow #f2b705 only for the main action, green/red only for stock in/out, Barlow type, square ruled
tables, no card grids. Tokens are in frontend/src/index.css.
Themes change only colour variables. Hidden menu screens stay reachable through search; permissions are unaffected.
Delete is allowed only for warehouses, locations, products and suppliers that were never used (foreign keys enforce it);
anything with history is deactivated. Users are only deactivated. Orders are cancelled, not edited or deleted.

## Orders, transfers and approvals (27 Dec 2026)
- Rejected goods never enter stock and stay outstanding on the purchase order.
- Goods lost in transit are recorded on the transfer line only; they already left the source, so stock is not moved again.
- Staff request write-offs; Manager or Admin approves. Only an Admin may approve their own request.
- Notifications are worked out from current data: no notification table, no read state, no polling.
- One server serves the website and the API in production, so no CORS setup is needed there.

## Warehouse capacity (27 Dec 2026, owner's rule)
- A warehouse's capacity is split between its locations; an automatic Main location holds what is not given away.
- A new location takes capacity from Main and is refused when not enough is free.
- Capacity limits stock (owner agreed 27 Dec). Each product has `space_per_unit` (default 1); used = sum of
  quantity x space. Same idea as the dimensionless "capacity key figure" in SAP EWM, chosen because weight and
  volume checks would need measurements for every product.
- Refused when it would overfill: opening stock, receipt, transfer receipt, customer return.
  Not refused: count corrections, reversals, a cancelled transfer going back (they record what is physically there).
- A transfer in transit does not hold space at the destination; the check happens on arrival.
- Warehouses created before this have no capacity until one is set.

## Default warehouse (28 Dec 2026, owner's request)
- Each company has one built-in Default warehouse with one Default location: unlimited, locked, preselected in forms
  (only the source in a transfer). Migration 0006 adds it to existing companies; their data is not moved.

## Five additions (28 Dec 2026)
- Recovery code instead of email reset: needs no mail service. Only the hash is stored, it works once, attempts are
  rate limited apart from log-in, and an admin's password reset removes it.
- CSV import only adds products. It never updates existing ones, and one bad row stops the whole file.
- Order prices are optional and stored on the order line, so later cost changes do not rewrite old orders.
- An over-full location is shown and reported, not blocked: counts record what is physically there.
- No sample data button (owner's choice).

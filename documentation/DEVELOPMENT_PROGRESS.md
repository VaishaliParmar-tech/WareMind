# Progress (26 Dec 2026)

## Completed and tested
- [x] Company registration, login, Admin / Manager / Staff permissions, adding users
- [x] Warehouses, locations, products: add, rename, deactivate with safety rules
- [x] Stock actions: opening, receive, dispatch, returns, damage, expiry, loss
- [x] Transfers with in-transit stock
- [x] Suppliers, purchase orders (approve, receive in parts, cancel)
- [x] Sales orders (reserve, dispatch, cancel)
- [x] Blind stock counts with approval
- [x] History with reversal, activity log, dashboard, low-stock list
- [x] Frontend for all of the above
- [x] Interface redesign (27 Dec): register-style tables, grouped menu, forms open on demand, phone layout
- [x] Users (role, deactivate, reset password), change own password
- [x] Full product edit, supplier edit and deactivate
- [x] Warehouse screen with contents per location, warehouse filter, transfer cancel
- [x] Colour themes, customisable side menu, global search, list filters, new login and register screens
- [x] Account menu, weekly chart, animations, pop-up messages, delete for unused records, screen highlights

- [x] Partial sales dispatch; partial and lost-in-transit transfer receipt
- [x] Rejected goods on receipt; editing draft purchase and sales orders
- [x] CSV reports; write-off approval; notifications
- [x] Searchable product picker; screen tests in e2e/; single-server build, Dockerfile, render.yaml


- [x] Warehouse summaries and one edit form for warehouses and locations (30 Dec)
- [x] Warehouse and location filters on History, Reports, Dashboard; space used on Dashboard (30 Dec)
- [x] Barcode search (lists, product picker, top search)
- [x] Over-capacity warning on Warehouses and in notifications
- [x] Product import from CSV (all rows or none)
- [x] Prices on purchase and sales orders, order totals, value of goods sent, prices in reports
- [x] Forgot password with a one-time recovery code (migration 0007)

- [x] Truck, forklift and conveyor animations removed at the owner's request (31 Dec); do not add them back

## Remaining (not AI)
- [ ] GitHub Actions (owner: later)
- [ ] Deploy to a real host (the owner's account is needed; see DEPLOYMENT.md)

## Later (only when the owner asks)
Forecasting, Stock Detective, What-if Simulator, camera audit, documents, chatbot, voice, external APIs.

## Known limits
- A person with no recovery code who forgets the password needs another admin to reset it. A company's only admin
  without a code has no way back, so the app reminds admins to create one.
- "Value of goods sent" does not subtract customer returns (returns are not linked to orders).
- Order prices have no tax, discount or currency choice (rupees only).
- Anyone can register a new company unless ALLOW_REGISTRATION=false.
- The login rate limit is held in memory, per server process.
- The login token is kept in browser localStorage; review before real use.
- If stock moves at a location between starting a count and counting it, the difference can be wrong. Recount.
- Reversing a transfer receipt is not offered; correct it with a stock count.
- The product picker searches the cached list; very large catalogues would need server search.
- Dockerfile and render.yaml have not been run on a real host.
- docker-compose.yml and scripts/setup.sh were written but not run.
- Batch and expiry-date tracking are not included (owner has not decided).

- [x] Warehouse capacity with automatic Main location (migration 0004)
- [x] Capacity limits incoming stock, space per unit (migration 0005)
- [x] Every screen checked at phone widths (e2e/phone.py)
- [x] Built-in Default warehouse, preselected in forms (migration 0006)
- [x] Operations menu: Receipts, Deliveries, Transfers, Adjustments, each with its own history
- [x] Stock report by product (cost, on hand, free to use, value, status), by location, and CSV export
- [x] Light and dark mode; menu groups fold; Overview renamed to Dashboard
- [x] Refined design system: teal and gold tokens, status badges, consistent borders and shadows
- [x] Warehouse phase 1: correct free capacity, consistent low stock and location counts, warehouse names in lists
- [x] Design round 1 (Hallmark): flat theme in tokens.css, new Dashboard order, warehouse space drawn to scale
- [ ] Design round 2: remaining pages and login
- [x] Preview pages for warehouses and locations, editable codes, read-only SKU, designed low-stock email

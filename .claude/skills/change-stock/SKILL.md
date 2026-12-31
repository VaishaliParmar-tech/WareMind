---
name: change-stock
description: Rules for any WareMind feature that moves, reserves or corrects stock.
---
- Build a list of `stock.Change` and call `stock.post` inside `stock.commit_or_replay`.
- Do not commit inside the action; commit_or_replay does it.
- Lock order: document row, then products/locations (share), then balances ordered by product, location.
- Call `stock.check_targets` so inactive or foreign records are refused.
- If it belongs to a document, link it on stock_transactions and decide what reversal does to the document.
- If it creates open work, add it to the deactivation checks in services/catalog.py.
- Tests: retry with the same key, concurrent requests, failure halfway, ledger equals balances.

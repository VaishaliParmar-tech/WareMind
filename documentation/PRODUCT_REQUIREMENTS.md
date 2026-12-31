# Requirements (the full target; see DEVELOPMENT_PROGRESS.md for what exists)
## Functional
- Multiple warehouses and locations; products, categories, units, suppliers
- Purchase orders, receipts, sales orders, dispatches, transfers, counts
- Reservations, in-transit stock, alerts, approvals, audit history
- Stock Detective, What-if Simulator, demand forecast, supplier risk, stockout risk, anomaly detection
- Damage detection by transfer learning, document extraction, semantic search
- Assistant with RAG and controlled tools, voice in Gujarati, Hindi, English

## Non-functional
- No silent stock overwrites; retries never double-post
- Role-based access; the assistant has no direct database access and asks before changing records
- No invented data or unverified model results; no company code or data
- Free or low-cost tools

# Architecture
```mermaid
flowchart LR
  UI[React + TanStack Query] -->|REST + JWT| R[FastAPI routers] --> S[Services] --> DB[(PostgreSQL)]
```
- backend/app: core (config, database, security, errors, query), models, schemas, routers (thin), services (rules,
  reports, highlights), ml (empty). The full list of shared pieces is in CLAUDE.md.
- frontend/src: api (client, hooks), components, features, pages, layouts, routes
- One modular app, no microservices. In development Vite forwards /api to port 8000.

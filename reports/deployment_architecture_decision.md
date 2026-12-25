# Deployment Architecture Decision

- **Selected Primary Architecture:** **Local Reproducible FastAPI + React/Vite + Read-Only DuckDB** (`scripts/start.ps1`) — zero data-redistribution risk, zero API cost, full offline functionality.
- **Container Option Prepared:** `Dockerfile` + `.dockerignore` + `compose.yaml` mounting `./data/processed:/app/data/processed:ro` at runtime (never embedding restricted datasets in image). *Docker CLI unavailable locally → container build/run **`NOT TESTED`**.*
- **Live Public Link Requirement Notice (AccioJob Round 2):** Public Round 2 rules mention a **live project link** alongside repo/doc submission. Before deploying publicly, confirm dataset-hosting permission, add auth/TLS/rate-limiting on FastAPI, and run `pip-audit` + `npm audit --omit=dev`.

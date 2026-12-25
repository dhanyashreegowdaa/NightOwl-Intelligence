# NightOwl Intelligence — Hosting & Public Deployment Evaluation (Task 3)

**Architecture:** Single-origin Docker container (`node:22-slim` builds React SPA → `python:3.14-slim` runs FastAPI serving `frontend/dist` + `/api/v1/*` with read-only DuckDB `96.01 MB`, `RESEARCH_PROVIDER=local`).  
**Hardening Applied This Session:**
- `api/services/analytics.py`: `_load_cost_sheet()` now falls back to documented public formula constants (`0.22`, `₹7`, `₹2,300`) when `data/raw/` is excluded — **verified `SIM_NO_RAW_OK`** (`−₹631,513.43`, `47.2186`).
- `api/main.py`: reads optional `CORS_ORIGINS` env var; mounts `frontend/dist/assets` and serves SPA fallback with strict `is_relative_to()` path-traversal guard (verified `/../.env` & `/%2e%2e/.env` return `index.html`, never secrets).
- `Dockerfile`: multi-stage build honoring `${PORT:-8000}`, matching Python `3.14`, excluding `data/raw/` and `.env`.

## Platform Comparison (Current Public Pricing / Limits)

| Platform | Free Tier | RAM (Free/Low) | Paid Minimum | Cold Start / Caveat | Fit for 96 MB DuckDB Single-Container |
| --- | --- | --- | --- | --- | --- |
| **Hugging Face Spaces (Docker)** | Yes *(may restrict raw Docker creation to Pro `$9/mo` on newer accounts)* | `16 GB RAM`, `2 vCPU` (free) | `$9/mo` Pro | Sleeps after `48h` idle | **Strongest RAM headroom** if Docker Space allowed on account |
| **Google Cloud Run** | Always-free quota (`2M` req/mo, vCPU/GiB-sec) | Configurable (`512 MB–4 GB+`, recommend `1 GB`) | Pay-per-use (~`$0–$3/mo` demo traffic) | Cold start ~2–6s; card required | **Best production reliability & HTTPS** before Dec 26 deadline |
| **Render** | Yes (`$0/mo` Hobby) | `512 MB` | `$7/mo` Starter (`512 MB`), `~$25/mo` (`1 GB`) | Free sleeps after `15m` idle; `512 MB` tight for pandas+sklearn+DuckDB | Good backup; monitor peak RAM on `512 MB` |
| **Railway** | `$1/mo` credit (`$5` 30-day trial) | `0.5 GB` free | `$5/mo` Hobby | Usage-billed per second | Very fast deploy via GitHub; watch trial credit |
| **Fly.io** | `$5/mo` credit (card required) | `256–512 MB` | Pay-as-you-go | Per-second billing + volume/egress fees | Good Docker support; extra CLI setup |

## Critical Data-Governance Gate (Do NOT Bypass)
- **Never commit or publicly host `data/raw/`** or expose raw customer/order rows via public API endpoints.
- **Before uploading `data/processed/nightowl.duckdb` (`96.01 MB`) to any cloud host**, verify whether AccioJob Round 2 permits hosting derived aggregate/cleaned tables in a live evaluation container.
  - Because `nightowl.duckdb` contains order-level cleaned records (no emails/phones, pseudonymous IDs), **do NOT bake it into a public Docker image or public GitHub repo**.
  - **Recommended Safe Pattern:** Keep the GitHub repo code-only (`data/raw/` & `*.duckdb` git-ignored), deploy into a **private cloud container/volume** accessed only via HTTPS aggregated API endpoints (`/api/v1/*`, zero row-level PII dumps, `RESEARCH_PROVIDER=local`).
  - **If hosting derived `nightowl.duckdb` is disallowed even privately:** switch the demo host to static pre-computed aggregate JSON/CSV reports (`reports/*.json`, `reports/*.csv`) — keeping real verified numbers with zero order-level data uploaded. (Requires explicit approval before changing deployment mode.)

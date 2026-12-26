# Final Deployment Readiness - NightOwl Intelligence

**Date:** 2026-12-26 · **Deadline:** **December 27, 2026, 11:59 PM IST** · **Required Uptime:** Through **January 31, 2027** (no login)  
**Local Docker Status:** **PASS** · **Public Cloud Deployment Status:** **NOT TESTED / BLOCKED** *(pending AccioJob ruling + user approval)*

---

## 1. Local Production Container Verification

| Check | Status | Actual Evidence |
| --- | --- | --- |
| Existing live container (`nightowl-intelligence-api-1`) | **PASS** | `Up 44 minutes (healthy)`, `127.0.0.1:8000->8000/tcp`, untouched |
| Live container RAM / CPU (`docker stats`) | **PASS** | **`138.6 MiB`** / `7.582 GiB` (`1.79%`) · plan `512 MB–1 GB` peak headroom |
| DuckDB warehouse size (`data/processed/nightowl.duckdb`) | **PASS** | **`100,675,584` bytes (`96.01 MB`)** |
| Clean rebuild (`nightowl-intelligence-api:rc3-check`) | **PASS** | Multi-stage `node:22-slim -> python:3.14-slim`, `13s` cached build, `vite build` `3.96s` |
| Dynamic `PORT` & `0.0.0.0` binding | **PASS** | Verified `PORT=9090` in ephemeral read-only `--rm` container; `CMD` binds `0.0.0.0:${PORT:-8000}` |
| Production React SPA serving & direct refresh | **PASS** | `12/12` SPA routes HTTP `200` inside `rc3-check` container |
| Backend API & read-only DuckDB | **PASS** | `/api/v1/health`: `status="ok"`, `duckdb_read_only=true`; `W9` filter `3946 = 1659 + 2287` |
| Embedded secrets / raw data / DuckDB check | **PASS** | `0` raw data, DuckDB, Parquet, or `.env` files inside image layers |

## 2. Railway Compatibility Summary (`docs.railway.com`)
- **Lowest Reliable Plan:** **Hobby (`$5/month`, includes `$5` usage credit)** — volume up to `5 GB` at `$0.15/GB-month`; metered RAM `~$10/GB-mo`, CPU `~$20/vCPU-mo`, egress `$0.05/GB`. Estimated cost `~$2.30–$4.15/mo` at `~200–300 MB` avg RAM + `1 GB` volume (fits inside `$5/mo` credit; verify at checkout).
- **Exact Build / Start / Health Config ([railway.json](../railway.json)):**
  - Builder: `DOCKERFILE` (`dockerfilePath: "Dockerfile"`)
  - Start Command: *blank* (uses Dockerfile `CMD`)
  - Health Check: `/api/v1/health` (`healthcheckTimeout: 120`)
  - Env Vars: `HOME=/tmp`, `RESEARCH_PROVIDER=local` (`PORT` injected automatically)
  - Persistent Volume Mount: **`/app/data/processed`** (`500 MB–1 GB`)

## 3. Authorized Alternatives & Blockers
1. **AccioJob Support Reply (Blocker):** Must confirm (a) custom React + FastAPI eligibility (Streamlit fallback preserved), and (b) permission to host derived `nightowl.duckdb` (`96.01 MB`) privately on a Railway volume.
2. **If `nightowl.duckdb` Hosting Is Disallowed:** Switch to **aggregate-only JSON/CSV deployment** using verified files in `reports/` (`0` order-level records, `0` synthetic values).
3. **If React + FastAPI Is Disallowed:** Deploy preserved Streamlit fallback (`app.py` + `pages/1–7_*.py` + `requirements.txt`).
4. **Public Cloud Billing Approval:** No paid service created without explicit approval.

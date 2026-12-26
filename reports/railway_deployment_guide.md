# Railway Deployment Plan & Checklist - NightOwl Intelligence

**Source Repo:** `https://github.com/dhanyashreegowdaa/NightOwl-Intelligence` (`main` @ `fafda50`, `v1.0.0-rc.2`)  
**Status:** Prepared locally only - **NOT deployed, NO subscription purchased, NO data uploaded.**

---

## 1. Existing Container Verification (Already Railway-Ready)

| Requirement | Verified Configuration | Status |
| --- | --- | --- |
| Dynamic `PORT` | `Dockerfile` CMD: `sh -c "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"` | **READY** |
| Bind `0.0.0.0` | Confirmed in `Dockerfile` CMD | **READY** |
| Production React SPA | Multi-stage build (`node:22-slim` -> `frontend/dist`) served by FastAPI with `is_relative_to()` traversal guard | **READY** |
| Health check | `GET /api/v1/health` (unauthenticated, returns HTTP `200` + `status`/`duckdb_exists`) | **READY** |
| Local DB mount | `compose.yaml`: `./data/processed:/app/data/processed:ro` (`read_only: true` rootfs) | **READY** |
| Hardcoded DB path | `api/services/analytics.py:36`: `/app/data/processed/nightowl.duckdb` | **MUST MOUNT `/app/data/processed`** |
| Secrets / raw data | `data/raw/`, `*.duckdb`, `*.parquet`, `.env` excluded from Git & Docker layers | **READY** |

**Important Health Check Caveat:** `GET /api/v1/health` returns HTTP **`200`** with `{"status": "degraded", "duckdb_exists": false}` if `nightowl.duckdb` is missing on the volume. After deploying, verify **JSON `status == "ok"` and `duckdb_exists == true`**, not just HTTP `200`.

---

## 2. Measured Resource & Storage Requirements

| Resource | Measured Local Value | Recommended Railway Allocation |
| --- | ---: | --- |
| Docker image size (`nightowl-intelligence-api:latest`) | `1.35 GB` | Standard container image |
| Live RAM (idle/serving) | **`139 MiB`** | Plan for **`512 MB - 1 GB` peak** during concurrent Forecast/SLSQP/Shapley queries |
| Live CPU (idle) | **`0.39%`** | Shared vCPU (`0.5 - 1 vCPU` bursts) |
| DuckDB warehouse (`nightowl.duckdb`) | **`96.01 MB`** (`100,675,584` bytes) | **`500 MB - 1 GB` persistent volume** at `/app/data/processed` |

---

## 3. Public API Privacy Audit (`48` Routes)

- Audited all routes in `api/routers/endpoints.py` and SQL queries in `api/services/`.
- **Aggregate-only responses:** Overview, financials, markets, operations, experiment tests, forecasts, optimizer, CFO memo, Q1-Q12 answers, decision intelligence, and research answers.
- **`customer_id` usage:** Only inside `GROUP BY customer_id` / `COUNT(*)` SQL aggregations (`api/services/analytics.py:313,584,594`) - **never serialized in API JSON**.
- **No PII / raw-order dumps / arbitrary NL-to-SQL.**
- **Note:** `CORS_ORIGINS` defaults to localhost only; same-origin serving (`https://<app>.up.railway.app`) requires no CORS changes.

---

## 4. Current Railway Pricing & Lowest Suitable Plan

*(Based on current public Railway pricing; verify at checkout before subscribing.)*

| Plan | Base Fee (includes usage credit) | Metered Rates | Est. Demo Monthly Cost |
| --- | --- | --- | --- |
| **Free / Trial** | `$5` 30-day trial, then `$1/mo` credit | Same metered rates; `0.5 GB` cap | Exhausts `$1/mo` quickly if running 24/7 |
| **Hobby (Recommended Lowest Reliable)** | **`$5 / month`** *(includes `$5` credit)* | RAM `~$10/GB-mo` · CPU `~$20/vCPU-mo` · Volume `$0.15/GB-mo` · Egress `$0.05/GB` | **`~$2.30 - $4.15 / mo`** *(fits inside `$5` credit at `~200-300 MB` avg RAM + `1 GB` volume)* |
| **Pro** | `$20 / month` *(includes `$20` credit)* | Same metered rates | Overkill for single-judge demo |

---

## 5. Exact Railway Settings

- **Builder:** `DOCKERFILE` (`railway.json` sets `dockerfilePath: "Dockerfile"` and `healthcheckPath: "/api/v1/health"`)
- **Start Command:** Leave blank (uses Dockerfile `CMD`: `sh -c "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"`)
- **Volume Mount Path:** **`/app/data/processed`** (`500 MB - 1 GB`; **never** bake `nightowl.duckdb` into Git or Dockerfile)
- **Environment Variables:**
  ```text
  HOME=/tmp
  RESEARCH_PROVIDER=local
  ```
  *(Railway injects `PORT` automatically. Do **not** set `RESEARCH_API_KEY` unless explicitly opting into a paid external LLM.)*
- **Optional (only if hosting frontend on a separate domain):** `CORS_ORIGINS=https://your-frontend-domain`

---

## 6. Deployment & Database Upload Procedure *(Run Only After Approval)*

1. **Pre-requisite Gate:** Confirm AccioJob Round 2 permits hosting derived `nightowl.duckdb` (`96.01 MB`, cleaned order-level records, zero emails/phones/names) on a private cloud volume behind aggregate-only HTTPS endpoints. *(If disallowed, switch to a static aggregate-JSON demo fallback instead.)*
2. **Create Railway Project & Service:**
   - Connect GitHub repo `https://github.com/dhanyashreegowdaa/NightOwl-Intelligence` (branch `main`).
   - Railway auto-detects `railway.json` + `Dockerfile`.
   - Set environment variables: `HOME=/tmp`, `RESEARCH_PROVIDER=local`.
3. **Provision Persistent Volume & Upload `nightowl.duckdb` (Never via Git!):**
   - In Railway Dashboard (or CLI): add a volume mounted at **`/app/data/processed`**.
   - Using Railway CLI (after `railway login` and `railway link`):
     ```powershell
     railway volume files upload .\data\processed\nightowl.duckdb /app/data/processed/nightowl.duckdb
     railway volume files list /app/data/processed
     ```
     *(Or use interactive `railway volume browse /` if preferred.)*
4. **Generate Public HTTPS Domain:**
   - Service -> Settings -> Networking -> **Generate Domain** (targets injected `$PORT`).
5. **Post-Deploy Verification (Fresh Browser + CLI):**
   - `GET https://<domain>/api/v1/health` -> verify **`status: "ok"`** AND **`duckdb_exists: true`** AND **`duckdb_read_only: true`**.
   - Open `/` and hard-refresh `/financials`, `/markets`, `/experiment`, `/optimizer`, `/forecasting`, `/decision-intelligence`, `/research`, `/cfo-memo`.
   - Verify exact numbers: `316,981` cleaned orders, `29,343` night orders, `-₹6,31,513.43` post-fixed CM (`Scenario A`).
   - Run one Research query + `"DROP TABLE orders"` security test.
   - Check mobile width (`390px`), `0` console errors, `0` failed network requests.

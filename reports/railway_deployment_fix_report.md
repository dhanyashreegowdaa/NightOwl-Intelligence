# Railway Deployment Fix & Production Validation Report

**Project:** NightOwl Intelligence  
**Date:** 2026-12-26  
**Status:** **`CONDITIONALLY READY`** — Local fix and production container validation **PASS**; GitHub push and public Railway deployment **NOT EXECUTED** (awaiting user approval & AccioJob DB/framework ruling).

---

## 1. Minimum Necessary Fix

Only `Dockerfile` lines 21–22 were modified (`1 insertion, 2 deletions`). No application logic, SQL queries, API contracts, frontend design, raw datasets, or final PDF files were altered.

```diff
 COPY requirements-api.txt .
-RUN --mount=type=cache,target=/root/.cache/pip \
-    pip install --retries 10 --timeout 60 -r requirements-api.txt
+RUN pip install --no-cache-dir --retries 10 --timeout 60 -r requirements-api.txt
```

### Why This Option Beats Adding a Hardcoded Cache `id=`
- **Portable across platforms:** Works identically on Railway, Render, Google Cloud Run, Fly.io, CI runners, and local Docker Desktop without coupling the repo to a Railway-specific service ID.
- **Leaner final image:** `--no-cache-dir` prevents pip wheel caches from persisting in the runtime layer.
- **Preserves network resilience:** Retains `--retries 10 --timeout 60` for reliable package downloads during cloud builds.

Post-fix `Dockerfile` verification:
- `bytes=1135`, `BOM=False`, `CRLF=0`, `non_ascii=0`, `mount_flags=0`, `railway.json` valid JSON.

---

## 2. Executed Validation Results

| Verification Check | Status | Actual Evidence |
| --- | --- | --- |
| Clean Docker image build (`nightowl-intelligence-api:railway-fix`) | **PASS** | Exit code `0` in `2m0s`; `pip install --no-cache-dir --retries 10 --timeout 60 -r requirements-api.txt` succeeded; image size `1,026,703,248` bytes (~`979.1 MiB` uncompressed) |
| Dynamic `PORT=9090` & `0.0.0.0` binding (`with_db` ephemeral `--rm`) | **PASS** | `/api/v1/health` HTTP `200`: `{"status":"ok","duckdb_exists":true,"duckdb_read_only":true,"analysis_period_start":"2026-08-03","analysis_period_end":"2026-11-22","raw_files_verified":true,"data_mode":"historical_snapshot"}` |
| Read-only DuckDB analytical reconciliation (`with_db`) | **PASS** | `delivered_orders_16wk=316981`, `selected_orders=173726`, `night_orders=29343`, `day_orders=144383`, `night_cm_before_store=1429286.57`, `night_fixed_store_costs=2060800.00`, `night_cm_after_store=-631513.43`, `orders_per_store_night=32.75`, `break_even_orders_continuous=47.22`, `break_even_orders_rounded=48` |
| Global Week + Experiment Group filters (`with_db`, `2026-09-28..2026-10-04`) | **PASS** | `filters` returned `16` weeks; Week 9 `all=3946` (`opsn=35.23`), `control=1659` (`opsn=None`), `free_delivery=2287` (`opsn=None`); `1659 + 2287 = 3946` |
| Direct SPA route serving & refresh (`with_db`) | **PASS** | `12/12` routes returned HTTP `200`: `/`, `/financials`, `/markets`, `/customers`, `/experiment`, `/scenarios`, `/optimizer`, `/forecasting`, `/decision-intelligence`, `/research`, `/answers`, `/cfo-memo` |
| Missing-database behavior (`without_db`, `PORT=9091`) | **PASS (documented)** | `/api/v1/health` returns HTTP `200` with `{"status":"degraded","duckdb_exists":false}`; `/api/v1/overview` returns HTTP `500` (`Internal Server Error`, `FileNotFoundError` in `_connect_ro()`); `/` and `/cfo-memo` return HTTP `200` (SPA serves cleanly) |
| Image layer data & secret audit | **PASS** | `0` `.duckdb*`, `.parquet`, `.env`, or `data/raw*` files inside `/app` |
| Tracked files & `git diff` security scan | **PASS** | `457` tracked files, `0` restricted files tracked, `0` secret regex hits in `git diff` |
| Full backend Pytest suite | **PASS** | `151 passed, 1 benign StarletteDeprecationWarning in 73.21s` |
| Frontend TypeScript, Vitest & production build | **PASS** | `tsc --noEmit` `0` errors; Vitest `15/15` passed (`15.34s`, `4` test files); `vite build` succeeded (`10.78s`, entry `97.44 kB`, ECharts `641.31 kB`) |
| Final PDF integrity (`submission/NightOwl_Intelligence_Final_Report.pdf`) | **PASS** | Unchanged; SHA-256 `74F334A774567AA39F0BA575C467F3FAE00F21CC3738EFB412B9C657B0F17A8F` |
| GitHub push to `origin/main` | **NOT TESTED** | Held pending user approval |
| Public Railway cloud deployment & live HTTPS check | **NOT TESTED** | Held pending push + Railway deploy + AccioJob DB hosting confirmation |

> **Important operational note on `/api/v1/health`:** Because `/api/v1/health` returns HTTP `200` with `"status": "degraded"` when `/app/data/processed/nightowl.duckdb` is absent, Railway's HTTP healthcheck can turn green even before the database is uploaded. Always inspect the JSON body (`"status": "ok"` and `"duckdb_exists": true`) after deployment.

---

## 3. Compliance, Database & Fallback Options

- **Excluded from Git & Docker:** `data/raw/`, `data/processed/nightowl.duckdb` (`100,675,584` bytes / `96.01 MB`), `*.parquet`, `.env`, and `submission/` are excluded from the container image (`.dockerignore`), and raw/DB/secret files are excluded from Git (`.gitignore`).
- **Authorized DB hosting pending:** Do not upload `nightowl.duckdb` to Railway until AccioJob confirms derived database hosting on a private persistent volume is permitted.
- **If external DB hosting is disallowed:** Implement a read-only aggregate-only deployment mode backed strictly by verified pre-aggregated JSON/CSV outputs in `reports/` (`0` order-level rows, `0` synthetic values). Note that interactive filter combinations requiring order-level SQL would need to be disabled or limited to precomputed slices in that mode.
- **If React + FastAPI is disallowed:** Deploy the preserved Streamlit fallback (`app.py`, `pages/`, `requirements.txt`).

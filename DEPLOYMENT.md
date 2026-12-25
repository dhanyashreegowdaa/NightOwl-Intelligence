# NightOwl Intelligence — Deployment & Hosting Assessment

**Status:** Verified for **local competition demonstration** (`127.0.0.1:8000` + `localhost:5173`). **NOT deployed publicly** (requires explicit approval, data-redistribution verification, and authentication controls).

## 1. Runtime & Resource Footprint
- **Backend:** Python `3.14.0`, FastAPI `0.168.4`, Uvicorn `0.58.0`, DuckDB `2.0.1`, NumPy/Pandas/SciPy/Scikit-learn/Statsmodels.
- **Database & Artifacts:** `data/processed/` (`162.15 MB`, `nightowl.duckdb` + 27 Parquet files); read-only analytical access.
- **Frontend:** Node.js `v22.19.0`, static Vite production build (`frontend/dist/`, `1.73 MB`).
- **Memory Estimate:** ~500 MB–1 GB RAM for local single-user DuckDB + SciPy solver workload (no multi-user load test executed).

## 2. Hosting Options Evaluated

| Option | Fit | Requirements / Caveats |
| --- | --- | --- |
| **Local Windows / Laptop Demo (Recommended)** | **BEST** | Zero data-sharing risk; runs offline in `RESEARCH_PROVIDER=local` mode via `.\start_app.ps1`. |
| **Private Containerized Deployment (Docker)** | Conditional | Requires adding `fastapi`/`uvicorn`/`pydantic`/`httpx` to `requirements.txt`, mounting read-only `nightowl.duckdb`, adding authentication + TLS reverse proxy, and verifying dataset hosting permission. |
| **Streamlit Cloud / Public PaaS** | **Blocked unless authorized** | `data/raw/README.md` grants no public redistribution license for Zippto competition data; also lacks API authentication on FastAPI endpoints. |

## 3. Pre-Deployment Checklist (Before Any Public Hosting)
1. Confirm written permission to host derived/aggregated metrics or database tables.
2. Verify clean-environment `pip install -r requirements.txt` and run `pip-audit` + `npm audit --omit=dev` on a networked host.
3. Add authentication, HTTPS/TLS termination, rate limiting, and restrictive production CORS origins.
4. Configure secrets via platform secret manager — never commit `.env`.

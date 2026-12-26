# Final Deployment Instructions - Verified Against Official Railway Docs

**Local Container:** `nightowl-intelligence-api-1` preserved running & healthy (`http://127.0.0.1:8000`).  
**Cloud Status:** **NOT DEPLOYED** — awaiting AccioJob response (React+FastAPI eligibility & derived `nightowl.duckdb` hosting permission) and user billing approval.  
**Required Uptime Window:** Without login until **January 31, 2027** (~36 days from Dec 26, 2026).

---

## Verified Railway Official Documentation Details (`docs.railway.com`)

- **Hobby Plan:** **`$5/month`** flat base fee, includes **`$5/month` usage credit** covering CPU, RAM, volumes, and egress up to `$5`.
- **Volume Limits (Hobby):** Up to **`5 GB`** per volume/service.
- **Volume Storage Pricing:** **`$0.15 / GB-month`** (`$0.00000006 / GB-sec`).
- **Metered Compute (Railway public pricing):** RAM `~$10/GB-month`, CPU `~$20/vCPU-month`, egress `$0.05/GB`.
  - Measured local RAM: **`139 MiB`** idle/serving (`512 MB–1 GB` peak headroom recommended); `nightowl.duckdb` = **`96.01 MB`**.
  - Estimated monthly cost at `~200–300 MB` avg RAM + `1 GB` volume ≈ **`$2.30–$4.15/month`** (fits inside `$5/mo` Hobby credit unless sustained RAM/traffic spikes).
- **Supported Database Provisioning (Never Commit DB to Git):**
  - Mount a Railway **Persistent Volume** at **`/app/data/processed`** (matches `api/services/analytics.py:36`).
  - Upload directly via official Railway CLI (`railway login` + `railway link` first):
    - **Non-interactive upload:** `railway volume files upload ./local/nightowl.duckdb /app/data/processed/nightowl.duckdb`
    - **Verify:** `railway volume files list /app/data/processed`
    - **Interactive TUI:** `railway volume browse /`
    - *(Alternative: SFTP/SCP via Railway SSH, or `railway volume files download`/`delete` for management.)*
  - **Important:** Files baked into a volume path at Docker build time do **not** persist after mounting a volume — always upload *after* provisioning the volume.

---

## Option A - Primary Plan: Railway (React + FastAPI + Read-Only DuckDB)

```powershell
# 1. After approval: commit & push targeted corrections + final PDF + railway.json
git add api/ frontend/ src/forecasting/ tests/test_api.py railway.json submission/NightOwl_Intelligence_Final_Report.pdf reports/
git commit -m "Submission: global Week/Arm filters, 28d forecast, compliance & final PDF"
git push origin feat/phase-6c-institutional-ux:main

# 2. Railway Dashboard: New Project -> Deploy from GitHub Repo -> dhanyashreegowdaa/NightOwl-Intelligence (main)
#    Builder: DOCKERFILE (auto-detected via railway.json; healthcheckPath: /api/v1/health)
#    Env Vars: HOME=/tmp  and  RESEARCH_PROVIDER=local  (PORT injected automatically by Railway)
#    Volume: Mount Path = /app/data/processed (500 MB - 1 GB)

# 3. Upload nightowl.duckdb (ONLY after AccioJob permits hosting derived DB!)
railway login
railway link
railway volume files upload .\data\processed\nightowl.duckdb /app/data/processed/nightowl.duckdb
railway volume files list /app/data/processed

# 4. Settings -> Networking -> Generate Domain (HTTPS)
# 5. Verify JSON health (HTTP 200 alone is insufficient - status MUST be "ok" AND duckdb_exists MUST be true!):
Invoke-RestMethod "https://<your-app>.up.railway.app/api/v1/health" | ConvertTo-Json
```

## Option B - Aggregate-Data Fallback (If Hosting `nightowl.duckdb` Is Disallowed)
Serve verified aggregate JSON/CSV reports (`reports/*.json`, `reports/*.csv`) directly with zero order-level database upload and zero synthetic data. *(Requires explicit approval before switching runtime data loaders.)*

## Option C - Streamlit Fallback (If React + FastAPI Is Disallowed)
Use legacy `app.py` + `pages/1–7_*.py` with `requirements.txt` (`streamlit run app.py --server.address 0.0.0.0 --server.port ${PORT:-8501} --server.headless true`) and mount `/app/data/processed` identically (or host privately only if data-mounting rules allow; never commit `data/raw/` or `nightowl.duckdb` to public GitHub).

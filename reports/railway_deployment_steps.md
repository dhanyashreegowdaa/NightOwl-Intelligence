# Railway Deployment Steps - NightOwl Intelligence

**Status:** Instructions verified against `docs.railway.com` — **NOT EXECUTED** (awaiting AccioJob DB hosting permission and your billing approval).

## Step 1 — Push Approved Release Files to GitHub `main`
```powershell
git add api/ frontend/ src/forecasting/ tests/test_api.py railway.json submission/NightOwl_Intelligence_Final_Report.pdf submission/submission_manifest.json reports/
git commit -m "Release: global Week/Arm filters, 28d forecast, final PDF & compliance reports"
git push origin feat/phase-6c-institutional-ux:main
```
*(This also creates your **public PDF report URL** on GitHub: `https://github.com/dhanyashreegowdaa/NightOwl-Intelligence/blob/main/submission/NightOwl_Intelligence_Final_Report.pdf`.)*

## Step 2 — Create Railway Service (Hobby Plan: `$5/mo`, incl. `$5` credit)
1. Sign in to Railway and create **New Project → Deploy from GitHub Repo**.
2. Select **`dhanyashreegowdaa/NightOwl-Intelligence`**, branch **`main`**.
3. Railway auto-reads [railway.json](../railway.json) (`builder: DOCKERFILE`, `dockerfilePath: Dockerfile`, `healthcheckPath: /api/v1/health`, `healthcheckTimeout: 120`). Leave Start Command blank.
4. Set **Environment Variables**:
   - `HOME=/tmp`
   - `RESEARCH_PROVIDER=local`
   - *(Leave `PORT` unset — Railway injects it automatically. Do NOT set `RESEARCH_API_KEY` unless opting into paid external LLM calls.)*

## Step 3 — Provision Persistent Volume & Upload `nightowl.duckdb` *(Never via Git!)*
*(Execute ONLY after AccioJob confirms derived `nightowl.duckdb` may be hosted privately.)*
1. In Railway Dashboard → Service → **Add Volume** → Mount Path: **`/app/data/processed`** (`500 MB–1 GB`).
2. Upload locally via official Railway CLI:
   ```powershell
   railway login
   railway link
   railway volume files upload .\data\processed\nightowl.duckdb /app/data/processed/nightowl.duckdb
   railway volume files list /app/data/processed
   ```
   *(Alternative interactive TUI: `railway volume browse /`.)*

## Step 4 — Generate Public HTTPS Domain & Verify (Through Jan 31, 2027)
1. Service → Settings → Networking → **Generate Domain**.
2. Verify JSON health (HTTP `200` alone is NOT enough — `status` must be `"ok"` and `duckdb_exists` must be `true`!):
   ```powershell
   Invoke-RestMethod "https://<your-app>.up.railway.app/api/v1/health" | ConvertTo-Json
   ```
3. Verify in an incognito browser:
   - `/` loads with `316,981`, `29,343`, `−₹6,31,513.43` (no login required).
   - Change **Week** to `Wk 9` and **Arm** to `Control` → verify `1,659` night orders & single-arm pro-rata disclosure.
   - Hard-refresh `/financials`, `/markets`, `/experiment`, `/optimizer`, `/forecasting`, `/decision-intelligence`, `/research`, `/cfo-memo`.
   - Test `"DROP TABLE orders"` security guardrail on `/research`.
   - Check mobile width (`390px`), `0` console errors, `0` failed network requests.

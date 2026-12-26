# Final Cloud Deployment Checklist — Railway (12-Step Guide)

**Project:** NightOwl Intelligence  
**GitHub Repo:** `https://github.com/dhanyashreegowdaa/NightOwl-Intelligence` (branch: `main`)  
**Railway Project / Service:** `jubilant-contentment` / `NightOwl-Intelligence`  
**Competition Deadline:** **December 27, 2026, 11:59 PM IST**  
**Required Public Uptime:** Through **January 31, 2027** (no login required)

> **Before Step 5 (uploading `nightowl.duckdb`):** Confirm with AccioJob that hosting the derived `nightowl.duckdb` (`96.01 MB`, no raw CSVs) on a private Railway persistent volume is permitted. Never commit or upload `data/raw/` or `.env` secrets.

---

## 12-Step Beginner-Friendly Deployment Guide

1. **Review & commit the Dockerfile fix locally** (do NOT include raw data or `.duckdb`):
   ```powershell
   git status
   git diff Dockerfile
   git add Dockerfile reports/railway_build_failure_root_cause.md reports/railway_deployment_fix_report.md reports/final_cloud_deployment_checklist.md
   git commit -m "Fix: remove BuildKit cache mount missing id for Railway validation"
   ```

2. **Push the approved commit to GitHub `main`:**
   ```powershell
   git push origin HEAD:main
   ```
   Wait 5–10 seconds and confirm the updated `Dockerfile` appears on GitHub at `main` (line 21 should read `RUN pip install --no-cache-dir --retries 10 --timeout 60 -r requirements-api.txt`).

3. **Open your Railway service:**
   Log in to Railway → project **`jubilant-contentment`** → service **`NightOwl-Intelligence`**.

4. **Confirm Railway service settings** (should match [railway.json](../railway.json)):
   - **Source Repo:** `dhanyashreegowdaa/NightOwl-Intelligence`
   - **Branch:** `main`
   - **Builder:** `DOCKERFILE`
   - **Dockerfile Path:** `Dockerfile`
   - **Start Command:** *leave blank* (uses Dockerfile `CMD`)
   - **Healthcheck Path:** `/api/v1/health`
   - **Healthcheck Timeout:** `120`

5. **Confirm environment variables** (Service → **Variables**):
   - `HOME=/tmp`
   - `RESEARCH_PROVIDER=local`
   - Leave `PORT` **unset** (Railway injects `PORT` dynamically).
   - Do **not** add `RESEARCH_API_KEY` unless you intentionally enable a paid external LLM.

6. **Trigger or watch the deployment build:**
   Click **Deploy** (or let auto-deploy start from the push). Confirm the log passes `unpacking archive` with **no** `dockerfile invalid` error, runs `npm run build` and `pip install --no-cache-dir`, and starts `uvicorn api.main:app --host 0.0.0.0 --port ${PORT}`.

7. **Attach a persistent volume at `/app/data/processed`:**
   Service → **Volumes** → confirm or add a volume (`500 MB–1 GB`) mounted at **`/app/data/processed`**.

8. **Upload `nightowl.duckdb` via Railway CLI** *(only after DB hosting permission is confirmed)*:
   ```powershell
   railway login
   railway link
   railway volume files upload .\data\processed\nightowl.duckdb /app/data/processed/nightowl.duckdb
   railway volume files list /app/data/processed
   ```
   Verify `nightowl.duckdb` shows **`100,675,584` bytes (`96.01 MB`)**, then **Restart** the Railway service if it booted before the upload completed.

9. **Generate a public HTTPS domain:**
   Service → **Settings → Networking → Generate Domain**. Copy the `https://<your-app>.up.railway.app` URL.

10. **Verify `/api/v1/health` JSON body (do NOT rely on HTTP `200` alone):**
    ```powershell
    Invoke-RestMethod "https://<your-app>.up.railway.app/api/v1/health" | ConvertTo-Json
    ```
    Required fields:
    - `"status": "ok"` *(NOT `"degraded"`)*
    - `"duckdb_exists": true` *(NOT `false`)*
    - `"duckdb_read_only": true`

11. **Perform end-to-end incognito & mobile checks (no login):**
    - Open `https://<your-app>.up.railway.app/` in an incognito window. Confirm baseline KPIs: `316,981` delivered orders, `29,343` night orders, `−₹6,31,513.43` post-fixed CM (Scen A).
    - Select **Week 9** (`2026-09-28` to `2026-10-04`) and switch **Experiment Group** between `All` (`3,946`), `Control` (`1,659`), and `Free Delivery` (`2,287`) — confirm single-arm pro-rata disclosure appears.
    - Hard-refresh key routes: `/financials`, `/markets`, `/experiment`, `/optimizer`, `/forecasting`, `/decision-intelligence`, `/research`, `/answers`, `/cfo-memo`.
    - Test `DROP TABLE orders` guardrail on `/research` (must refuse safely).
    - Check at mobile width (`390px`), `0` console errors, `0` failed network requests.

12. **Confirm billing & uptime plan through January 31, 2027:**
    - Current trial: **`$4.99` or 30 days remaining** — which may expire **before January 31, 2027**.
    - Upgrade to **Hobby (`$5/month`, includes `$5` usage credit)** before the trial lapses if you want uninterrupted public uptime through January 31, 2027 (estimated `~$2.30–$4.15/mo` at `~200–300 MB` avg RAM + `1 GB` volume; verify current pricing in Railway billing before approving).
    - Re-check the live URL weekly and 48 hours before judging closes.

---

## Remaining Blockers Before Calling Deployment Complete

- [ ] **GitHub push** of the `Dockerfile` fix to `origin/main` (requires your approval).
- [ ] **AccioJob confirmation** on React + FastAPI eligibility and private Railway volume hosting for `nightowl.duckdb` (`96.01 MB`).
- [ ] **Railway volume upload & live HTTPS verification** (not yet executed).
- [ ] **Trial → Hobby billing continuity** to keep the public dashboard live through **January 31, 2027**.

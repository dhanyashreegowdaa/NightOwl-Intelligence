# Final Submission Blockers — NightOwl Intelligence

**Competition Deadline:** **December 27, 2026, 11:59 PM IST**  
**Required Public Uptime:** Through **January 31, 2027** (no login)  
**Live URL:** `https://nightowl-intelligence-production.up.railway.app`  
**Current Live Health:** `{"status":"degraded","duckdb_exists":false}` *(awaiting approved code push + data upload)*

---

## 1. Active Blockers & Required Actions

| Priority | Blocker | Owner / Action Required | Safe Mitigation Already Built |
| --- | --- | --- | --- |
| **P0** | **Live Railway service has no data mounted** (`status=degraded`, `duckdb_exists=false`) | Approve pushing aggregate-mode code changes AND uploading `data/aggregate/nightowl_aggregate_snapshot.json` (`2.859 MB`) to `/app/data/processed/aggregate_snapshot.json` (or `nightowl.duckdb` if AccioJob authorizes DB hosting). | Verified `aggregate_snapshot` mode (`155` backend tests, `15/15` Vitest, Docker `12/12` routes HTTP `200`, zero IDs, min cell `>= 10`). |
| **P0** | **AccioJob ruling pending on custom React + FastAPI vs Streamlit & derived DB hosting** | Follow up with organizers; do **not** treat silence as permission to publish `nightowl.duckdb` or raw data. | Preserved DuckDB Streamlit fallback (`app.py`) + new verified aggregate-only Streamlit fallback (`streamlit_aggregate_app.py`). |
| **P1** | **Railway Trial expiration before January 31, 2027** | Trial (`$4.99` / 30 days) may lapse before Jan 31, 2027; approve upgrade to Hobby (`$5/mo`, incl. `$5` credit) to guarantee uninterrupted uptime. | Container uses ~`138.6 MiB` RAM (well within plan limits). |
| **P1** | **`railway.json` deprecated cutoff on January 1, 2027** | Confirm all build/healthcheck/restart settings are explicitly saved in the Railway dashboard (see [railway_configuration_migration_plan.md](railway_configuration_migration_plan.md)). | `railway config migrate status` confirms no production service is locked to Config as Code. |
| **P2** | **Competition submission form & 20-min AI walkthrough prep** | Submit GitHub URL, live HTTPS URL, final PDF (`submission/NightOwl_Intelligence_Final_Report.pdf`), 3-line summary, and sign AI-use disclosure personally. | Final PDF intact (`SHA-256` `74F334A774567AA39F0BA575C467F3FAE00F21CC3738EFB412B9C657B0F17A8F`). |

---

## 2. Exact Commands (Run ONLY After Your Explicit Approval)

### Step A — Push Aggregate-Mode Code *(NO data files or `.duckdb` committed!)*
```powershell
git add api/schemas/models.py api/services/analytics.py api/services/aggregate_store.py api/services/forecasting_service.py src/optimization/constraints.py src/export_aggregate_snapshot.py streamlit_aggregate_app.py tests/test_aggregate_mode.py frontend/src/types/api.ts frontend/src/components/AppShell.tsx frontend/src/test/app.test.tsx reports/aggregate_deployment_validation.md reports/final_competition_compliance_status.md reports/railway_configuration_migration_plan.md reports/final_submission_blockers.md reports/railway_build_failure_root_cause.md reports/railway_deployment_fix_report.md reports/final_cloud_deployment_checklist.md
git commit -m "Feat: add explicit privacy-safe aggregate-snapshot mode and Streamlit fallback"
git push origin HEAD:main
```
*(Do **NOT** run `git add data/` — keep `data/aggregate/nightowl_aggregate_snapshot.json` out of the public Git repo and upload it only to the Railway volume if approved.)*

### Step B — Upload Aggregate Snapshot (`2.859 MB`) to Railway Volume & Set `DATA_MODE`
```powershell
railway volume files upload .\data\aggregate\nightowl_aggregate_snapshot.json /app/data/processed/aggregate_snapshot.json
railway volume files list /app/data/processed
railway variables set DATA_MODE=aggregate
```
*(Alternatively, if AccioJob explicitly permits `nightowl.duckdb` on the private volume, upload `nightowl.duckdb` instead and leave `DATA_MODE=auto`.)*

### Step C — Verify Live Public URL
```powershell
Invoke-RestMethod "https://nightowl-intelligence-production.up.railway.app/api/v1/health" | ConvertTo-Json
```
Confirm `"status": "ok"`, `"data_mode": "aggregate_snapshot"`, `"aggregate_snapshot_exists": true`, `"duckdb_active": false`, and test `/`, `/financials`, `/markets`, `/experiment`, `/forecasting`, `/optimizer`, `/research`, `/answers`, and `/cfo-memo` in an incognito browser.

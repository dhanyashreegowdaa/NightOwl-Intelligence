# FINAL SUBMISSION HANDOFF — NightOwl Intelligence

**Competition:** AccioJob India AI Open — Round 2 (`Data Analyst (Gen AI) — Build`, *Zippto Night Owl*)  
**Submission Deadline:** **December 27, 2026, 11:59 PM IST**  
**Required Public Hosting Continuity:** Through **January 31, 2027** (no login)  
**Generated:** 2026-12-26 (IST)

---

## 1. Key Identifiers & Links

- **Final GitHub URL:** `https://github.com/dhanyashreegowdaa/NightOwl-Intelligence` (public, branch `main`)
- **Final Dashboard URL:** `https://nightowl-intelligence-production.up.railway.app`
- **Exact Local PDF Path:** `submission/NightOwl_Intelligence_Final_Report.pdf` (`11` pages, `633,050` bytes, SHA-256 `74f334a774567aa39f0ba575c467f3fae00f21cc3738efb412b9c657b0f17a8f`)
- **Latest Verified Code Commit (pre-docs handoff):** `2e767fc47a998d5cc625127ea1f3c630f4c2bd1f` (`HEAD == origin/main` before docs commit)
- **Railway Project / Env / Service:** `jubilant-contentment` / `production` / `NightOwl-Intelligence`
- **Railway Volume:** `nightowl-intelligence-volume` mounted at `/app/data/processed` (`0 MB / 500 MB`)
- **Active Railway Deployment:** `ed647b53-580b-43b3-8442-30e92f0fac25` (`SUCCESS`, `2026-12-26 22:43:27 +05:30`, region `iad`)

---

## 2. Three-Line Submission Description (`479` / `600` chars)

```text
NightOwl Intelligence evaluates Zippto late-night delivery profitability across 316,981 orders (29,343 night, 896 store-nights) and a 42,000-customer ITT experiment.
Night orders earn +INR 48.71/order before fixed costs but lose INR 6.32L post-fixed (Scen A), with novelty decay (overall downward trend: +36.57% Wk 1 to -0.03% Wk 8).
Delivers SQL-backed 12 answers, a 1-page CFO memo, 28-day forecasting, optimization, and a privacy-safe aggregate-snapshot mode (min cell >= 10).
```

---

## 3. Final GO / NO-GO Decision

**Current Live Decision: `NO-GO (for immediate final submission)` — `READY TO GO` immediately after provisioning authorized data.**

**Reasons:**
1. All engineering, testing, Docker builds, privacy audits, aggregate snapshot creation, Streamlit fallback, and PDF packaging **PASS**.
2. However, the **live public dashboard** currently returns `status="degraded", data_mode="unavailable"` on `/api/v1/health` and HTTP `500` on `/api/v1/overview` (and other DB/snapshot-backed endpoints) **solely because no data file has been uploaded to `/app/data/processed` yet** pending organizer confirmation.
3. Submitting the live URL while `/api/v1/overview` returns HTTP `500` would fail live dashboard evaluation (M5). Once data hosting permission is confirmed and the 3 commands in Section 8 are run, live verification switches it to **`GO`**.

---

## 4. Verification & Test Results

| Check | Status | Actual Result |
| --- | --- | --- |
| Git security & restricted-file audit (`2e767fc`) | **PASS** | `461` tracked files; `0` restricted (`data/raw/`, `data/aggregate/`, `.duckdb`, `.parquet`, `.env`); `0` secret hits; `0` customer/order ID hits |
| Aggregate + API Pytest at `2e767fc` | **PASS** | `tests/test_aggregate_mode.py tests/test_api.py`: **`12 passed, 1 benign warning in 18.29s`** |
| Prior full backend Pytest suite | **PASS** | `151` existing passed + `4/4` aggregate tests passing after 6-decimal float comparison fix (`155 passed, 0 failed`, 1 benign `StarletteDeprecationWarning`) |
| Frontend `tsc` / Vitest / `vite build` | **PASS** | `0` TS errors; Vitest `15/15` (`8.59s`); `vite build` (`6.37s`, entry `98.29 kB`, ECharts `641.31 kB`) |
| Streamlit aggregate fallback (`streamlit_aggregate_app.py`) | **PASS** | `AppTest` `0` exceptions (`5` tabs, `4` dataframes) |
| Production Docker build (`nightowl-intelligence-api:aggregate-rc`) | **PASS** | Exit `0` in `17s`; `0` raw CSVs, `.duckdb`, `.parquet`, `.env`, or snapshot JSON in `/app` |
| Local Docker `aggregate` mode (`PORT=9095`, snapshot mounted, NO DB) | **PASS** | `/api/v1/health` HTTP `200` (`status="ok"`, `data_mode="aggregate_snapshot"`, `duckdb_active=false`); `12/12` SPA routes `200`; `12` GET endpoints + `POST /api/v1/research/query` (`COMPLETED`) `200`; custom multi-city `rep=None`; single-arm `store_nights=0` |
| Live Railway `/api/v1/health` | **DEGRADED (expected)** | HTTP `200`: `{"status":"degraded","duckdb_exists":false,"data_mode":"unavailable","aggregate_snapshot_exists":false,"duckdb_active":false}` |
| Live Railway `12/12` SPA routes | **PASS** | All `12/12` return HTTP `200` with no authentication required |
| Live Railway `reports/`-backed APIs | **PASS** | `/api/v1/experiment`, `/api/v1/data-quality`, `/api/v1/metrics`, `/api/v1/cfo-memo`, `/api/v1/research/health` all return HTTP `200` |
| Live Railway `/api/v1/overview` | **FAIL (expected without data)** | HTTP `500` (`FileNotFoundError: DuckDB warehouse missing at /app/data/processed/nightowl.duckdb`) |
| Live public mobile / desktop visual QA in aggregate mode | **NOT TESTED** | Blocked until authorized snapshot is uploaded to Railway |
| Live external LLM evaluation | **NOT TESTED** | Offline deterministic research mode active (`RESEARCH_PROVIDER=local`) |

---

## 5. Authorization, Eligibility & Continuity Status

| Area | Status | Details |
| --- | --- | --- |
| **Data publication authorization** | **UNRESOLVED** | `data/raw/README.md` contains no explicit redistribution clause; AccioJob support has not yet replied. Silence is **not** treated as authorization — neither `nightowl.duckdb` (`96.01 MB`), `data/raw/`, nor `nightowl_aggregate_snapshot.json` (`2.859 MB`) has been uploaded. |
| **Aggregate snapshot privacy audit** | **VERIFIED** | `data/aggregate/nightowl_aggregate_snapshot.json`: `2,998,055` bytes (`2.859 MB`), SHA-256 `055407da710c0353ac70ba64259bc46e12470d613f3f1092cf48f032ebb5f544`, `0` forbidden IDs, `0` raw rows, every cell `>= 10` (`daily_city_band_arm`: `28`, `store_night_profitability`: `10`, `freq_all`: `13`, `freq_by_arm`: `19`). |
| **Dashboard framework eligibility (React vs Streamlit)** | **UNRESOLVED** | AccioJob public rules confirm solo participation, AI tools allowed with disclosure, fresh repo, live link, and summary; they do **not** explicitly confirm custom React + FastAPI over Streamlit for Data Analyst track. Both React + FastAPI and Streamlit fallbacks ([app.py](../app.py), [streamlit_aggregate_app.py](../streamlit_aggregate_app.py)) are preserved and verified. |
| **Railway `railway.json` deprecation (cutoff 2027-01-01)** | **SAFE / LOW RISK** | `railway config migrate status` confirms **no services in production read Config as Code**. Still verify build/healthcheck/restart settings are explicitly saved in the Railway dashboard before Jan 1, 2027 (see [railway_configuration_migration_plan.md](railway_configuration_migration_plan.md)). |
| **Hosting expiration & billing through Jan 31, 2027** | **ACTION REQUIRED** | Trial (`$4.99` / 30 days) may expire **before January 31, 2027**. Lowest reliable plan is Hobby (`$5/mo`, incl. `$5` credit; est. `~$2.30–$4.15/mo` at ~`139–300 MB` RAM + `500 MB` volume; verify current billing directly inside Railway Dashboard). **No paid plan was purchased.** |

---

## 6. Note on Existing PDF Report & AI Disclosure

- `submission/NightOwl_Intelligence_Final_Report.pdf` (`11` pages, `633,050` bytes) is intact with standalone 1-page CFO memo, all 12 SQL-backed answers, experiment results (`"overall downward trend"` wording, unadjusted CIs vs Holm distinction), 28-day forecast summary, and truthful AI-use disclosure (6 documented AI errors caught and fixed).
- Note: Because the PDF was generated before the `aggregate_snapshot` fallback was added on 2026-12-26, mention in your submission form note (if deploying aggregate mode) that the public dashboard runs in `aggregate_snapshot` mode (privacy-safe pre-aggregated data, min cell `>= 10`) while full order-level reproducibility runs locally in DuckDB mode.
- The participant must **personally verify and sign** the AI-use disclosure and authorship declaration.

---

## 7. Concise 20-Minute AI Walkthrough Outline

1. **0–2 min · Business Framing:** Zippto Night Owl question; night (`00:00–03:59 IST`), post-launch (`28 Sep – 22 Nov 2026`), contribution margin != company net profit.
2. **2–5 min · Data Quality (M1):** `340,249` raw → `316,981` cleaned (`1,133` exact + `2,569` semantic dups, `900` test orders, `8,661` cancelled, `10,005` refunds reconciled, UTC→IST, city mapping, SHA-256 verified).
3. **5–8 min · Unit Economics (M2):** `+₹48.71`/ord before fixed (`86.40%` positive), `₹20,60,800` fixed (`896` store-nights), `−₹6,31,513.43` post-fixed Scen A (`−₹21.52`/ord), BE `47.22` cont. / `48` target vs `32.75` actual, Scen A/B/C sensitivity.
4. **8–11 min · 12 Official Answers (M3):** Walk through SQL traceability (`q01`–`q12`), SLA target difference caveat on Q5, Q11 UTC row validation.
5. **11–14 min · Experiment (M4):** `42,000` ITT (`20,902`/`21,098`), `+14.85%` pooled lift, **novelty decay** (`overall downward trend`: Wk 1 `+36.57%` → Wk 8 `−0.03%`), `−₹12.48`/user var CM, `₹168.29` fee foregone/inc. order, conversion NS (`+0.35 pp`, Holm `p=0.5503`).
6. **14–16 min · Bonus & Decision:** No day cannibalization (`p=0.9602`), 28-day forecast (`gbr_pooled` WAPE `15.09%` vs mean `15.22%`, single-origin caveat), selective continuation CFO memo.
7. **16–18 min · Engineering & Privacy:** Read-only DuckDB vs `DATA_MODE=aggregate` (`2.859 MB`, min cell `>= 10`, honest disclosures, no fake repeat rates), Streamlit fallback, Railway deployment.
8. **18–20 min · Truthful AI Disclosure & Q&A:** Where AI accelerated engineering vs the 6 documented AI errors caught and corrected through verification.

---

## 8. Exact Commands for Unresolved Technical Steps *(Run ONLY After Permission Is Confirmed)*

Exact env vars verified from [aggregate_store.py](../api/services/aggregate_store.py):
- `DATA_MODE=aggregate`
- `AGGREGATE_SNAPSHOT_PATH=/app/data/processed/nightowl_aggregate_snapshot.json`

Verified CLI syntax (`railway 5.91.2`):
```powershell
railway volume files upload .\data\aggregate\nightowl_aggregate_snapshot.json /nightowl_aggregate_snapshot.json --json
railway variables set DATA_MODE=aggregate AGGREGATE_SNAPSHOT_PATH=/app/data/processed/nightowl_aggregate_snapshot.json
```
Then verify public health & live data:
```powershell
Invoke-RestMethod "https://nightowl-intelligence-production.up.railway.app/api/v1/health" | ConvertTo-Json
Invoke-RestMethod "https://nightowl-intelligence-production.up.railway.app/api/v1/overview" | Select-Object -ExpandProperty kpis
```
Confirm: `"status": "ok"`, `"data_mode": "aggregate_snapshot"`, `"aggregate_snapshot_exists": true`, `"duckdb_active": false`, `night_orders: 29343`, `night_cm_after_store: -631513.43`, and hard-refresh all 12 routes + Week 9 / Arm filters on desktop and mobile (`390px`) in an incognito window.

---

## 9. Manual Actions Remaining (Participant Only)

1. **Resolve organizer permission** (follow up with AccioJob on hosting `nightowl_aggregate_snapshot.json` vs `nightowl.duckdb` and React + FastAPI vs Streamlit eligibility).
2. **Run Section 8 commands** once permitted — verify live public URL switches from `degraded` to `ok`.
3. **Check Railway Billing** and approve Hobby (`$5/mo`) if needed so the app stays online through **January 31, 2027**.
4. **Confirm Railway Dashboard Settings** (`DOCKERFILE`, `/api/v1/health`, timeout `120`, volume `/app/data/processed`) before the **January 1, 2027** `railway.json` cutoff.
5. **Submit on AccioJob portal before December 27, 2026, 11:59 PM IST:** GitHub URL, verified live HTTPS URL, PDF report, 3-line summary, signed AI-use disclosure, and complete the 20-minute AI walkthrough.
6. *(Optional cleanup)* Delete the stray accidental 189-byte local file `--help` (created earlier from a shell redirect; NOT committed to Git).

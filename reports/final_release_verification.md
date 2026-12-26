# Final Release Verification Report - NightOwl Intelligence

**Audit Date:** 2026-12-26 · **Deadline:** **27 December 2026, 11:59 PM IST**  
**Overall Release Status:** **`CONDITIONALLY READY`** *(local release verified; public cloud URL & final PDF push pending approval + AccioJob reply)*

---

## 1. Master Verification Matrix

| Area | Classification | Actual Execution Evidence |
| --- | --- | --- |
| **Backend Test Suite (Full Pytest)** | **PASS** | **`151 passed, 0 failed, 1 benign StarletteDeprecationWarning` (`37.98s`)** |
| **Frontend Tests (Vitest)** | **PASS** | **`15 passed, 0 failed` (`16.93s`)** (prior turn after filter edit; zero frontend changes since) |
| **TypeScript Strict Check (`tsc --noEmit`)** | **PASS** | **`0` errors** |
| **Frontend Production Build (`vite build`)** | **PASS** | **`8.64s`**, entry `97.44 kB` (`26.01 kB` gzip), ECharts `641.31 kB` (`213.57 kB` gzip) |
| **Dashboard Filters (`Week` + `Experiment Group`)** | **PASS** | Live container smoke test (`rc3-check`): `16` weeks, `['all','control','free_delivery']`, `Wk 9` night orders `3,946 = 1,659 + 2,287`, pro-rata fixed cost sums to `₹20,60,800.00`, non-attributable single-arm density = `null` |
| **28-Day Forecast (Leakage-Free)** | **PARTIAL** *(single-origin limit)* | `448` rows, train `2026-09-28..2026-10-25` -> holdout `2026-10-26..2026-11-22`, `gbr_pooled` WAPE `15.0943%` vs `historical_mean` `15.2191%`, `0 <= lo_95 <= lo_80 <= y_pred <= hi_80 <= hi_95` verified; **only 1 rolling 28d origin fits in 56 nights** |
| **Live Docker Health & RAM** | **PASS** | `nightowl-intelligence-api-1`: **`Up 44 minutes (healthy)`**, RAM **`138.6 MiB`** / `7.582 GiB` (`1.79%`) |
| **Clean Docker Production Build (`rc3-check`)** | **PASS** | `13s` cached multi-stage build, `PORT=9090` respected, `12/12` SPA routes HTTP `200`, `status="ok"`, `duckdb_read_only=true` |
| **Final PDF Verification** | **PASS** | `submission/NightOwl_Intelligence_Final_Report.pdf` (`11` pages, `633,050` bytes, SHA-256 `74f334a774567aa39f0ba575c467f3fae00f21cc3738efb412b9c657b0f17a8f`), visual QA clean, **Page 10 = exact 1-page CFO Memo**, `"overall downward trend"` & unadjusted CI vs Holm note verified |
| **GitHub Repository & History Safety** | **PASS** | Public `https://github.com/dhanyashreegowdaa/NightOwl-Intelligence` (created `2026-12-25T16:36:28Z`); `30` pending files `0` unsafe, `440` historical paths `0` restricted, `0` secret regex hits |
| **Online `pip-audit` / `npm audit` / Pentest** | **NOT TESTED** | Offline sandbox / policy block (`npm audit` 403); no absolute security guarantees claimed |
| **Live External LLM Mode** | **NOT TESTED** | No API key configured; offline `Local Analytical Mode` verified |
| **Public Cloud Deployment (Railway)** | **NOT TESTED** | Blocked pending AccioJob reply (React+FastAPI eligibility & `nightowl.duckdb` hosting permission) + user billing approval |
| **Competition Submission** | **NOT TESTED** | Not submitted (requires user action before Dec 27, 2026, 11:59 PM IST) |

---

## 2. Database & Artifact Sizes
- **DuckDB warehouse (`data/processed/nightowl.duckdb`):** `100,675,584` bytes (`96.01 MB`) — excluded from Git & Docker layers.
- **Final PDF (`submission/NightOwl_Intelligence_Final_Report.pdf`):** `633,050` bytes (`11` pages, manifest checksum matched).
- **Note on PDF Page 1 footer note:** Because all `151/151` full Pytest tests have now passed (`task-2437`), the PDF's footnote mentioning the earlier `43/43` targeted run is conservative and accurate at render time; no rebuild needed before submission.

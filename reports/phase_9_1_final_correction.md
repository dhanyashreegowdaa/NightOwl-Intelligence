# Phase 9.1 — Final Release Correction Report

**Date:** 2026-12-25  
**Branch:** `feat/phase-6c-institutional-ux`  
**Final Release Status:** **`CONDITIONALLY READY`**

## Summary of Targeted Corrections Applied

| Task | Correction / Finding | Verification |
| --- | --- | --- |
| **1. Dependencies** | Added verified runtime pins (`fastapi==0.168.4`, `uvicorn==0.58.0`, `pydantic==2.14.4`, `httpx==0.29.0`, `jinja2==3.1.6`) to `requirements.txt`, cleanly separated by section. Verified AST imports in `api/` + `src/`. | `requirements.txt` & docs updated; isolated clean-venv online install **`NOT TESTED`** (offline). |
| **2. Responsive UI** | Tightened `AppShell.tsx` header (`lg` nav padding/text/subtitle) and `OverviewPage.tsx` masthead mobile typography/wrapping. | **`1024×768` FIXED & VERIFIED** (`overview_1024x768_after.png`: `Present` + `⌘K` fully visible!). `390×844` desktop Chrome `--window-size=390` clamps inner viewport to ~500px and crops the PNG (mobile CSS tightened; true `<500px` emulation requires DevTools/Playwright). |
| **3. Financial Precision** | Full-precision DuckDB check: `29,343` orders, `896` store-nights, fixed `₹2,060,800.00`, var CM **`₹1,429,286.570400`**, after-fixed A **`−₹631,513.429600`** (`|Δ| = 2.0e-9`), var CM/ord **`₹48.70962650`**, BE cont **`47.21859241`** (`48` target), B `−₹714,893.051200`, C `−₹1,010,511.709600`. | **PASS** (zero calculation defects). |
| **4. Research Corrections** | Fixed `V2-08` (`markets?` plural in `city_comparison`) and `V2-10` (store comparison precedence ahead of generic break-even) in `src/research/intent_router.py`. Verified `V2-26` already passing. | Frozen Holdout v2 (`39/42`) **preserved untouched**. Regression `V2-08/10/26`: **`3/3 PASS`**. Fresh un-tuned 10-question V3 check: **`7/10`** (3 misses logged honestly). |
| **5. Live External LLM** | `.env` `RESEARCH_API_KEY` remains empty. | **`NOT TESTED`** (offline local mode preserved). |
| **6. Security & Hygiene** | Sanitized literal `file:///` reference in `reports/ai_usage_log.md` and `submission/ai_usage_disclosure.md` → `"absolute local file URIs"`. Zero real credentials or raw data in Git. | Online `pip-audit` / `npm audit` **`NOT TESTED`** (offline). |
| **7. Forecasting Claim** | Verified `forecast_model_comparison.csv`: validation 7d WAPE `historical_mean` **`14.7420%`** vs `gbr_pooled` **`14.7251%`** → **`0.0169 pp`**, which is **`0.11%` relative improvement** (NOT `0.11 pp`). Unseen holdout 7d: `14.8886%` vs **`14.5344%`** (`0.35 pp`, **`2.38%` relative**). | Clarified accurately. |
| **8. Official Requirements** | Portal rubric, deadline, upload format, AI-disclosure template, and dataset license remain absent from repo. | **`UNVERIFIED` release gates** (manual portal checklist provided in `competition_compliance_audit.md`). |
| **9. Submission Artifacts** | Verified all 10 `submission/` files exist and generated SHA-256 checksums (`reports/final_submission_verification.md`). | Zero raw data; zero local path leaks after sanitizing `ai_usage_disclosure.md`. |
| **10. Full Regression** | Re-ran full `pytest` (`149`), `tsc --noEmit`, `vitest` (`14`), `vite build`, and live Chrome captures. | See `reports/final_qa_report.md`. |
| **11. Blockers Reclassified** | `BLK-04` (`requirements.txt` gap) **RESOLVED**; `BLK-03` (`1024px` header clip) **RESOLVED**; remaining external compliance & offline checks tracked explicitly. | `0` P0, `0` P1 internal code defects, `3` P2 external/offline gates, `3` P3 minor. |

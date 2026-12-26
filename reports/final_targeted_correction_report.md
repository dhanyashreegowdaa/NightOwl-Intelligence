# Final Targeted Correction Report - NightOwl Intelligence

**Date:** 2026-12-26  
**Deadline:** **December 27, 2026, 11:59 PM IST** *(live dashboard required without login until **January 31, 2027**)*  
**Status:** **`CONDITIONALLY READY`** *(awaiting AccioJob ruling + public deployment & final PDF push)*

---

## 1. Corrections Completed

### Task 1 - Mandatory Global Dashboard Filters (`Week` + `Experiment Group`)
- **Backend (`api/schemas/models.py`, `api/routers/endpoints.py`, `api/services/analytics.py`):**
  - Added `weeks` (`Wk 1`-`Wk 16`, real DuckDB dates & Pre/Post labels) and `experiment_groups` (`all`, `control`, `free_delivery`) to `GET /api/v1/filters`.
  - Added real SQL filtering parameter `experiment_group: ExperimentGroup = Query("all")` to `/overview`, `/financials`, `/markets`, and `/operations`.
  - **Accounting Honesty for Single-Arm Views (`control` / `free_delivery`):**
    - Default `experiment_group="all"` keeps the **exact original `night_store_calendar` SQL path** (`896 × ₹2,300 = ₹20,60,800.00`, zero drift).
    - Single-arm views use order-level pro-rata `allocated_store_cost` (summing **exactly to `₹20,60,800.00`** across both arms so shared store-nights are never double-counted).
    - Non-attributable store-night metrics (`orders_per_store_night`, `break_even_orders_continuous`, `break_even_orders_rounded`, `profitable_nights_pct`) return **`null` (`—`)** rather than misleading single-arm numbers.
- **Frontend (`types/api.ts`, `services/api.ts`, `context/AppContext.tsx`, `components/AppShell.tsx`, `pages/{Overview,FinancialPerformance,MarketIntelligence,CustomerOperations}Page.tsx`):**
  - Added **`Week`** selector (syncs `startDate`/`endDate` cleanly; manual date edits clear `weekNumber`) and **`Arm`** (`All Arms` / `Control (₹25 fee)` / `Free Delivery (₹0)`) selector in the existing scope bar — preserving the Midnight Navy / Ivory / Champagne design.
  - Added an inline amber single-arm disclosure banner explaining pro-rata fixed-cost allocation and non-attributable metrics.
  - All 4 pages include `filters.experimentGroup` in their TanStack Query `queryKey`s for real backend refetches.

### Task 2 - Genuine 28-Day (4-Week) Demand Forecasting Extension
- Added standalone read-only pipeline **`src/forecasting/horizon_28d.py`** (plus optional `horizons` parameter in `src/forecasting/financial_outlook.py`). Zero DuckDB mutations — safe alongside the running Docker container.
- **Chronological Evaluation (`28` train nights `2026-09-28..2026-10-25` -> unseen `28`-night holdout `2026-10-26..2026-11-22`, `448` store-nights):**
  - `gbr_pooled`: MAE `4.81`, RMSE `6.05`, **WAPE `15.09%`**, Bias `+0.23` (`+0.82%` rel. vs `historical_mean`).
  - `historical_mean` baseline: MAE `4.85`, RMSE `6.17`, **WAPE `15.22%`**, Bias `+1.75`.
  - Next `28` nights (`2026-11-23..2026-12-20`, `448` store-nights): **`14,249.3`** orders (`31.81`/SN, 80% range `[24.11, 39.34]`) -> Scenario A **`−₹3,36,459.32`**, B **`−₹3,76,968.91`**, C **`−₹5,20,593.73`** (all `BELOW_BREAK_EVEN`).
- **Honest Caveat:** Only **one** 28-day rolling origin fits inside 56 observed nights; residual intervals are single-origin illustrative bounds (not calibrated out-of-sample coverage guarantees), and no post-Nov-22 actuals are fabricated.
- **Outputs:** `reports/forecast_28d_{summary.json,comparison.csv,demand.csv,financial_outlook.csv}`.

### Task 3 - Compliance Reconciliation & Security Language
- Reconciled all submission docs to **December 27, 2026, 11:59 PM IST** deadline, **January 31, 2027** public dashboard hosting, **already-published public GitHub repo**, **100 core + up to 30 bonus capped at 100**, **individual bonus weights unconfirmed**, **50% project / 50% AI walkthrough**, **solo participation**, and **AI tools permitted with transparency**.
- Replaced unsupported absolute security claims with exact tested scope and honest limitations (regex scan found 0 matched secret patterns and 0 restricted paths in `440` unique Git paths and Docker layers; `pip-audit`, `npm audit`, and external penetration testing remain untested).

### Task 4 - Final PDF & One-Page CFO Memo
- Rebuilt **`submission/NightOwl_Intelligence_Final_Report.pdf`** (`12` pages) with corrected global-filter evidence, genuine 28-day forecast results, updated test counts, and the **standalone exact one-page CFO memo on Page 11**.

---

## 2. Actual Validation Results
- **Backend Pytest (`test_api`, `test_forecasting`, `test_business_questions`, `test_experiment_analysis`, `test_unit_economics`):** **`43/43` PASS** (`16.22s`, `1` benign `StarletteDeprecationWarning`) — includes 2 new tests verifying `Week 9` split (`1,659 + 2,287 = 3,946`), exact pro-rata fixed-cost reconciliation (`₹20,60,800.00`), and nullable single-arm density/break-even. *(Prior full baseline before the 2 new tests: `149/149` PASS.)*
- **Frontend `tsc --noEmit`:** **`0` errors**.
- **Frontend `vitest run`:** **`15/15` PASS** (`16.93s`) — includes new Week + Arm global-filter test verifying real query parameters and disclosure banner.
- **Frontend `vite build`:** **PASS (`8.64s`)**, entry chunk `97.44 kB` (`26.01 kB` gzip).
- **Running Docker Container:** Existing `nightowl-intelligence-api-1` preserved untouched (`Up`, healthy). Separate non-destructive image build checked under `nightowl-intelligence-api:rc3-check`.

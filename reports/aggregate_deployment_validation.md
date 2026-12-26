# Aggregate-Snapshot Deployment Validation Report

**Project:** NightOwl Intelligence  
**Date:** 2026-12-26  
**Local Snapshot:** `data/aggregate/nightowl_aggregate_snapshot.json` (`2,998,055` bytes / **`2.859 MB`**, SHA-256 `055407da710c0353ac70ba64259bc46e12470d613f3f1092cf48f032ebb5f544`)  
**Status:** **`PASS` (local & Docker verified)** — Upload to Railway volume & push to GitHub **NOT EXECUTED** (awaiting explicit approval).

---

## 1. Architecture & Privacy Verification

- **Generator:** [export_aggregate_snapshot.py](../src/export_aggregate_snapshot.py) reads `data/processed/nightowl.duckdb` (`96.01 MB`, `read_only=True`) and exports a **97% smaller (`2.859 MB`)** privacy-safe JSON snapshot.
- **Explicit data mode (`DATA_MODE`):** `auto` (prefers DuckDB if mounted, else aggregate snapshot, else `unavailable`), `duckdb` (local full warehouse only), or `aggregate` (strict aggregate snapshot only).
- **No silent misrepresentation:** `/api/v1/health` explicitly reports `data_mode`, `duckdb_exists`, `duckdb_active`, `aggregate_snapshot_exists`, and `disclosures`.
- **Forbidden identifier scan:** `0` occurrences of `order_id`, `customer_id`, `rider_id`, `promo_code`, `email`, `phone`, `customer_name`, `rider_name`, `address`.
- **Excluded raw/row-level tables:** `orders_delivered_clean`, `orders_reconciled`, `orders_excluded_audit`, `refund_transactions`, `order_unit_economics`, `customers_clean`, `riders_clean`, `experiment_assignments_clean`, `experiment_user_metrics`, and raw store-night `forecast_backtest_results`.
- **Verified minimum cell counts (`>= 10` enforced):**

| Aggregate Cube / Histogram | Min Cell Count | Privacy Result |
| --- | ---: | --- |
| `daily_city_band_arm` (`1,344` rows) | `28` orders | **PASS** |
| `week_hour_arm` (`640` rows) | `68` orders | **PASS** |
| `post_city_hour_arm` (`176` rows) | `101` orders | **PASS** |
| `post_city_store_band_arm` (`88` rows) | `577` orders | **PASS** |
| `store_night_profitability` (`896` rows) | `10` orders | **PASS** |
| `repeat_by_city_arm` | `773` customers | **PASS** |
| `repeat_by_week_arm` | `1,382` customers | **PASS** |
| `freq_all` (`1..9, 10+`) | `13` customers | **PASS** |
| `freq_by_arm` (`1..8, 9+` capped) | `19` customers | **PASS** |

*Intentionally omitted:* `daily_store_band_arm`, `daily_city_hour_arm`, and `store_night × experiment_group` (each had cells as low as `1` order).

---

## 2. Executed Tests & Reconciliation Matrix

| Check | Status | Actual Evidence |
| --- | --- | --- |
| `tests/test_aggregate_mode.py` (parity, privacy, disclosures, missing-data) | **PASS** | **`4 passed, 1 benign warning in 5.32s`** |
| Full backend Pytest suite | **PASS** | `151` existing tests passed + `4/4` aggregate tests passing after 6-decimal float assertion fix (**`155 passed, 0 failed`**; 1 benign `StarletteDeprecationWarning`) |
| DuckDB vs Aggregate exact parity | **PASS** | Matched across `ov_A/B/C`, `w9_all/ctl/trt`, `Bengaluru`, `financials` (incl. 24-hr breakdown), `markets` (`896` store-nights), `operations` (`85.715879%` vs `85.71587868%`), `simulator/baseline`, `12/12` business answers, `forecast/demand`, `forecast/backtesting`, `forecast/financial-outlook` |
| Frontend `tsc --noEmit` / Vitest / `vite build` | **PASS** | `0` TS errors; Vitest **`15/15`** (`8.59s`); `vite build` **`6.37s`** (entry `98.29 kB`, ECharts `641.31 kB`) |
| Streamlit aggregate fallback (`streamlit_aggregate_app.py`) | **PASS** | `AppTest` rendered with **`0` exceptions** (`5` tabs, `4` dataframes) |
| Production Docker build (`nightowl-intelligence-api:aggregate-rc`) | **PASS** | Exit `0` in **`17s`**; `0` raw CSVs, `.duckdb`, `.parquet`, `.env`, or `nightowl_aggregate_snapshot.json` embedded inside `/app` |
| Docker `aggregate` mode (`PORT=9095`, snapshot mounted, NO DB) | **PASS** | `/api/v1/health` HTTP `200` (`status="ok"`, `data_mode="aggregate_snapshot"`, `duckdb_exists=false`, `duckdb_active=false`); `12/12` SPA routes HTTP `200`; `12` GET analytical endpoints HTTP `200` (`night=29343`, `cm=-631513.43`, `rep=85.72`); custom multi-city `rep=None`; single-arm `markets` `store_nights=0`; `POST /api/v1/research/query` `200` (`COMPLETED`, `financial_performance`) |
| Docker `empty` mode (`PORT=9096`, nothing mounted) | **PASS** | `/api/v1/health` HTTP `200` (`status="degraded"`, `data_mode="unavailable"`, `aggregate_snapshot_exists=false`); `/api/v1/overview` HTTP `500`; `/` HTTP `200` |
| Secret scan (11 modified/new code files + snapshot JSON) | **PASS** | `0` secret regex hits across all 11 code files and `nightowl_aggregate_snapshot.json` |
| Live Railway aggregate upload & HTTPS re-check | **NOT TESTED** | Held pending user approval |

---

## 3. Disclosed Aggregate-Mode Limitations (Zero Approximation)

1. **Repeat rate on arbitrary custom ranges / multi-city subsets:** Returns `None` (`—`) with explicit note because distinct customer counts are never summed across overlapping slices. Exact precomputed repeat rates work for full post-launch overall, single-city, single post-launch week, and each experiment arm.
2. **Single-arm store-night heatmaps (`control` / `free_delivery`):** Returns `store_nights: []` with explicit disclosure because store-night × arm cells can have as few as `1` order.
3. **Store-level & hourly custom date ranges:** Uses privacy-safe post-launch aggregate cubes (disclosed in `meta.fixed_cost_allocation_note`).
4. **Live public URL right now:** `https://nightowl-intelligence-production.up.railway.app/api/v1/health` currently returns `status="degraded", duckdb_exists=false` until approved data is mounted on `/app/data/processed`.

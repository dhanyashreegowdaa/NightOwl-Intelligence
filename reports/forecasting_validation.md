# Phase 8A — Predictive Demand Intelligence Validation Matrix

| Check | Status | Actual Evidence |
| --- | --- | --- |
| Eligible store-night calendar completeness | **PASS** | `896` rows = `16` stores × `56` nights (`29,343` orders, `2026-09-28` to `2026-11-22` IST) |
| Past-only features exclude target (`y_t`) | **PASS** | `test_past_only_features_exclude_target` PASS (perturbing `y_t` leaves `lag_1`, `lag_7`, rolling stats identical) |
| Future-data mutation leakage prevention (all 7 models) | **PASS** | `test_no_future_data_leakage_and_determinism[...]` **7/7 PASS** (mutating rows `> origin` leaves predictions bit-for-bit identical) |
| Chronological separation (holdout unseen in selection) | **PASS** | Validation `2026-10-19 to 2026-11-08` strictly precedes Holdout `2026-11-09 to 2026-11-22` |
| Non-negative forecasts & ordered intervals | **PASS** | `0 <= lo_95 <= lo_80 <= y_pred <= hi_80 <= hi_95` enforced across store & aggregate tables |
| Exact city/overall point-forecast aggregation | **PASS** | `forecast_city_demand` equals sum of `forecast_store_demand` point forecasts |
| Zero-denominator metric safety | **PASS** | `compute_metrics` returns `wape_pct = None` when `sum_true == 0` |
| Selected model (`gbr_pooled`) validation vs. holdout | **PASS** | Validation 7d WAPE `14.73%` (`+0.11%` vs. `historical_mean` `14.74%`); Holdout 7d WAPE `14.53%` (`+2.38%`), Holdout 14d WAPE `14.39%` (`+3.37%`) |
| Empirical holdout interval coverage disclosed | **PASS** | Store-level 80% interval: `83.93%` · 95% interval: `93.30%` (labeled approximate/exploratory) |
| Financial engine reuse (`simulator.compute_scenario`) | **PASS** | Scenarios A/B/C computed in Python; `A >= B >= C` ordering verified across all 42 entity × horizon slices |
| Break-even risk classification (no invented probabilities) | **PASS** | `ABOVE_BREAK_EVEN` / `OVERLAPS_BREAK_EVEN` / `BELOW_BREAK_EVEN` / `INSUFFICIENT_EVIDENCE` verified |
| FastAPI `/api/v1/forecast/*` endpoints & PII-free CSV exports | **PASS** | All 8 endpoints return HTTP `200`; invalid horizon returns `422`; unknown store/city returns `404`; zero PII columns |
| Backend Pytest regression suite | **PASS** | **`81/81 passed`** (`13.36s`, 1 benign `StarletteDeprecationWarning`) |
| Frontend TypeScript strict check (`tsc --noEmit`) | **PASS** | `0` errors |
| Frontend Vitest suite | **PASS** | **`7/7 passed`** (`2` files, React Router v6 future-flag notices in stderr) |
| Frontend production build (`vite build`) | **PASS** | `dist/` built cleanly (`echarts` vendor chunk `1,036 kB` notice) |
| Headless Chrome visual inspection (`/forecasting`) | **PASS** | Captured & visually inspected desktop `1440×1200` screenshot; fixed y-axis title/legend spacing, interval swatch colors, and horizontal origin label |
| Raw dataset integrity (9/9 SHA-256 unchanged) | **PASS** | Verified by `tests/test_data_integrity.py::test_raw_files_unchanged` |

## Limitations & Disclosures

- Forecasts are **historical-origin projections** starting `2026-11-23 IST` from cutoff `2026-11-22 IST` — not a live operational feed.
- Only 8 weeks (`56` nights) of post-launch observations exist; holidays, weather, and long-term seasonality are unobservable.
- Validation margin of `gbr_pooled` over `historical_mean` is modest (`+0.11%` on validation 7d; `+2.38%` on unseen holdout 7d).
- Empirical residual quantile intervals are approximate / exploratory; city and portfolio chart intervals use aggregate validation residuals (not summed store endpoints).
- Conditional contribution projections assume constant observed post-launch unit economics and exclude corporate overhead, marketing, technology, and taxes (not company-wide net profit).

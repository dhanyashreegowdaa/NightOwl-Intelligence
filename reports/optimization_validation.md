# Phase 8B — Strategic Profitability Optimizer Validation Matrix

| Check | Status | Actual Evidence |
| --- | --- | --- |
| Phase 8A prerequisite verified | **PASS** | `reports/forecasting_validation.md` all checks PASS; `81/81` pre-Phase-8B tests green |
| Historical baseline reconciliation (unrounded DuckDB) | **PASS** | `29,343` orders, `896` sn, `32.7489` ord/sn, `₹475.08` basket, `₹48.71` var CM/ord, `₹2,060,800` fixed, `−₹631,513.43` post-fixed CM (`−₹21.52`/ord), `47.22` cont. BE / `48` target |
| Nonlinear revenue-cost engine reuse | **PASS** | Zero duplicated math; reuses `src.dashboard.simulator.compute_scenario` directly |
| Multi-start SLSQP vs. exhaustive grid enumeration | **PASS** | `test_solver_matches_exhaustive_enumeration_on_small_problem` PASS |
| Locked variables & infeasible target detection | **PASS** | Locked levers invariant; unreachable target (`₹9.9 Cr`) returns explicit `INFEASIBLE` with shortfall |
| Bounds validation & negative input rejection | **PASS** | Rejects `lower > upper`, negative costs, `refund_rate_pct > 100`, negative weights (API returns `422`) |
| Zero-demand & negative variable contribution edge cases | **PASS** | Zero demand pays full `₹2,060,800` fixed; negative var CM flags `UNATTAINABLE_NON_POSITIVE_CONTRIBUTION` |
| Discrete integer store-nights constraint | **PASS** | Exact integer candidate enumeration preserves integer `operating_store_nights` |
| Genuine 3-objective Pareto dominance check | **PASS** | `54/327` non-dominated points validated pairwise; zero frontier point dominates another |
| Refund Scenarios A / B / C ordering | **PASS** | `A >= B >= C` verified across all strategies (`test_pareto_dominance_and_refund_scenarios`) |
| Stress-testing suite & non-probability disclosure | **PASS** | `10` deterministic shocks; survival counts explicitly labeled NOT statistical probabilities |
| Conditional store-portfolio evaluator | **PASS** | Avoidable fixed % (`0–100%`), same-city transfer % (`0–100%`), optional capacity cap verified |
| Phase 8A forecast baseline integration | **PASS** | `forecast_downside <= forecast_central <= forecast_upside` verified (`2026-11-22 IST` origin) |
| Phase 4 A/B experiment evidence integration | **PASS** | Exact ITT stats & caveats pulled directly from `reports/experiment_summary.json` |
| Live FastAPI `/api/v1/optimizer/*` endpoints | **PASS** | `GET /baseline`, `POST /solve`, `POST /portfolio`, `POST /export` verified HTTP `200`; bad inputs `422` |
| Full backend Pytest regression suite | **PASS** | **`90/90 passed`** (`18.02s`, 1 benign `StarletteDeprecationWarning`) |
| Frontend TypeScript strict check (`tsc --noEmit`) | **PASS** | `0` errors |
| Frontend Vitest suite | **PASS** | **`7/7 passed`** (`2` files; React Router v6 future-flag notices in stderr) |
| Frontend production build (`vite build`) | **PASS** | `dist/` built cleanly (`echarts` vendor chunk `1,036 kB` notice) |
| Headless Chrome visual inspection (`/strategy`) | **PASS** | Inspected live `1440×1200` desktop screenshot; caught & fixed `−₹0.00` sign/tone, y-axis/legend spacing, objective dropdown truncation, and sidebar height |
| Raw dataset integrity (9/9 SHA-256 unchanged) | **PASS** | Verified by `tests/test_data_integrity.py::test_raw_files_unchanged` |

## Limitations & Disclosures

- Default bounds are **illustrative scenario assumptions**, not verified operational constraints.
- Intervention weights reflect **management preferences**, not observed financial implementation costs.
- Local nonlinear solver (multi-start SLSQP) over bilinear/trilinear revenue-cost products does **not** mathematically guarantee global optimality outside exhaustive verification.
- Two-arm experiment (`₹0` vs `₹25`) cannot identify a full demand elasticity curve; restoring `₹25` does not guarantee retention of free-delivery demand.
- Forecast baselines originate from `2026-11-22 IST` (not a live feed) and do not incorporate untested pricing changes.
- Store portfolio scenarios are **not** automatic store-closure directives; geographic/catchment capacity data are unavailable.
- Contribution margin excludes corporate overhead, marketing, technology, and taxes — **not** company-wide net profit.

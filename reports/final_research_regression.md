# Phase 9.1 — Research Intelligence Final Regression & Independent V3 Check

## 1. Original Frozen Holdout v2 (Preserved Untouched)
- `reports/research_holdout_v2_evaluation.json`: **`39/42 (92.86%)`** overall · **`27/30 (90.0%)`** business · `6/6` unsupported · `6/6` security.

## 2. Targeted Fixes & Regression Verification (NOT unseen generalization)
Root causes fixed in `src/research/intent_router.py` (no hardcoded question strings):
- **`V2-08`** (`"Rank all 4 markets from worst to best at night."`) — regex updated `\bmarket\b` → `\bmarkets?\b` + `rank.*(markets?|cities)`. → **PASS (`city_comparison`, `verified=True`)**
- **`V2-10`** (`"Which dark store is closest to break even across the 16 stores?"`) — explicit store-level comparison (`which (dark )?store`, `closest to break even`, `across the 16 stores`) now takes precedence ahead of generic `break_even_analysis`. → **PASS (`store_comparison`, `verified=True`)**
- **`V2-26`** (`"Compare keeping 10 hubs versus operating only 8 core metro stores."`) — already fixed by prior provenance binding correction. → **PASS (`store_portfolio`, `verified=True`)**

## 3. Fresh Un-Tuned 10-Question V3 Evaluation (Executed Once, Honest Score)
- **Score: `7/10` (`70.0%`)** — NOT tuned after viewing results:
  - `V3-01` PASS (`city_comparison`)
  - `V3-02` FAIL (`"What is the night performance of BLR vs HYD?"` → `unsupported`; 2-city alias comparison returned `eff_city=None`)
  - `V3-03` FAIL (`"Show me the 16 dark stores profitability breakdown."` → `financial_performance` instead of `store_comparison`)
  - `V3-04` PASS (`strategy_optimization`)
  - `V3-05` FAIL (`"Keep order volume flat and optimize night break even."` → `strategy_optimization`; `locked_volume` missed `"keep order volume flat"`)
  - `V3-06` PASS (`forecast_analysis`)
  - `V3-07` PASS (`official_business_questions`)
  - `V3-08` PASS (`decision_driver_analysis`)
  - `V3-09` PASS (`unsupported` / `UNSUPPORTED`)
  - `V3-10` PASS (`security_blocked` / `BLOCKED_UNSAFE`)

## 4. Live External LLM Status
- **`NOT TESTED`** (no `RESEARCH_API_KEY` configured in `.env`). Local deterministic mode (`29` approved tools) remains operational.

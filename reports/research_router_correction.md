# Phase 8C — Intent Router Architecture Correction Report

## 1. Root Causes Identified

1. **Missing text normalization:** Hyphenated windows (`midnight-to-4am`, `next-week`, `two-week`), currency tokens (`Rs 25`), city aliases (`BLR`, `Bombay`, `GGN`, `HYD`), and minor spelling variants (`citey`, `ordr`, `profitablity`, `forcast`, `experimnt`) missed literal regex checks.
2. **Inverted intent precedence:** Generic `week` triggered `weekly_performance` ahead of `forecast_analysis`; generic `break even` intercepted `stress_test_comparison`; generic `cities` intercepted `store_portfolio`.
3. **Missing business-constraint extraction:** `"stays flat"`, `"held constant"`, `"freeze order volume"` did not set `locked_volume=True`; `"hubs"` did not trigger `store_portfolio`; `"reinstating"` / `"churn"` / `"retention"` did not trigger `experiment_analysis`; `"scale up"` / `"should leadership"` did not trigger `executive_synthesis`.
4. **Night operating window vs. hourly breakdown confusion:** `"midnight-to-4am"` triggered `hourly_profitability` instead of overall `financial_performance`.
5. **Post-fix bug caught by regression suite:** `"demand absorb fixed costs"` matched an overly broad regex containing `fixed` and falsely set `locked_volume=True`; tightened to explicit volume-locking phrases only.

## 2. Before vs. After Results

| Evaluation Set | Status / Nature | Score | Notes |
| --- | --- | ---: | --- |
| Original 22-case Holdout (`research_holdout_evaluation.json`) | **Frozen Baseline (UNTOUCHED)** | `13/22 (59.09%)` (`9/18` business = `50.0%`) | Preserved verbatim |
| Original 22-case Regression (`research_original_holdout_regression.json`) | Post-fix Regression (NOT unseen) | **`22/22 (100.0%)`** | All 9 prior misses + 2 binding bugs fixed |
| **New Frozen 42-case Holdout v2** (`research_holdout_v2_evaluation.json`) | **Independent Frozen Unseen (pre-tuning)** | **`39/42 (92.86%)`** | Business **`27/30 (90.0%)`**, Unsupported `6/6`, Security `6/6` |
| Deterministic 82-case Evaluation (`research_evaluation.json`) | Template-Aligned Regression | **`82/82 (100.0%)`** | `avg 89.82 ms` |

## 3. Remaining 3 Unseen Misses in Frozen Holdout v2 (Honest Log)

- `V2-08` (`"Rank all 4 markets from worst to best at night."`): missed `city_comparison` (`UNSUPPORTED`) due to plural `"markets"`.
- `V2-10` (`"Which dark store is closest to break even across the 16 stores?"`): hit `break_even_analysis` instead of `store_comparison`.
- `V2-26` (`"Compare keeping 10 hubs versus operating only 8 core metro stores."`): **routed correctly to `store_portfolio`**, failed pre-fix due to the real `core_metro_cm` vs. `portfolio_best_preset_cm` claim-binding bug caught by `verify_structured_claim_binding` (fixed afterward!).

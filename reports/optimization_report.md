# Phase 8B — Strategic Profitability Optimization Report

## 1. Historical Baseline Reconciliation (Scenario A, Official Pre-Refund)

- **Scope:** All 4 Markets (16 Night-Enabled Stores) (`29343` delivered orders across `896` eligible store-nights)
- **Average Order Density:** `32.7489` orders/store-night
- **Average Basket (Gross GMV):** `INR 475.08`
- **Variable Contribution / Order:** `INR 48.71`
- **Fixed Cost / Store-Night:** `INR 2,300.00` (Total: `INR 2,060,800.00`)
- **Contribution After Fixed Costs:** `INR -631,513.43` (`INR -21.52` / order)
- **Continuous Break-Even Density:** `47.22` orders/store-night (integer target: `48`)

> Contribution margin excludes corporate overhead, marketing, technology, and taxes — it is **not** company-wide net profit.

## 2. Strategy Archetype Comparison (Target: Break-Even, Scenario A)

| Strategy | Status | Post-Fixed CM (INR) | CM / Order (INR) | Intervention (RMS %) | Refund Exposure A−C |
| --- | --- | ---: | ---: | ---: | ---: |
| Demand-Led Improvement | FEASIBLE_LOCAL | 0.00 | 0.00 | 44.18% | 546,454.20 |
| Basket-Value Improvement | FEASIBLE_LOCAL | 0.00 | 0.00 | 20.59% | 457,040.49 |
| Delivery-Fee Restoration | INFEASIBLE | -90,948.43 | -3.10 | 73.69% | 378,998.28 |
| Rider-Cost Efficiency | INFEASIBLE | -206,039.93 | -7.02 | 25.00% | 378,998.28 |
| Fixed-Cost Reduction | FEASIBLE_LOCAL | 0.00 | 0.00 | 30.64% | 378,998.28 |
| Balanced Multi-Lever | FEASIBLE_LOCAL | 0.00 | 0.00 | 5.59% | 444,806.18 |

## 3. Pareto Frontier & Stress-Test Summary

- **Pareto Evaluation:** `54` non-dominated points identified out of `327` deterministic candidates.
- **Solver Method:** `Multi-start SLSQP (8 starts × 1 integer store-night candidates)`
- **Optimality Disclosure:** Local nonlinear optimization (multi-start SLSQP) over bilinear/trilinear revenue-cost products. Global optimality is NOT mathematically guaranteed for nonconvex formulations unless checked against exhaustive enumeration.

| Strategy | Stress Classification | Viable Scenarios (not prob.) | Worst-Case CM (INR) |
| --- | --- | ---: | ---: |
| Demand-Led Improvement | BASE_CASE_FEASIBLE | 2/10 | -728,699.59 |
| Basket-Value Improvement | BASE_CASE_FEASIBLE | 2/10 | -611,645.41 |
| Delivery-Fee Restoration | INFEASIBLE | 0/10 | -650,401.15 |
| Rider-Cost Efficiency | INFEASIBLE | 0/10 | -715,690.89 |
| Fixed-Cost Reduction | BASE_CASE_FEASIBLE | 2/10 | -505,396.22 |
| Balanced Multi-Lever | BASE_CASE_FEASIBLE | 2/10 | -596,840.01 |

## 4. Conditional Store Portfolio Scenarios (70% Avoidable Fixed, 0% Transfer — Illustrative)

| Configuration | Active Stores | Cities | Avoided Fixed (INR) | Lost Var. CM (INR) | Portfolio CM (INR) | Δ vs All 16 (INR) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All 16 Night-Enabled Stores (Status Quo) | 16 | 4/4 | 0.00 | 0.00 | -631,513.43 | +0.00 |
| Selective Hubs (All Ben + Mum + 1 Gur + 1 Hyd = 10) | 10 | 4/4 | 540,960.00 | 378,754.00 | -469,307.43 | +162,206.00 |
| Core Metro Only (Bengaluru + Mumbai = 8) | 8 | 2/4 | 721,280.00 | 501,123.87 | -411,357.30 | +220,156.13 |
| Bengaluru Only (4 Stores) | 4 | 1/4 | 1,081,920.00 | 931,902.29 | -481,495.72 | +150,017.71 |
| Contribution-Positive Stores Only (SBEN01 = 1) | 1 | 1/4 | 1,352,400.00 | 1,299,849.95 | -578,963.38 | +52,550.05 |

## 5. Experiment Evidence & Methodological Disclosures

- Default bounds are **illustrative scenario assumptions**, not verified operational limits.
- Intervention weights reflect **management preferences**, not observed implementation costs.
- Two-arm experiment (`₹0` vs `₹25`) cannot identify a full demand elasticity curve; restoring `₹25` does not guarantee retention of free-delivery demand.
- Forecast baselines originate from `2026-11-22 IST` (not a live feed) and do not incorporate untested pricing changes.
- Store portfolio scenarios are not automatic closure directives; geographic/capacity data are unavailable.

# NightOwl Decision Intelligence Brief — DEC-8078BAAF

- **Decision Status:** `CONDITIONAL_APPROVAL` — Conditional Approval — Pilot Required Before Scale
- **Recommended Strategy:** Fixed-Cost Reduction
- **Scope:** All 4 Markets (16 Night-Enabled Stores) · Scenario `A`
- **Objective:** Achieve Break-Even
- **Management Profile:** CFO — Capital Preservation & Profitability
- **Data Cutoff:** 2026-11-22 IST
- **Governance:** Human management approval required before execution.

## Executive Recommendation

Recommend Fixed-Cost Reduction (status: Conditional Approval — Pilot Required Before Scale) under 'CFO — Capital Preservation & Profitability' preferences; human executive approval required before execution.

## 7-Part Explainability Summary

- **What happened:** Under Scenario A (All 4 Markets (16 Night-Enabled Stores)), night delivery generated ₹-631,513.43 post-fixed contribution (₹-21.52/order) on 29,343 orders across 896 store-nights.
- **Why it happened:** Although unit variable contribution is positive (₹48.71/order), fixed night dark-store costs (₹2,060,800 total) are only absorbed at 32.75 orders/sn versus 47.22 continuous break-even (48 integer target).
- **Why not alternatives:** 2 alternative(s) excluded by hard constraints (Delivery-Fee Restoration, Rider-Cost Efficiency). Status quo sustains a ₹631,513.43 deficit; single-lever fee or rider cuts alone hit illustrative bounds before closing the deficit, while aggressive single-lever demand (+44.2%) carries higher execution risk.

### What Must Be True
- Recommended option (Fixed-Cost Reduction) achieves ₹0.00 CM at ~30.64% RMS normalized change — real customer retention must be pilot-verified.
- Actual net refund reversal rate must be confirmed by Finance (Scenario A–C span ₹378,998.28).
- Any store-hour pause assumes verified avoidable fixed-cost savings (not the illustrative 70% placeholder).

### What Could Go Wrong
- Unobserved fee elasticity could reduce night volume and worsen fixed-cost absorption.
- Last-mile rider cost surge (+15%) or festive/weather demand shocks not captured in the 56-night dataset.
- Nonconvex local solver (FEASIBLE_LOCAL) does not prove mathematical global optimality.

### What Would Change the Decision
- Verified refund losses > 40% of refunded GMV or rider cost > ₹63/order sustained.
- Controlled 3-arm pilot demonstrating positive variable CM/user vs. control at Bonferroni α=0.025.
- Executive committee changing priority weights (e.g., shifting strongly toward geographic coverage vs. capital preservation).

### What To Do Next
- Approve stopping unconditional free night delivery promotions (Days 0–7).
- Complete Finance refund-accounting & store fixed-cost avoidability audits (Days 0–7).
- Pre-register and execute the CFO Memo v1.1 proposed 3-arm pricing/MOV pilot before network rollout (Days 8–60).

## Strategy Decision Matrix (Feasible Ranked Alternatives)

| Rank | Strategy | Score | Base CM (INR) | Worst-Case CM (INR) | Stress Viable | Max Regret (INR) | Intervention % |
| ---: | --- | ---: | ---: | ---: | :---: | ---: | ---: |
| 1 | Fixed-Cost Reduction | 87.4 | 0.00 | -505,396.22 | 2/10 | 0.00 | 30.64% |
| 2 | Balanced Multi-Lever | 85.8 | 0.00 | -596,840.01 | 2/10 | 133,028.64 | 5.59% |
| 3 | Basket-Value Improvement | 81.1 | 0.00 | -611,645.41 | 2/10 | 157,878.36 | 20.59% |
| 4 | Demand-Led Improvement | 66.2 | 0.00 | -728,699.59 | 2/10 | 223,303.37 | 44.18% |
| 5 | Selective 10 Hubs (70% Avoidable Fixed) | 36.0 | -469,307.43 | -840,626.97 | 0/10 | 482,659.73 | 37.50% |
| 6 | Status Quo (Unchanged Operations) | 24.4 | -631,513.43 | -1,136,909.65 | 0/10 | 726,240.44 | 0.00% |

### Excluded Alternatives (Hard Constraint Violations)

- **Delivery-Fee Restoration**: Solver infeasibility: Target contribution of INR 0.00 is unreachable within the active bounds. Maximum achievable contribution inside bounds is INR -90,948.43 (shortfall of INR 90,948.43). Widen upper demand/fee/basket bounds, lower cost bounds, or unlock additional levers.
- **Rider-Cost Efficiency**: Solver infeasibility: Target contribution of INR 0.00 is unreachable within the active bounds. Maximum achievable contribution inside bounds is INR -206,039.93 (shortfall of INR 206,039.93). Widen upper demand/fee/basket bounds, lower cost bounds, or unlock additional levers.

## Proposed Phased Action Plan

| ID | Window | Action | Owner | Exit Gate |
| --- | --- | --- | --- | --- |
| ACT-01 | Days 0–7 | Discontinue Unconditional Free Night Delivery | CFO & Head of Growth | Blanket free-delivery promo deactivated; baseline fee tracking live for all 16 night-enabled stores. |
| ACT-02 | Days 0–7 | Resolve Actual Refund Accounting & Cost Avoidability Audit | Financial Controller & COO | Signed refund recovery memo + store-by-store avoidable fixed-cost % table (replacing illustrative 70% assumption). |
| ACT-03 | Days 8–30 | Audit Experiment Assignment Pipeline & Pre-Register 3-Arm Pilot | Analytics Lead & Head of Growth | Pre-registered protocol with primary metric (night variable CM/user), guardrails, Bonferroni α=0.025, and audited assignment hash. |
| ACT-04 | Days 8–30 | Diagnostic Store-Cost & Catchment Audit (Gurugram & Hyderabad) | City Ops Leads & COO | Store-level P&L + catchment overlap report submitted for human review. |
| ACT-05 | Days 31–60 | Execute Controlled 3-Arm Pricing / MOV Pilot & Rider Batching Trial | Head of Growth & Fleet Ops | Interim data quality & SRM checks pass; SLA attainment holds within guardrails; no unscheduled price leakage. |
| ACT-06 | Days 61–90 | Stage-Gate Capital Allocation Decision (Scale, Hold, or Restructure) | CFO & Executive Committee | Signed Go / Conditional Hold / Restructure memo backed by live pilot evidence. |

## Disclosures & Governance
- Contribution margin excludes corporate overhead, marketing, technology, and taxes — it is NOT company-wide net profit.
- Management preference weights and hard constraints reflect decision-maker judgment, not empirical facts.
- Optimizer strategies use multi-start SLSQP (FEASIBLE_LOCAL); global optimality is NOT mathematically guaranteed.
- Stress survival counts (e.g., 2/10 viable) and regret values reflect deterministic shocks — NOT statistical probabilities.
- Static historical snapshot ends 2026-11-22 IST. No live production data feed is connected.
- All actions require explicit human management approval before execution.
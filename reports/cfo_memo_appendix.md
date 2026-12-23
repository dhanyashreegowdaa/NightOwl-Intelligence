# CFO Strategic Decision Memorandum — Technical Appendix

**Document Version:** 1.1 · **Date:** 23 December 2026 · **Companion to:** `reports/cfo_memo.md` / `reports/cfo_memo.pdf`

---

## Appendix A — Strategic Alternatives Evaluation (Options A–G)

| ID | Alternative | Est. Contribution Impact | Complexity | Key Risks | Recommendation |
| --- | --- | --- | --- | --- | --- |
| **A** | Continue current operations unchanged | ~−₹6,31,513 per 8 weeks (status quo deficit) | Low | Continued cash burn; entrenches subsidy expectations | **Reject** |
| **B** | Expand unconditional free delivery | Counterfactual 42k delta: −₹5,24,050 pre-store CM vs. all-control (not realized loss) | Low | Severe margin erosion; fee foregone ₹168.29/incremental order | **Reject** |
| **C** | Restore / retain paid delivery (₹25 fee) | Static upper-reference S1: −₹2,37,663 (realized impact lower if volume dips) | Low | Order volume drop (~13% lower in control vs. treatment); churn risk among price-sensitive night buyers | **Short-Term Baseline / Test** |
| **D** | Conditional free delivery (basket threshold) | Untested — must be quantified via follow-up RCT (proposed) | Medium | Cart abandonment if threshold set too high | **Test in Follow-Up RCT** |
| **E** | Selective regional & store-level density improvement | Conditional: up to ₹5.15L–₹10.30L fixed-cost pool in Gurugram/Hyderabad (if avoidable; net of lost pre-store CM) | Medium–High | SLA degradation if catchment radius widens; brand perception risk | **Execute Conditional Audit** |
| **F** | Reduce avoidable operating costs (rider / store) | Static S4 (₹50 rider): −₹3.97L total CM; S5 (−20% fixed): −₹2.19L total CM | Medium | Rider churn or delivery-time slippage if payouts cut aggressively | **Pursue Alongside Pricing** |
| **G** | Combined selective continue + restructure (Pricing + Basket + Density + Cost) | Illustrative static S7: +₹6,63,244 per 8 weeks (NOT a causal forecast) | High | Execution complexity; requires staged 30-60-90 gates | **RECOMMENDED** |

---

## Appendix B — Proposed Follow-Up Experiment Design *(NOT Yet Executed)*

- **Alignment With Actual Proposed Arms:** The proposed 3-arm design tests *conditional free delivery* (**T1**) and a *reduced flat fee* (**T2**) against the *₹25 paid control* (**C**). **There is no ₹0 unconditional free-delivery arm in this proposed experiment**, so this test evaluates whether **T1** or **T2** outperforms (or meets a pre-registered margin versus) the **₹25 paid control** — it does *not* directly test against ₹0 unconditional free delivery.
- **Research Hypothesis (Superiority Framework):**
  - *Primary hypothesis (each treatment vs. ₹25 control):* `H0: mu_T - mu_C = 0` vs. `H1: mu_T - mu_C != 0` for **night pre-store variable contribution per assigned customer** (`T1 vs. C` and `T2 vs. C`, two-sided Bonferroni `α = 0.025` per comparison to control family-wise error at `0.05`).
- **Superiority vs. Non-Inferiority Distinction:**
  - This document does **not** claim a validated non-inferiority design.
  - A **non-inferiority test** requires (a) a business-approved non-inferiority margin (`Δ_NI < 0`) signed off by Finance *before* pre-registration, and (b) one-sided lower-bound CI evaluation (`CI_lower > Δ_NI`) with dedicated non-inferiority sizing. **No such `Δ_NI` margin exists yet.**
- **Randomization Unit & Eligibility:** Customer-level (`customer_id`), stratified by city (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`) and pre-experiment order decile; all active eligible accounts assigned prior to launch (full ITT denominator; do not assume all 42,000 historical customers remain active/eligible).
- **Proposed Arms (3-Arm Equal 1:1:1 Allocation):**
  - *Control (C):* Paid night delivery (₹25 fee, current paid baseline).
  - *Treatment 1 (T1):* Conditional free delivery above a proposed basket threshold (e.g., ₹550–₹600 GMV — *untested hypothesis, not validated optimum*).
  - *Treatment 2 (T2):* Reduced flat fee (e.g., ₹10–₹15 — *untested hypothesis, not validated optimum*).
- **Primary Outcome:** Night **pre-store variable contribution per assigned customer** (avoids volume-endogenous fixed-cost allocation interference).
- **Secondary Outcomes & Operational Guardrails:** Night orders/user, night conversion, daytime orders/user (cannibalization check), night refund GMV rate (≤ 2.72% guardrail), night SLA attainment (≥ 80% guardrail at 15m SLA), actual delivery minutes (≤ 13.0 min mean guardrail).
- **Decision Rules (Bonferroni `α = 0.025` per comparison; 97.5% two-sided CIs):**
  - **Adopt (Superiority):** Lower bound of `97.5%` CI for `ΔCM_var > ₹0` AND no operational guardrail breached.
  - **Reject:** Upper bound of `97.5%` CI for `ΔCM_var < ₹0` OR severe guardrail breach (e.g., SLA `< 70%` or refund GMV `> 6%`).
  - **Inconclusive:** `97.5%` CI spans `₹0`. Do not scale as proven profitable; either keep ₹25 paid control, re-size with CUPED, or register a formal `Δ_NI` margin for a non-inferiority test.
- **Verified Sample-Size Table (Equal-Allocation Two-Sided Normal Approximation):**
  - Formula: `n = ceil(2 × σ² × (z_(1−α/2) + z_power)² / MDE²)`.
  - Full-precision control-arm SDs from `experiment_user_metrics` (`n = 20,902`): **`σ_CM = ₹98.7427694312`**, **`σ_orders = 1.4578654725`**.
  - **Rounding reconciliation vs. rounded SDs (`₹98.74` / `1.4579`):** Rounded `98.74` gives `6,122` (unadj.) / `7,414` (Bonf.) for `₹5` MDE vs. full-precision `6,123` / `7,415` (`+1`/arm). Rounded `1.4579` gives `13,347` (unadj.) / `16,163` (Bonf.) for `0.05 orders` MDE vs. full-precision `13,346` / `16,162` (`−1`/arm). `₹10` MDE is identical (`1,531` / `1,854`).
  - **Correction to v1.0:** **`18,369` total customers (`₹5` MDE unadjusted) does NOT exceed 42,000** (`43.7%` of 42,000; Bonferroni `22,245` is `53.0%`). Only **`0.05 orders/user` Bonferroni (`48,486` total, `115.4%`) exceeds 42,000**. All sizing assumes equal variance and sufficient *currently eligible* active users.
  - **Per-comparison vs. joint power:** Listed `80%` power applies **per comparison** (`T1 vs. C` or `T2 vs. C`), **not** joint power across both comparisons simultaneously (`< 80%`).

| Outcome | Observed SD (Full) | MDE | α (Adjustment) | Power | Req. / Arm | 3-Arm Total | % of 42k | Feasibility vs. 42k |
| --- | ---: | --- | --- | --- | ---: | ---: | ---: | --- |
| Night pre-store variable CM (₹/user) | 98.742769 | ₹5.00 / user | 0.050 (Unadjusted) | 80% (per comp.) | **6,123** | **18,369** | 43.7% | `FEASIBLE_IF_ELIGIBLE` |
| Night pre-store variable CM (₹/user) | 98.742769 | ₹5.00 / user | 0.025 (Bonferroni (2 vs. ctrl)) | 80% (per comp.) | **7,415** | **22,245** | 53.0% | `FEASIBLE_IF_ELIGIBLE` |
| Night pre-store variable CM (₹/user) | 98.742769 | ₹10.00 / user | 0.050 (Unadjusted) | 80% (per comp.) | **1,531** | **4,593** | 10.9% | `FEASIBLE_IF_ELIGIBLE` |
| Night pre-store variable CM (₹/user) | 98.742769 | ₹10.00 / user | 0.025 (Bonferroni (2 vs. ctrl)) | 80% (per comp.) | **1,854** | **5,562** | 13.2% | `FEASIBLE_IF_ELIGIBLE` |
| Night delivered orders (orders/user) | 1.457865 | 0.05 orders / user | 0.050 (Unadjusted) | 80% (per comp.) | **13,346** | **40,038** | 95.3% | `TIGHT_CAPACITY` |
| Night delivered orders (orders/user) | 1.457865 | 0.05 orders / user | 0.025 (Bonferroni (2 vs. ctrl)) | 80% (per comp.) | **16,162** | **48,486** | 115.4% | `EXCEEDS_42K_BASE` |

- **Duration & Stopping Rules:** Minimum 4–8 full weekly cycles (28–56 nights) to smooth day-of-week variance. Pre-specify weekly safety checks for severe SLA collapse (`< 70%`), refund spikes (`> 6%`), or fee-assignment compliance defects (`> 0%` non-compliance).

---

## Appendix C — Management KPI Scorecard

| KPI | Observed Baseline | Proposed Target / Gate | Cadence | Owner |
| --- | --- | --- | --- | --- |
| Night Contribution After Fixed Costs | −₹6,31,513 (8 wks, Scen A) | ≥ ₹0 (breakeven gate before expansion; period-matched) | Weekly | Finance |
| Contribution per Night Order | −₹21.52 | ≥ ₹0.00 / order | Weekly | Finance |
| Variable CM per Assigned Customer (ITT) | Ctrl ₹40.30 vs. Treat ₹27.82 (Δ −₹12.48) | Superiority vs. ₹25 control (or pre-agreed Δ_NI margin) | Experiment End / Bi-weekly | Data & Experimentation |
| Orders per Store-Night (Density) | 32.75 (overall; 22.59–44.96 city range) | ≥ 48 orders (current economics ceil BE) | Daily / Weekly | Operations & Growth |
| Night Average Order Value (Gross GMV) | ₹475.08 (vs. day ₹575.30) | ≥ ₹572.90 standalone BE (or ₹540 w/ ₹20 fee) | Weekly | Product & Growth |
| Delivery Fee Realization | ₹11.58 (control ₹25 / free ₹0) | ≥ ₹18–₹20 (proposed test range) | Weekly | Finance & Product |
| Rider Cost per Night Order | ₹58.00 (flat 00–03 IST) | ≤ ₹50–₹54 via batching audit (conditional) | Weekly | Operations |
| Night Refund Incidence (%) | 4.62% (vs. day 2.99%) | Guardrail: ≤ 4.62% (no worsening during tests) | Weekly | Operations |
| Night Refunded GMV Rate (%) | 2.72% (vs. day 1.81%) | ≤ 2.00% directional reduction goal | Weekly | Operations & Finance |
| Night SLA Attainment (%) | 80.31% (15m target) | Guardrail: ≥ 80% during hub/pricing tests | Daily / Weekly | Operations |
| Actual Night Delivery Duration | 12.51 min (vs. day 9.12 min) | Guardrail: ≤ 13.0 min mean | Daily / Weekly | Operations |
| Night Window Repeat Rate (%) | 85.72% (7,687/8,968) | Monitor ≥ 80% during fee changes (not LT retention) | Bi-weekly | Growth & Product |

---

## Appendix D — Risk & Limitations Register

| Risk | Potential Decision Impact | Mitigation |
| --- | --- | --- |
| Undocumented randomization mechanism | Biases causal ITT estimates if assignment correlates with unobservables | Audit engineering logs; re-randomize cleanly in follow-up RCT |
| Short 8-week post-launch window | Misses long-term habit formation or churn effects | Track cohort repeat beyond 8 weeks; do not equate repeat rate w/ retention |
| Uncertain refund accounting treatment | Shifts night CM from −₹6.32L (A) to −₹7.15L (B) or −₹10.11L (C) | Confirm Finance GL treatment of discounts on refunded orders |
| Fixed-cost avoidability undocumented | Overstates savings if dark-store leases/staff are sunk overnight | Complete store-by-store avoidable cost audit in Days 1–30 |
| Untested pricing elasticity | Static S1/S7 scenarios may overstate revenue if paid fee suppresses volume | Test price levels directly via RCT before permanent rollout |
| Store-level interference (SUTVA) | Shared riders & fixed costs couple treatment and control outcomes | Use pre-store CM as primary metric; monitor SLA by store |
| Missing corporate cost categories | Contribution ≠ company-wide net profit (excludes HQ, marketing, tech, tax) | Present CM strictly as operating contribution before overhead |
| Seasonality & external validity | Aug–Nov 2026 may not generalize to festive peaks or monsoon | Re-validate unit economics across multiple quarters |

---

## Appendix E — 30-60-90 Day Implementation Gates

- **Gate 1 (Day 30 — Finance & Ops):** Avoidable fixed-cost sheet signed off for all 16 stores; unconditional free delivery retired; weekly scorecard live; follow-up RCT pre-registered.
- **Gate 2 (Day 60 — Data & Product):** Controlled RCT completed ≥ 4 full weeks with zero compliance error and guardrails intact; hub consolidation pilot evaluated on actual net contribution delta.
- **Gate 3 (Day 90 — CFO & Leadership):** Go/no-go decision per market — expand **only** where post-fixed CM ≥ ₹0 under Scenarios A & B with validated RCT unit economics.

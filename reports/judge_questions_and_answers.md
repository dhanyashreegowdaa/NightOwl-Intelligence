# NightOwl Intelligence — 26 Judge Questions & Evidence-Grounded Answers

1. **Why remove 3,702 duplicate rows instead of 1,133?** `1,133` rows were byte-identical across all 15 columns; standardizing city spellings and UTC→IST timestamps exposed `2,569` additional semantic duplicates sharing the same `order_id` (`1,133 + 2,569 = 3,702`).
2. **Why weren't negative refund rows deleted as duplicates?** Official docs define refunds as separate negative rows linked via `order_id`. We deduplicated only duplicate refund copies (`42` exact + `81` semantic, preventing `₹40,235.69` inflation) and preserved `10,005` unique refunds.
3. **Why exclude test orders and cancelled orders?** `questions.md` mandates cleaned delivered orders only. We excluded `900` QA test rows and quarantined `8,661` cancelled orders separately for auditing.
4. **How were UTC timestamps handled?** All `102,224` raw `legacy_pos` rows had ISO-8601 `Z` UTC timestamps (0 row-level mismatches vs `source_system`); converted once to IST (`UTC+05:30`) prior to launch/night boundary classification.
5. **Why is night contribution negative if variable CM is +₹48.71/order?** Variable CM covers rider (`₹58`) + packaging (`₹7`) for 86.4% of orders, yielding `₹14.29L`, but fixed dark-store costs (`₹2,300 × 896 = ₹20.61L`) exceed that by **`₹6,31,513.43`** at `32.75 orders/sn`.
6. **Is −₹6.32L company-wide net profit?** No — it is **contribution margin** excluding corporate overhead, marketing, technology, and taxes.
7. **How does refund ambiguity affect the verdict?** `cost_sheet.json` leaves refund reversal unspecified. Across Scenarios A (`0%`), B (`22%`), and C (`100%`), night CM spans `−₹6.32L` to `−₹10.11L` — unprofitable in **every** scenario.
8. **Why does Gurugram differ from Hyderabad in "worst city"?** Gurugram has the largest **absolute** deficit (`−₹2,65,379.95`, `5,239` orders); Hyderabad has the worst **per-order** deficit (`−₹52.14`/order, `5,061` orders, lowest density `22.59`/sn).
9. **Are higher night on-time % (80.31% vs 66.58%) proof of faster delivery?** No — night SLA target is `15 min` vs day `10 min`. Night is slower in raw minutes (`12.51m` vs `9.12m`).
10. **Why did free delivery increase orders (+14.85%) yet destroy margin (−₹12.48/user)?** Waiving delivery fees directly eroded net revenue without driving enough incremental basket value or profitable new users.
11. **Did free delivery grow new night customers?** No statistically significant conversion increase was detected (`+0.35 pp`, Holm `p=0.5503`); results are consistent with higher frequency among existing night buyers.
12. **Can we prove causality from the A/B experiment?** Causal interpretation is **conditional** — the original randomization/assignment script is undocumented, and passing SRM (`p=0.3389`) does not prove flawless randomization.
13. **Why use all 42,000 assigned users in Q12?** Intent-to-Treat (ITT) prevents selection bias; dropping zero-order users (`16,476` ctrl / `16,556` trt) would artificially inflate order rates.
14. **Did free delivery cannibalize daytime orders?** No statistically significant evidence of daytime cannibalization was detected (does not prove exact zero effect).
15. **What is the break-even order density?** Continuous theoretical break-even is `47.22 orders/store-night` (`+44.18%` lift); operational integer target is **`48 orders/store-night`** (`+46.57%` lift).
16. **Why select `gbr_pooled` in Phase 8A?** Lowest chronological validation 7-day WAPE (`14.73%`), ahead of holdout evaluation (`14.53%` WAPE, `83.93%` 80% coverage). We honestly note its gain over `historical_mean` is modest (`+0.11%`).
17. **How was data leakage prevented in forecasting?** Strict chronological splits (`2026-10-19`–`11-08` validation, `2026-11-09`–`11-22` unseen holdout), past-only lags/rolling stats, and recursive multi-step predictions.
18. **What do `2/10` viable stress scenarios mean?** Only that 2 of 10 deterministic assumption shocks stayed `>= ₹0` CM — **NOT** a `20%` probability.
19. **Is the optimizer solution globally optimal?** No — multi-start SLSQP solves bilinear/trilinear revenue-cost products locally (`FEASIBLE_LOCAL`).
20. **Can Zippto break even without growing order volume?** Mathematically feasible under default illustrative bounds (`6.69%` RMS locked-volume multi-lever solution), **but** unverified fee elasticity/churn means it must be pilot-tested first.
21. **How does the AI research analyst prevent hallucinations?** Arbitary NL2SQL is disabled. Only 29 approved read-only tools execute; numerical claims undergo deterministic provenance + semantic claim-binding verification against evidence records (`39/42` frozen Holdout v2; `6/6` security).
22. **What happens without an external API key?** Full deterministic `Local analytical mode` works completely offline with zero cost.
23. **Is live external LLM tested?** No — honestly marked **`NOT TESTED`** because no `RESEARCH_API_KEY` is configured.
24. **What is the Shapley bridge in Phase 8D?** An exact 64-coalition accounting decomposition of the financial formula (`₹0.000000` reconciliation error) — explicitly **not** ML SHAP or causal inference.
25. **How can another evaluator reproduce this?** Clone private repo, checkout `feat/phase-6c-institutional-ux`, follow `PORTABLE_SETUP.md`, transfer `data/raw/` securely, run `.\start_app.ps1` and `pytest`.
26. **What would reverse the CFO recommendation?** Verified net refund loss `> 40%`, pilot fee retention failing margin-neutrality vs control, verified avoidable fixed cost `< 40%`, or sustained density `>= 48 orders/sn`.

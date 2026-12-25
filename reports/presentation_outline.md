# NightOwl Intelligence — 10-Slide Competition Presentation Outline

1. **Title & Business Problem:** *Zippto Night Owl — Are late-night orders making or losing money?* (Speaker: frame 16 weeks, 4 cities, 16 night-enabled stores, static snapshot ending 22 Nov 2026).
2. **Data Integrity & Methodology:** `340,249` raw → `316,981` delivered (`3,702` exact+semantic duplicates, `102,224` UTC rows, `10,005` refunds reconciled, `9/9` SHA-256 unchanged).
3. **Executive Financial Findings:** Night CM `−₹6,31,513.43` (`−₹21.52`/order) vs Day `+₹97.17`/order; positive var CM (`+₹48.71`/order, `86.4%` orders) absorbed by `₹20.61L` fixed costs; Scen A/B/C span.
4. **Market Intelligence:** Bengaluru `−₹17.8k`, Mumbai `−₹84.4k`, Gurugram `−₹2.65L` (worst total), Hyderabad `−₹2.64L` (`−₹52.14`/order, worst unit); `1/16` stores positive (`SBEN01`). *(Chart: `reports/screenshots/overview_1440x900.png`)*
5. **Experiment Evidence (`n = 42,000` ITT):** Orders `+14.85%` (`p=1.66e-10`), conversion `+0.35 pp` (NS), var CM `−₹12.48`/user (`p=5.50e-48`); undocumented randomization caveat.
6. **Predictive Demand Intelligence (Phase 8A):** Chronological holdout `gbr_pooled` (`7d` WAPE `14.53%`, `80%` cov `83.93%`); projected demand still below `47.22` BE density.
7. **Strategic Optimization (Phase 8B):** Balanced multi-lever (`5.59%` RMS) vs locked-volume (`6.69%` RMS) vs infeasible fee/rider-alone caps; `2/10` deterministic shocks viable (not probabilities).
8. **Evidence-Grounded AI Research (Phase 8C):** 29 approved read-only tools, semantic claim binding, `39/42` frozen Holdout v2, `6/6` security, offline local mode. *(Chart: `reports/screenshots/research_1440x900.png`)*
9. **Explainable Decision Intelligence (Phase 8D):** CFO Profile #1 `Fixed-Cost Reduction` (`87.4/100`, max regret `₹0`), exact Shapley accounting bridge, OAT sensitivity `73.3%` stable. *(Chart: `reports/screenshots/decision_1440x900.png`)*
10. **CFO Recommendation & 90-Day Roadmap:** *Selective Continue & Restructure* — stop unconditional free delivery, audit refund recovery & fixed-cost avoidability, pre-register 3-arm pilot (`n=7,415/arm` Bonferroni `α=0.025`), human approval required.

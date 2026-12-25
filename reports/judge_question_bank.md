# NightOwl Intelligence — 32-Question Judge Question Bank

1. **Why should we trust your financial numbers?** Independently recomputed in Phase 9B from raw CSVs + `cost_sheet.json` + DuckDB + FastAPI; matched within `< ₹0.01` (`|after_a − (var_cm − fixed)| = 2.0e-9`).
2. **Why is night CM negative if variable CM is +₹48.71/order?** `₹14.29 L` var CM cannot absorb `₹20.61 L` fixed store costs (`₹2,300 × 896`) at `32.75 orders/sn` (needs `47.22` cont. / `48` target).
3. **Is −₹6.32 L equivalent to company-wide net profit?** No — it is contribution margin excluding overhead, marketing, tech, and taxes.
4. **How did you handle refund accounting ambiguity?** `cost_sheet.json` leaves refund reversal unspecified; Scenarios A (`0%`), B (`22%`), and C (`100%`) show loss across every case (`−₹6.32 L` to `−₹10.11 L`).
5. **Why remove 3,702 duplicates instead of 1,133?** `1,133` byte-identical + `2,569` semantic city/timezone duplicates after standardization.
6. **How did you preserve legitimate refunds?** Refunds are negative rows linked by `order_id`; dropped only `123` duplicate refund copies (preventing `₹40,235.69` inflation), preserved `10,005` unique refunds.
7. **How were UTC timestamps fixed?** All `102,224` `legacy_pos` rows had ISO-8601 `Z` UTC timestamps (0 mismatches vs `source_system`); converted once to IST before boundary classification.
8. **Why does Gurugram differ from Hyderabad as "worst city"?** Gurugram = worst **total** deficit (`−₹2,65,379.95`); Hyderabad = worst **per-order** deficit (`−₹52.14`/order, density `22.59`/sn).
9. **Are higher night on-time % (80.31% vs 66.58%) faster delivery?** No — night SLA is `15m` vs day `10m`; actual avg duration is slower at night (`12.51m` vs `9.12m`).
10. **Is 85.72% window repeat long-term retention?** No — it measures customers placing ≥2 night orders inside the 8-week post-launch window.
11. **Why does free delivery increase orders (+14.85%) while hurting margin (−₹12.48/user)?** `₹168.29` delivery fee foregone per incremental night order exceeds incremental goods margin.
12. **Did free delivery grow new night buyers?** No statistically significant conversion increase (`+0.35 pp`, Holm `p=0.5503`); consistent with higher frequency among night buyers.
13. **Can your experiment establish causality?** Conditionally only — exact assignment/randomization code is undocumented; SRM pass (`p=0.3389`) does not prove flawless randomization.
14. **Why include zero-order users in Q12?** Full `42,000` ITT denominator avoids selection bias.
15. **What does CUPED add?** Reduces variance using pre-treatment covariates without altering unbiased treatment-effect direction.
16. **Can you estimate price elasticity from this experiment?** No — a single `₹0` vs paid comparison cannot identify elasticity across arbitrary fee hikes.
17. **What future experiment do you recommend?** CFO Memo `v1.1` 3-arm pricing/MOV pilot (`n=7,415/arm` at Bonferroni `α=0.025`, `80%` power for `₹5` MDE; verify active eligible base first).
18. **Why select `gbr_pooled` for forecasting?** Lowest chronological validation 7d WAPE (`14.7251%` vs mean `14.7420%`, **`0.11%` relative gain**; unseen holdout **`2.38%` relative**).
19. **How was forecast leakage prevented?** Strict chronological splits, past-only lags, recursive multi-step forecasts, mutation-invariance Pytest.
20. **Why not deep learning for forecasting?** Only 56 post-launch nights — shallow regularized models & baselines generalize better and stay explainable.
21. **What drives the optimization outputs?** Multi-start SLSQP over illustrative bounds, weights, and `compute_scenario` (`FEASIBLE_LOCAL`, not guaranteed global optimum).
22. **Do `2/10` viable stress shocks mean 20% probability?** No — deterministic shocks, NOT probabilities.
23. **Can Zippto break even without volume growth?** Mathematically feasible at `6.69%` RMS locked-volume inside default bounds, but retention must be pilot-tested.
24. **Why did you select DuckDB?** Embedded columnar SQL engine querying 317k+ rows in milliseconds, zero server overhead, native Parquet support, strict `read_only=True` serving.
25. **Is your research terminal actually AI-powered?** It is an evidence-grounded orchestrator with an optional OpenAI-compatible LLM provider; **default is deterministic `Local Analytical Mode` (`29` tools)** and live external LLM calls are honestly **`NOT TESTED`** (no API key).
26. **How do you prevent hallucinated answers?** Arbitrary NL2SQL disabled; 29 parameterized tools only; deterministic provenance + semantic claim-binding verification (`18/18` Phase 9.3, `11/11` fabricated claims rejected).
27. **What is the Shapley bridge?** Exact 64-coalition accounting decomposition of `compute_scenario` (`₹0.00` error) — explicitly NOT ML SHAP or causal inference.
28. **How is the app secured?** Narrow CORS, read-only DB, prompt-injection/SQL/PII guards, formula-safe CSV (`sanitize_csv_cell`), XSS-escaped HTML, zero secrets committed.
29. **What happens if the original dataset changes?** `test_raw_files_unchanged` detects any SHA-256 mismatch immediately; pipelines regenerate DuckDB deterministically.
30. **How reproducible is the project?** `scripts/setup.ps1`, pinned `requirements.txt` (incl. FastAPI/Uvicorn/Pydantic/httpx/Jinja2), `frontend/package-lock.json`, `PORTABLE_SETUP.md`.
31. **What would you do differently with more data?** Multi-year seasonality, store lease/catchment/capacity covariates, stockout logs, and audited assignment hashing.
32. **What differentiates NightOwl from a static dashboard?** Full verified decision chain — audited economics → causal ITT → forecasting → optimization → 29-tool research → explainable MCDA/regret/roadmap — grounded in one single source of truth.

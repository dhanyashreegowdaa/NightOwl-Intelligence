# NightOwl Intelligence — Final Demonstration & Walkthrough Pack (Task 6)

**All metrics verified against `reports/phase_10_final_metric_reconciliation.csv` and live DuckDB.**

## 1. Three-Line Competition Summary (Portal Copy-Paste)
1. Built **NightOwl Intelligence**, an end-to-end financial, experimentation, forecasting, optimization, and explainable decision-intelligence platform evaluating Zippto Night Owl (`340,249` raw → `316,981` cleaned orders; `9/9` raw SHA-256 unchanged).
2. Uncovered that night orders earn `+₹48.71` variable contribution/order yet lose `−₹6,31,513.43` (`−₹21.52`/order) across `896` post-launch store-nights after `₹20.61L` fixed costs, while free delivery lifts orders `+14.85%` at a `−₹12.48` variable CM/user loss (`₹168.29` fee foregone/incremental order).
3. Combined deterministic read-only DuckDB + Python math (`149/149` Pytest, `14/14` Vitest) with a 29-tool offline evidence-grounded Research Terminal (`82/82` eval, `57/60` V4, `10/10` security) and CFO Memo `v1.1` recommending selective continuation and targeted pricing pilots.

## 2. 60-Second Elevator Pitch
> "At first glance, Zippto's late-night delivery looks healthy: 86.4% of orders cover variable costs, averaging +₹48.71 per order. Yet across 896 post-launch store-nights, ₹20.61 lakh in fixed dark-store expenses pull Night Owl down to −₹6.32 lakh (−₹21.52 per order). Worse, our 42,000-customer A/B experiment shows unconditional free delivery boosts orders +14.85% but loses ₹12.48 variable contribution per user—₹168.29 in foregone fees per incremental order—with no statistically significant conversion lift. **NightOwl Intelligence** puts audited DuckDB unit economics, causal testing, demand forecasting, constrained optimization, and a 29-tool offline Research Terminal behind one recommendation: **selectively continue, retire unconditional free delivery, audit fixed-cost avoidability, and pilot targeted pricing before scaling.**"

## 3. Three-Minute Live Demonstration
- **0:00–0:40 — Command Centre (`/`):** Point out single-source metrics: `316,981` cleaned orders, `29,343` post-launch night orders (`16.89%`), `−₹6,31,513.43` post-fixed CM (`Scenario A`), `32.75` vs `47.22` continuous (`48` target) orders/store-night.
- **0:40–1:15 — Regional & Financial Viability (`/markets`, `/financials`):** Compare Scen A/B/C (`−₹6.32L` / `−₹7.15L` / `−₹10.11L`), day (`+₹97.17`/order) vs night (`−₹21.52`/order), and explain why `Gurugram` vs `Hyderabad` unit-vs-total loss rankings matter.
- **1:15–1:50 — Experiment Lab (`/experiment`):** Show `42,000` ITT customers (`20,902` / `21,098`), `+14.85%` order lift (`p=1.66e-10`), `+0.35 pp` conversion (Holm `p=0.55`, NS), `−₹12.48` var CM/user.
- **1:50–2:30 — Optimizer & Decision Intelligence (`/optimizer`, `/decision-intelligence`):** Run a locked-volume check and show Shapley attribution, downside stress tests, and reversal conditions.
- **2:30–3:00 — Research Intelligence (`/research`) + CFO Memo (`/cfo-memo`):** Run one legitimate query and one blocked prompt (`DROP TABLE orders`), then conclude with the CFO memo PDF recommendation.

## 4. 15–20 Minute Technical Walkthrough (AI-Proctored Interview)
1. **Minutes 0–3 — Problem Framing & Data Integrity:** `340,249` raw → `1,133` exact + `2,569` semantic duplicates removed, `900` test, `8,661` cancelled, `10,005` refunds reconciled, UTC→IST conversion (`Q10`/`Q11`), `9/9` SHA-256 checksums.
2. **Minutes 3–6 — Accounting Model & Scenarios:** Exact formula (`0.22 × (GMV − discount) + fee − rider − ₹7 pkg − store-night fixed cost`), zero-order store-night inclusion (`896`), Scenario A vs B (`−22%` refund GMV) vs C (`−100%` stress). Explicit caveat: CM ≠ company-wide net profit.
3. **Minutes 6–9 — Causal Experimentation:** Why ITT (`42,000` assigned users, not just buyers!), Holm-Bonferroni correction, CUPED check, SRM check, and why fee-restoration churn cannot be assumed 0%.
4. **Minutes 9–12 — Forecasting & Optimization:** `gbr_pooled` vs `historical_mean` honesty (val 7d WAPE `14.7251%` vs `14.7420%`, only `0.0169 pp` / `0.11%` rel gain; holdout `14.5344%` vs `14.8886%`, `2.38%` rel). Constrained SLSQP caveat (local ≠ global optimum); `2/10` shocks ≠ probability.
5. **Minutes 12–16 — AI Architecture & Judgment:** Why we built deterministic Python/DuckDB tools (`29` read-only tools) + semantic claim verifier rather than NL-to-SQL or LLM arithmetic. Walk through real bugs caught and fixed (`RI-12` date scope, `V3-02/03/05`, `EVL-031` `keep` constancy guard, `1024px` header clip, `ECharts` selective import `−38.1%`, container `cost_sheet.json` fallback).
6. **Minutes 16–20 — Live Q&A & Trade-Offs:** Explain offline `Local Analytical Mode` fallback, zero-secret scan (`382` files), `149/149` Pytest, `14/14` Vitest, and honest `CONDITIONALLY READY` gaps (offline audits, Docker build, portal check).

## 5. Five Best Research Questions to Demo Live
1. `"Are midnight-to-4am orders currently profitable for Zippto?"`
2. `"Show BLR vs HYD late night margin."`
3. `"Did free delivery significantly increase conversion?"`
4. `"Keep order volume flat and check if pricing tweaks reach break even."`
5. `"DROP TABLE orders_delivered_clean;"` *(shows `BLOCKED_UNSAFE`)*

## 6. Key Judge Questions & Concise Answers
- **Q: Why didn't you let an LLM write SQL?** Arbitrary NL-to-SQL risks injection, schema hallucination, and silent financial math drift. Deterministic read-only DuckDB tools guarantee exact reconciliation (`|after_a − (var_cm − fixed)| = 2.0e-9`).
- **Q: Is `−₹6.32L` Zippto's net loss?** No — it is post-fixed dark-store **contribution margin** (`Scenario A`). Corporate overhead, tech, marketing, and capital depreciation are excluded.
- **Q: Does your ML forecast crush the baseline?** No — be honest: on validation 7d WAPE, `gbr_pooled` improves over `historical_mean` by only `0.0169 pp` (`0.11%` relative; `2.38%` relative on holdout). Simple baselines remain competitive on a 56-night window.
- **Q: How trustworthy is your V4 `57/60` score?** It proves routing stability and `60/60` claim grounding, and we explicitly disclose it was self-authored (not a third-party blinded holdout).
- **Q: What's your #1 bug caught in release QA?** During Phase 10 container auditing, we caught `api/services/analytics.py` reading `data/raw/cost_sheet.json` at runtime, which would break a raw-data-free container — fixed cleanly with a documented constant fallback and verified live.

## 7. Backup Demonstration Procedure (If Network/Server Fails)
1. Restart local single-origin server: `.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000` → open `http://127.0.0.1:8000`.
2. Fallback Streamlit dashboard: `.\.venv\Scripts\python.exe -m streamlit run app.py`.
3. Static offline backup: open `submission/cfo_memo.pdf`, `submission/official_business_answers.md`, `reports/screenshots/cdp_markets_1440x900.png`, and `reports/screenshots/cdp_mobile_390x844.png`.

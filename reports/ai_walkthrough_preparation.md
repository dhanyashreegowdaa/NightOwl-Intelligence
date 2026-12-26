# 20-Minute AI Walkthrough Preparation Guide - NightOwl Intelligence

**Solo Competition Reminder:** The registered participant must **personally** understand, verify, and defend every analytical choice, SQL query, statistical assumption, and AI-use decision. Final score = **50% project + 50% AI walkthrough**.

---

## 1. Suggested 20-Minute Walkthrough Structure
- **0:00–2:30:** Problem framing & executive verdict (`+₹48.71` var CM vs `−₹6,31,513.43` post-fixed CM; stop unconditional free delivery).
- **2:30–5:30:** Data cleaning & timezone normalization (`340,249 → 316,981`, `1,133` exact + `2,569` semantic dup, `102,224` UTC rows).
- **5:30–8:30:** Unit economics, zero-order store-nights (`896` active + `16` spillover), refund Scenarios A/B/C, Gurugram vs Hyderabad.
- **8:30–12:00:** A/B experiment (42k ITT, SRM, Holm-Bonferroni, **`+36.57% → −0.03%` weekly novelty decay**, `−₹12.48`/user).
- **12:00–14:30:** Bonus analysis (daytime spillover `p=0.9602`, `7d/14d` forecasting honesty vs missing `28d`, 29-tool offline research chat).
- **14:30–17:30:** Live demo (Overview → Financials → Experiment → Research + blocked SQL injection) & 1-page CFO memo.
- **17:30–20:00:** AI judgment, documented AI errors caught, limitations, and Q&A.

---

## 2. Core Walkthrough Questions & Sharp Grounded Answers

### Data Cleaning & SQL
- **Q: Why did you remove `3,702` duplicates instead of `1,133`?**  
  Only `1,133` rows were byte-identical across all 15 columns. After standardizing 13 raw city spellings into 4 canonical cities and converting `102,224` UTC (`legacy_pos`) timestamps to IST, we uncovered **`2,569` additional semantic duplicates** sharing the same `order_id` (`1,133 + 2,569 = 3,702`), leaving `0` conflicts.
- **Q: Why didn't you delete the `10,005` negative-GMV rows?**  
  They are legitimate `-R` refund rows linked to parent delivered orders (not corrupted records or duplicates). We deduplicated `42` exact + `81` semantic duplicate refund rows (preventing `₹40,235.69` inflation) and kept all `10,005` unique refunds in a separate reconciled ledger attributed to the parent order's date, city, and day/night window.
- **Q: Why do `900` test orders explain `discount > GMV` and orphan foreign keys?**  
  Every single non-refund row with `discount > GMV` (`171`) and every orphan `customer_id` (`917` raw rows) belonged to `C_TEST_QA` (`is_test = True`, `gmv = ₹1`). Once excluded, non-test orphan FKs and invalid delivery times both drop to **`0`**.

### Timezone Normalization
- **Q: How did you verify UTC vs IST without double-converting?**  
  Row-level SQL (`q11_raw_utc_rows.sql`) proved 100% agreement between ISO-8601 `Z`/`+00:00` suffix and `source_system = 'legacy_pos'` (`102,224` raw rows, `0` mismatches). Only those rows were converted UTC→`Asia/Kolkata` (+05:30), once, while `app` timestamps (`238,025` raw rows) were localized directly as IST.

### Unit Economics & Zero-Order Store-Nights
- **Q: Why does Night Owl lose money if `86.40%` of orders are profitable before fixed costs?**  
  Average variable contribution is `+₹48.71`/order (`₹14,29,287` total), yet `896` store-nights × `₹2,300` = **`₹20,60,800`** fixed night dark-store cost leaves **`−₹6,31,513.43` (`−₹21.52`/order)** under Scenario A (and `−₹7.15 L` / `−₹10.11 L` under B/C). Break-even needs **`47.22` continuous (`48` target)** orders/store-night vs **`32.75`** actual.
- **Q: Were there zero-order store-nights?**  
  Across the 56 true operating nights (`28 Sep – 22 Nov 2026 IST`, `16 × 56 = 896`), all `896` had ≥ 1 delivered order (`0` zero-order operating nights). The `16` zero-order calendar slots flagged on `2026-11-23` (`DQ-13`) contained only `36` post-window `REFUNDED` spillover rows from `2026-11-22` evening orders. Our SQL (`q06_contribution_margin.sql`) still reads directly from `night_store_calendar` so any zero-order store-night would automatically carry `₹2,300`.
- **Q: Which city is worst?**  
  Always distinguish unit vs total: **Hyderabad** is worst **per order** (`−₹52.14`/order, `−₹2,63,896`), while **Gurugram** is worst in **total loss** (`−₹2,65,380`, `−₹50.65`/order).

### Experiment Methodology & Statistical Uncertainty
- **Q: Why use all `42,000` assigned users instead of only buyers?**  
  That is **Intent-to-Treat (ITT)**. Filtering to buyers introduces post-treatment selection bias because free delivery changes who buys. Preserving `16,476` control and `16,556` treatment zero-night users gives unbiased causal policy estimates (conditional on assignment validity).
- **Q: What was the single biggest experiment surprise?**  
  **Weekly novelty decay.** Although the pooled 8-week night-order lift is `+14.85%` (`p=1.66e-10`), breaking it down by week shows **`+36.57%` in Week 1 collapsing to `−0.03%` in Week 8** — suggesting short-term novelty rather than lasting habit formation.
- **Q: Can you claim free delivery didn't affect conversion or daytime orders?**  
  No — absence of statistical significance is **not** proof of zero effect. We say: *"No statistically significant conversion increase was detected (Holm `p=0.550`), and no statistically significant evidence of daytime cannibalization was detected (Holm `p=0.550`)."*

### Forecasting & AI Limitations
- **Q: Did your ML forecasting model beat simple baselines?**  
  Barely — and we report that honestly: `gbr_pooled` beat `historical_mean` by just **`0.0169 pp` (`0.11%` relative)** on validation 7d WAPE (`14.7251%` vs `14.7420%`), and `0.35 pp` (`2.38%` relative) on unseen holdout. Also, we implemented **7d and 14d** horizons, **not** a 28-day (4-week) forecast (`PARTIAL`).
- **Q: Where did AI go wrong, and how did you catch it?**  
  Give 2–3 concrete examples straight from Page 12 of the PDF:
  1. Early AI drafts claimed *"every night order covers variable costs"* and *"no conversion effect"* → audit corrected to `86.40%` and statistically precise wording.
  2. `FinancialPerformancePage.tsx` Day column accidentally used `night.net_revenue` → caught in review.
  3. Phase 10.2 `keep` regex broke `EVL-031` (`81/82` eval) → caught by Pytest and fixed with a constancy-adjective guard (`82/82`).
  4. Container audit caught `api/services/analytics.py` reading `data/raw/cost_sheet.json` and `Dockerfile` pulling Streamlit/requests/charset-normalizer → fixed with `requirements-api.txt` + fallback.
- **Q: Why isn't your Research Chat using an LLM to write SQL?**  
  Deterministic engineering beats hallucinated math. Our 29 approved read-only tools guarantee `1e-9` financial reconciliation, zero prompt-injection SQL risk, zero PII exposure, and full offline functionality without paid API keys.

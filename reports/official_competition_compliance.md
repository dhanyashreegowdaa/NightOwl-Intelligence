# Official Competition Compliance Audit - NightOwl Intelligence

**Competition:** AccioJob India AI Open - Round 2  
**Track:** Data Analyst (Gen AI) - Build  
**Official Deadline:** **December 27, 2026, 11:59 PM IST**  
**Public Dashboard Availability:** Required **without login until January 31, 2027**  
**Participation & AI Policy:** Solo participation; AI tools permitted with transparent disclosure  
**Scoring Structure:** **`100` core points + up to `30` bonus points (capped at `100`)**; **individual bonus-item weights are unconfirmed**. Final competition score = **`50%` project + `50%` AI walkthrough**.  
**Audit Disclaimer:** Local passing checks do **not** represent official competition scores or access to the official answer key.

---

## 1. Mandatory Requirements (100 Core Points)

| ID | Requirement (Confirmed Weight) | Status | Key Evidence | Remaining Gap |
| --- | --- | --- | --- | --- |
| **M1** | Data quality (`12 pts`) | **VERIFIED** | `src/clean_data.py`, `reports/data_quality_issues.csv` (`DQ-01`-`DQ-16`), `cleaning_summary.json`, `validation_results.md` (`19/19 PASS`) | None locally |
| **M2** | Unit economics (`18 pts`) | **VERIFIED** | `src/unit_economics.py`, `city_profitability.csv`, `hourly_profitability.csv`, `896` store-nights (`0` zero-order operating nights; `16` spillover slots on `2026-11-23` documented) | Refund reversal unspecified in `cost_sheet.json` (Scen A/B/C shown) |
| **M3** | 12 business questions (`20 pts`) | **VERIFIED** | `sql/business_questions/q01`-`q12_*.sql`, `src/business_questions.py`, `submission/official_business_answers.{csv,md}` | None locally |
| **M4** | Experiment analysis (`20 pts`) | **VERIFIED** | `src/experiment_analysis.py`, `experiment_summary.json`, SRM/balance/compliance, 95% CIs, Holm-Bonferroni, CUPED, **weekly novelty decay (`+36.57%` Wk 1 -> `-0.03%` Wk 8)** | Exact randomization mechanism undocumented |
| **M5** | Dashboard + filters (`12 pts`) | **VERIFIED** *(local)* | React + FastAPI + read-only DuckDB + Streamlit fallback. Global **Week (Wk 1-16)**, **Date Range**, **City**, **Experiment Group (All / Control / Free Delivery)**, **Refund Scenario (A/B/C)** + page **Band** & **Store** drill-down; pro-rata fixed-cost handling verified (`₹20,60,800.00` sum). | AccioJob ruling pending on custom React + FastAPI vs Streamlit eligibility |
| **M6** | Exactly 1-page CFO memo (`10 pts`) | **VERIFIED** *(PDF p. 11)* | Standalone **exact 1-page** CFO memo on **Page 11** of `submission/NightOwl_Intelligence_Final_Report.pdf` (decision, 3 proofs, city table, alternatives, risks, 90-day plan) | Legacy `submission/cfo_memo.pdf` is 3 pages; submit final consolidated PDF |
| **M7** | Truthful AI disclosure (`8 pts`) | **VERIFIED** | `reports/ai_usage_log.md`, `submission/ai_usage_disclosure.md`, Final PDF p. 12 (**6 concrete AI errors caught & fixed**) | Solo participant must personally verify and sign authorship |

---

## 2. Bonus Requirements (Up to 30 Points, Capped at 100 — Individual Weights Unconfirmed)

| Bonus Item | Status | Evidence & Honest Caveat |
| --- | --- | --- |
| **Night users ordering more during the day?** | **VERIFIED** | DuckDB Welch test: night users (`n=8,968`, mean `3.4391`) vs day-only (`n=33,032`, mean `3.4373`, diff `+0.0018`, `t=0.0499`, **`p=0.9602`**) -> no difference. ITT `post_day_orders`: `+0.0326` (`+0.95%`, Holm `p=0.5503`, NS). |
| **Four-week night demand forecasting** | **VERIFIED (with single-origin caveat)** | Existing `7d`/`14d` DuckDB tables preserved + standalone read-only **`28d`** pipeline (`src/forecasting/horizon_28d.py`): `28` train nights -> `28` unseen holdout (`448` store-nights), `gbr_pooled` WAPE **`15.09%`** vs `historical_mean` **`15.22%`** (`+0.82%` rel.). Only 1 rolling 28d origin fits in 56 nights; intervals are illustrative, not calibrated coverage guarantees. |
| **Ask-the-data research chat** | **VERIFIED** *(offline mode)* | `src/research/`, 29 approved read-only tools, zero NL-to-SQL, `82/82` eval, `3/3` V3 reg, `39/42` frozen V2, `57/60` self-authored V4 (`60/60` verified, `10/10` security blocked). Live external LLM is **`NOT TESTED`**. |

---

## 3. GitHub & Security Compliance (Honest Scope)

- **GitHub Repository:** **`https://github.com/dhanyashreegowdaa/NightOwl-Intelligence`** — **already published**, **`public`** (`private: false`), created **`2026-12-25T16:36:28Z`** (after Dec 21 Round 2 unlock), `main` @ `fafda50`.
- **Actual Security Checks Performed:** Regex secret/API-key scan and restricted-filename scan across `440` unique Git paths (all 4 commits) and unmounted Docker image `/app` layers returned **0 matched hits**; `.env.example` contains placeholders only; API code uses `customer_id` only inside `GROUP BY`/`COUNT(*)` aggregations.
- **Security Limitations (No Absolute Guarantees):** Automated regex scanning does **not** prove absence of all possible vulnerabilities or novel secret formats. Online `pip-audit`, `npm audit`, clean-venv online install, and external penetration testing remain **`NOT TESTED`**.
- **Pending Publication:** Targeted correction commits (global filters, 28d forecast, final PDF, updated compliance docs) are local only — awaiting approval before `git push`.

---

## 4. Readiness Split

- **Local Readiness:** **VERIFIED** (targeted backend `43/43` + prior full `149/149`, frontend `15/15` Vitest, `0` TS errors, `vite build` PASS, existing Docker container healthy, `12`-page final PDF verified).
- **Live Deployment Readiness:** **NOT DEPLOYED / BLOCKED** awaiting AccioJob response on React+FastAPI eligibility & derived `nightowl.duckdb` hosting permission, plus user approval to deploy through **January 31, 2027**.

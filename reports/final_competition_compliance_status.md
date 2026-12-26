# Final Competition Compliance Status — NightOwl Intelligence

**Competition:** AccioJob India AI Open — Round 2  
**Track:** Data Analyst (Gen AI) — Build (*Zippto Night Owl*)  
**Submission Deadline:** **December 27, 2026, 11:59 PM IST**  
**Required Hosting Continuity:** Through **January 31, 2027** (no login)  
**Audit Date:** 2026-12-26

---

## 1. Dataset Usage & Publication Compliance Assessment

- **What `data/raw/README.md` states:** Describes the 7 data files (`orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_sheet.json`, `cost_rider_by_hour.csv`, `questions.md`). It contains **no explicit redistribution license** for raw CSVs, row-level records, or derived `nightowl.duckdb`.
- **Organizer response status:** AccioJob has **not** responded regarding (1) hosting `nightowl.duckdb` (`96.01 MB`) on a Railway persistent volume, or (2) custom React + FastAPI eligibility vs Streamlit.
- **Compliance stance:** **Silence is NOT treated as authorization.**
  - Raw datasets (`data/raw/`), order-level records, customer-level records, rider IDs, credentials, and `nightowl.duckdb` are **NOT** uploaded to GitHub, Docker Hub, or Railway.
  - Only **privacy-safe aggregated analytical results** (every cell `>= 10` orders/customers, zero identifiers — same class of summary statistics required in the public dashboard and PDF report) are prepared in `data/aggregate/nightowl_aggregate_snapshot.json` (`2.859 MB`). Even for this aggregate snapshot, explicit organizer confirmation remains recommended.

---

## 2. Mandatory & Bonus Rubric Status

| ID | Requirement (Confirmed Weight) | Local Evidence | Compliance / Cloud Status |
| --- | --- | --- | --- |
| **M1** | Data quality (`12 pts`) | `src/clean_data.py`, `reports/cleaning_summary.json`, `validation_results.md` (`19/19`) | **VERIFIED** |
| **M2** | Unit economics (`18 pts`) | `src/unit_economics.py`, `896` store-nights, Scen A/B/C | **VERIFIED** |
| **M3** | 12 business questions (`20 pts`) | `sql/business_questions/q01`–`q12_*.sql`, exact parity in aggregate mode | **VERIFIED** |
| **M4** | Experiment analysis (`20 pts`) | `42,000` ITT, SRM/balance, 95% CIs vs Holm, `"overall downward trend"` | **VERIFIED** |
| **M5** | Dashboard + filters (`12 pts`) | React + FastAPI (`DATA_MODE=aggregate` ready) + **verified Streamlit aggregate fallback** (`streamlit_aggregate_app.py`) | **LOCALLY VERIFIED** · Framework eligibility ruling pending |
| **M6** | Exactly 1-page CFO memo (`10 pts`) | Standalone 1-page memo inside `submission/NightOwl_Intelligence_Final_Report.pdf` (SHA-256 unchanged) | **VERIFIED** |
| **M7** | Truthful AI disclosure (`8 pts`) | `submission/ai_usage_disclosure.md`, `reports/ai_usage_log.md`, PDF disclosure | **VERIFIED** (participant signs authorship) |
| **Bonus** | Day cannibalization, 28d forecast, research chat (up to `30 pts`, capped at `100`) | All 3 verified offline/local; live external LLM **`NOT TESTED`**; individual bonus weights **unconfirmed** | **VERIFIED (caveated)** |

---

## 3. Framework Eligibility Fallback (Streamlit)

- **Existing DuckDB Streamlit fallback** (`app.py` + `pages/1–7_*.py`): Preserved unchanged for local authorized DuckDB runs.
- **New aggregate-only Streamlit fallback** ([streamlit_aggregate_app.py](../streamlit_aggregate_app.py)): Uses ONLY `data/aggregate/nightowl_aggregate_snapshot.json` and summary reports (`0` raw CSVs, `0` customer IDs, `0` DuckDB). Verified via `AppTest` with **`0` exceptions** (`5` tabs: Overview & Filters, City & Hour Economics, 12 Business Questions, Experiment Results, 28-Day Forecast & CFO Summary).
- React dashboard is **preserved completely** without redesign.

---

## 4. Known Security & Verification Limitations

- Regex secret scans and forbidden-key scans returned `0` hits across source files, `git diff`, and `nightowl_aggregate_snapshot.json`, but automated scans do **not** guarantee absence of all novel vulnerabilities.
- Online `pip-audit`, `npm audit` (returned `403` earlier), and live external LLM evaluation remain **`NOT TESTED`**.

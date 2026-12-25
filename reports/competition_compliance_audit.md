# Phase 9A — Official Competition Compliance Audit

**Project:** NightOwl Intelligence  
**Competition:** AccioJob India AI Open — Round 2 (*Data Analyst — Build*)  
**Problem:** *Zippto Night Owl — Are late-night orders making or losing money?*  
**Repository Root:** Discovered dynamically (`Path.cwd()` — no hardcoded local user paths)  
**Branch:** `feat/phase-6c-institutional-ux` (checkpoint `dac6ffe`)

## 1. Official Source Materials Inspected Inside Repository

| Source File | Present | Contents / Scope |
| --- | :---: | --- |
| `data/raw/README.md` | YES | Dataset v1.1 overview, file list, 16-week window starting 3 Aug 2026 |
| `data/raw/questions.md` | YES | Authoritative 12 business questions & definitions (Night, Since launch, Cleaned data, Costs) |
| `data/raw/cost_sheet.json` | YES | `gross_margin_on_goods=0.22`, `packaging_cost_per_order=7.0`, `night_store_cost_per_store_per_night_inr=2300.0` |
| `data/raw/cost_rider_by_hour.csv` | YES | Hourly rider cost lookup (24 IST hours) |
| Official scoring rubric / bonus rules PDF | **NO** | Not included in repository → marked **UNVERIFIED** |
| Official submission portal format / deadline | **NO** | Not included in repository → marked **UNVERIFIED** |
| Official dataset redistribution license | **NO** | Not granted in `data/raw/README.md` → kept excluded from Git (`UNVERIFIED`) |

## 2. Official 12 Business Questions Compliance

All **12/12** official questions (`Q1–Q12`) are implemented with:
- Direct validated answers (`reports/business_questions_answer_table.csv` / `.md` / DuckDB `business_questions_answers`)
- Explicit units, numerators/denominators, and IST date scopes
- Independently executable SQL files (`sql/business_questions/q01_*.sql` through `q12_*.sql`)
- Reproducible Python pipeline (`src/business_questions.py`) & validator (`src/validate_business_questions.py`)
- Automated Pytest assertions (`tests/test_business_questions.py`)
- Methodological caveats (Q5 SLA difference `15m` vs `10m`; Q6 contribution margin ≠ net profit; Q10 exact + semantic duplicates; Q11 raw UTC rows; Q12 full 42,000 ITT denominator)

## 3. Distinction: Official Requirements vs. Internally Proposed Advanced Features

- **Mandatory Official Requirements (from `data/raw/`):**
  - Clean raw `orders.csv` (duplicates, test orders, city spellings, UTC→IST, refunds linked by `order_id`, delivered only)
  - Apply official Night (`00:00–04:00 IST`), Since launch (`>= 2026-09-28 00:00 IST`), and `cost_sheet.json` formulas (incl. zero-order store-nights)
  - Answer Q1–Q12 with the query that produced each answer in an answer table
  - Use `experiment_assignment.csv` for Q12
- **Internally Proposed / Value-Add Platform Features (NOT claimed as official mandatory rules):**
  - Phase 6/6C Streamlit fallback + React/FastAPI institutional platform
  - Phase 7/7.1 CFO Strategic Decision Memorandum `v1.1` & 3-page vector PDF
  - Phase 8A Demand Forecasting (`gbr_pooled`)
  - Phase 8B Strategic Profitability Optimizer (SLSQP, Pareto, 10-shock stress, portfolio)
  - Phase 8C Evidence-Grounded AI Research Intelligence (29 approved tools, semantic claim binding)
  - Phase 8D Explainable Decision Intelligence (MCDA, exact Shapley accounting bridge, minimax regret, 90-day roadmap)

## 4. Unverified External Requirements

Because no official competition rubric PDF, deadline document, AI-disclosure template, or dataset-sharing license is stored in the repository, those items are explicitly marked **`UNVERIFIED`** in `reports/competition_requirements_matrix.csv` rather than invented. Confirm them directly on the official competition portal before final submission.

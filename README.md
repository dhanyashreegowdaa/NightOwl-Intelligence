# NightOwl Intelligence

**AccioJob India AI Open — Round 2**  
**Track:** Data Analyst (Gen AI) — Build  
**Business Problem:** *Zippto Night Owl — Are late-night orders making or losing money?*

---

## Project Status

- **Phase 1 (Complete):** Environment inspection, raw data profiling, forensic audit, data dictionary, and ambiguity log.
- **Phase 2 (Complete):** Reproducible cleaning pipeline, refund reconciliation, 10 Parquet tables, DuckDB warehouse (`data/processed/nightowl.duckdb`), validation (`19/19 PASS`), Pytest (`18/18 PASS`).
- **Phase 3 (Complete):** Unit economics & profitability SQL models (`sql/03–05`), refund sensitivity (Scenarios A/B/C), break-even & static what-if analysis, discrepancy resolution, validation (`15/15 PASS`), and full Pytest suite (`27/27 PASS`).
- **Phase 4+ (Not Started — Awaiting Review):** 12-question final answer table, formal A/B hypothesis testing, and Streamlit + Plotly dashboard.

> **Important:** Raw datasets in `data/raw/` and processed outputs in `data/processed/` are excluded from Git tracking via `.gitignore`. All 9 raw files remain unmodified.

---

## Repository Structure

```text
NightOwl-Intelligence/
├── data/
│   ├── raw/                             # Original 9 dataset files (git-ignored, read-only)
│   └── processed/                       # Parquet tables + nightowl.duckdb (git-ignored)
├── pages/                               # Reserved for Streamlit multipage dashboard
├── reports/
│   ├── ai_usage_log.md                  # Genuine AI assistance & verification log
│   ├── audit_discrepancy_resolution.md  # Phase 1 vs 2 survivor diff & zero-order proof
│   ├── break_even_analysis.csv          # Overall, city, and store break-even metrics
│   ├── city_profitability.csv           # Post-launch city day/night profitability
│   ├── cleaning_audit.csv               # Step-by-step raw-to-cleaned reconciliation
│   ├── cleaning_summary.json            # Machine-readable Phase 2 metrics
│   ├── data_cleaning_report.md          # Phase 2 cleaning decisions & rules
│   ├── data_dictionary.md               # Raw schema, keys, ER diagram & cost sheet
│   ├── data_quality_issues.csv          # Phase 1 DQ issue register
│   ├── hourly_profitability.csv         # Post-launch IST hour 0-23 profitability
│   ├── initial_data_audit.md            # Phase 1 profiling & forensic audit
│   ├── profile_summary.json             # Machine-readable Phase 1 profile output
│   ├── refund_reconciliation.md         # Refund ledger & monetary reconciliation
│   ├── refund_sensitivity_analysis.csv  # Scenarios A, B, and C across key segments
│   ├── store_night_profitability.csv    # All 896 post-launch store-nights
│   ├── unit_economics_report.md         # Phase 3 executive report & findings
│   ├── unit_economics_summary.json      # Machine-readable Phase 3 summary
│   ├── unit_economics_validation.md     # 15/15 Phase 3 validation results
│   ├── validation_results.md            # 19/19 Phase 2 validation results
│   └── weekly_profitability.csv         # Weeks 1-16 profitability by period/band
├── sql/
│   ├── 03_unit_economics.sql            # Order & store-night unit economics tables
│   ├── 04_profitability_breakdowns.sql  # City, hour, week, experiment & refund tables
│   └── 05_break_even_analysis.sql       # Weighted overall, city & store break-even
├── src/
│   ├── profile_data.py                  # Phase 1 raw data profiling script
│   ├── clean_data.py                    # Phase 2 cleaning & DuckDB warehouse script
│   ├── validate_data.py                 # Phase 2 standalone validation
│   ├── unit_economics.py                # Phase 3 unit economics & CSV/Parquet export
│   └── validate_unit_economics.py       # Phase 3 standalone validation
├── tests/
│   ├── test_data_cleaning.py            # Phase 2 synthetic boundary unit tests
│   ├── test_data_integrity.py           # Phase 2 live DuckDB/Parquet integration tests
│   └── test_unit_economics.py           # Phase 3 unit & live DuckDB financial tests
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Exact Execution Commands (Windows PowerShell)

Run from repository root (`c:\Users\LENOVO\OneDrive\Desktop\NightOwl-Intelligence`) using `.venv`:

```powershell
# Phase 1 — Raw data profiling (read-only)
.\.venv\Scripts\python.exe src\profile_data.py

# Phase 2 — Cleaning pipeline & validation
.\.venv\Scripts\python.exe src\clean_data.py
.\.venv\Scripts\python.exe src\validate_data.py

# Phase 3 — Unit economics pipeline & validation
.\.venv\Scripts\python.exe src\unit_economics.py
.\.venv\Scripts\python.exe src\validate_unit_economics.py

# Full automated test suite (Phases 2 + 3)
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Headline Phase 3 Findings (Post-Launch, `2026-09-28` to `2026-11-22` IST)

- **Day orders (`144,383`):** `+INR 97.17`/order (`+INR 14.03M` total, `99.90%` profitable).
- **Night orders (`29,343`, `896` store-nights):**
  - Before fixed store costs: **`+INR 48.71`/order** (`+INR 1.43M` total, `86.40%` profitable).
  - After fixed store costs (`INR 2.06M`): **`-INR 21.52`/order** (`-INR 631.5K` total) under Scenario A; `-INR 24.36` (B); `-INR 34.44` (C).
- **Overall break-even:** **`48` orders/store-night** (vs. `32.75` actual) or **`INR 572.90` avg basket GMV** (vs. `INR 475.08` actual).
- **Validation & Tests:** Phase 2 `19/19 PASS`, Phase 3 `15/15 PASS`, Pytest `27/27 PASS`.

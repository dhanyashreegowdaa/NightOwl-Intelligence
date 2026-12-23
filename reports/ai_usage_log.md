# AI Usage & Verification Log — NightOwl Intelligence

Genuine record of AI assistance, automated tool runs, errors encountered, corrections made, and independent verification checkpoints across **Phases 1–3**.

---

## Phase 1 Summary (2026-12-23)

- Environment inspection, baseline SHA-256 checksums for all 9 files in `data/raw/`, `src/profile_data.py` (fixed `KeyError: 'exact_dup_extra_is_test'`), forensic duplicate/spillover checks, `reports/initial_data_audit.md`, `reports/data_dictionary.md`, `reports/data_quality_issues.csv`, `requirements.txt`, `.gitignore`.

## Phase 2 Summary (2026-12-23)

- Re-verified Phase 1 hashes and counts; built `src/clean_data.py` and `src/validate_data.py`; created 10 Parquet tables + `data/processed/nightowl.duckdb`; fixed Pandas 3.1.2 `dayofweek` and nullable-bool `~` warnings; verified **19/19** validation checks and **18/18** Pytest tests passed with 0 warnings.

---

## Phase 3 Summary (2026-12-23)

| Step | AI Assistance Used | Artifact / Output | Verification Method & Outcome |
| --- | --- | --- | --- |
| Schema & discrepancy audit | Diagnostic Python check comparing Phase 1 `keep='first'` vs Phase 2 `app`-preferred dedup & zero-order user counts | Scratch script + embedded in `src/unit_economics.py`, documented in `reports/audit_discrepancy_resolution.md` | Initial inline `-c` command failed on PowerShell quote escaping; moved to scratch script and verified exact diffs: UTC **`+717`** (`717` switched, `0` reverse) and city **`+451`** (`590 - 139`). |
| Reusable DuckDB SQL models | Authored `sql/03_unit_economics.sql`, `sql/04_profitability_breakdowns.sql`, `sql/05_break_even_analysis.sql` | 8 analytical DuckDB tables + exported Parquet files | Loaded `cost_sheet_params` dynamically from `data/raw/cost_sheet.json` (zero hardcoded cost constants). |
| Unit economics pipeline | Authored `src/unit_economics.py` | CSV exports, `unit_economics_summary.json`, static scenarios | Executed cleanly via `.venv`, exit code `0`, 9/9 raw SHA-256 unchanged. |
| Independent validation | Authored `src/validate_unit_economics.py` | `reports/unit_economics_validation.md` | First run caught binder error (`total_fixed_store_cost` vs `fixed_cost_per_store_night` in `break_even_analysis`). Fixed column reference and re-ran: **15/15 PASSED, 0 FAILED**. |
| Automated unit & integration tests | Authored `tests/test_unit_economics.py` | 9 new Phase 3 tests (synthetic + DuckDB) | Ran full `pytest -v` across Phases 2 & 3: **27/27 PASSED** in `1.65s`, 0 warnings. |
| Reports & README | Authored `unit_economics_report.md`, `audit_discrepancy_resolution.md`, updated `README.md` & `ai_usage_log.md` | Phase 3 Markdown deliverables | All numbers copied verbatim from verified CSVs and `unit_economics_summary.json`. |

---

## Deferred to Phase 4 (Not Performed in Phase 3)

- Completing the 12-question answer table (`Q1–Q12`).
- Causal A/B hypothesis testing, confidence intervals, and SRM test on the night free-delivery experiment.
- Building the Streamlit + Plotly dashboard, forecasting, or AI chat.

# NightOwl Intelligence

Executive financial, operational, experimentation, forecasting, optimization, and explainable decision-intelligence platform evaluating **Zippto Night Owl** late-night delivery (`00:00–04:00 IST`) for **AccioJob India AI Open — Round 2**.

## Executive Verdict

**Demand established. Financial viability remains unproven.** Across 56 post-launch operating nights (`28 Sep – 22 Nov 2026 IST`, 16 night-enabled stores, 896 store-nights), night orders contribute **`+₹48.71`/order** before fixed costs (`86.40%` positive), yet generate **`−₹6,31,513.43`** (**`−₹21.52`/order**) after `₹20,60,800` fixed dark-store costs. Recommended action: **Selective Continue & Restructure — Discontinue Unconditional Free Delivery** pending controlled pricing/MOV piloting and fixed-cost avoidability audits (human management approval required).

## Verified Headline Metrics (Scenario A Official Basis)

| Metric | Verified Value |
| --- | --- |
| Raw order rows → Cleaned delivered (16 weeks) | `340,249` → **`316,981`** (`3,702` exact+semantic duplicates, `900` test, `8,661` cancelled, `10,005` refunds reconciled) |
| Post-launch orders (`28 Sep – 22 Nov 2026 IST`) | `173,726` (**`29,343` night** `16.89%` / `144,383` day) |
| Night vs. Day AOV (gross GMV) | `₹475.08` vs. `₹575.30` |
| Night Contribution (Scen A / B / C) | **`−₹6,31,513.43`** / `−₹7,14,893.05` / `−₹10,10,511.71` *(not net profit)* |
| Break-even density | **`47.22`** cont. (`+44.2%`) / **`48`** target vs. `32.75` actual |
| Regional extremes | Gurugram: worst total (`−₹2,65,379.95`) · Hyderabad: worst per-order (`−₹52.14`/order) · Bengaluru: closest (`−₹1.77`/order) |
| Free-delivery ITT experiment (`n = 42,000`) | Orders **`+14.85%`** (`p=1.66e-10`) · Conv `+0.35 pp` (Holm `p=0.5503`, NS) · Var CM **`−₹12.48`/user** · Fee foregone **`₹168.29`/incremental order** |

## System Architecture

```mermaid
flowchart LR
    Raw["data/raw/ (9 immutable files, SHA-256 verified)"] --> ETL["src/clean_data.py & unit_economics.py & experiment_analysis.py"]
    ETL --> DB["DuckDB nightowl.duckdb (29 tables) + 27 Parquet"]
    DB --> Eng["Shared Python Engines (simulator, forecasting, optimization, research, decision_intelligence)"]
    Eng --> API["FastAPI (api/main.py, 49 OpenAPI routes, read-only DuckDB)"]
    API --> UI["React 18 + TS + ECharts SPA (15 routes)"]
    DB --> ST["Streamlit Fallback (app.py + pages/1-7)"]
```

## Capabilities

- **Command Centre:** Executive Overview, Strategic Priorities, Guided Presentation Mode
- **Business Intelligence:** Expandable Financial Viability Statement, Regional Viability Matrix (`Hyderabad`/`Gurugram` separated), Consumer & Operations (repeat vs retention, SLA vs speed)
- **Decision Lab:** 42k ITT Experiment Lab, Scenario Studio, Predictive Demand Intelligence (`gbr_pooled`, 7d holdout WAPE `14.53%`), Constrained Profitability Optimizer (SLSQP, Pareto `54/327`, 10-shock stress), Explainable Decision Intelligence (exact 64-coalition Shapley accounting bridge, MCDA, minimax regret, 90-day roadmap)
- **Research & Governance:** 29-tool Evidence-Grounded Research Terminal (`Local Analytical Mode` offline default; zero arbitrary NL2SQL; live external LLM **`NOT TESTED`**), CFO Memo `v1.1` 3-page A4 PDF, Official Q1–Q12 SQL Dossier, Data Integrity & Lineage

## Technology Stack

Python `3.14.0`, DuckDB `2.0.1`, Pandas, NumPy, SciPy, Scikit-learn, Statsmodels, FastAPI, Uvicorn, Pydantic, httpx, Streamlit, Plotly, React `18`, TypeScript, Vite `6`, Tailwind CSS, ECharts `5`, Vitest, Pytest.

## Quick Start (Windows PowerShell)

```powershell
# 1. Setup virtual env, Python dependencies (requirements.txt), npm ci, and .env
.\scripts\setup.ps1

# 2. Restore data/raw/ (9 files) & data/processed/nightowl.duckdb per PORTABLE_SETUP.md

# 3. Start FastAPI (http://127.0.0.1:8000) + React UI (http://localhost:5173)
.\scripts\start.ps1

# 4. Run full validation suite (Pytest, TypeScript, Vitest, Vite build)
.\scripts\validate.ps1

# 5. Stop NightOwl servers safely
.\scripts\stop.ps1
```

Streamlit fallback: `.\.venv\Scripts\python.exe -m streamlit run app.py`.

## Verification Status

- **Backend Pytest:** `149 passed, 0 failed, 0 skipped`
- **Frontend Vitest / TS / Build:** `14 passed, 0 failed` / `0` TS errors / `vite build` PASS
- **Research Intelligence:** `82/82` deterministic · `39/42` frozen Holdout v2 (preserved) · `3/3` V2 regression · `18/18` Phase 9.3 live suite · `7/10` fresh un-tuned V3 · Live external LLM **`NOT TESTED`**
- **Decision Intelligence:** `32/32` (`10/10` adversarial)
- **Release Status:** **`CONDITIONALLY READY`** (`0` P0, `1` P1 external competition portal gate — rubric/deadline/license absent from repo).

## Security, Privacy & Known Limitations

- `data/raw/` and `data/processed/` are excluded from Git (redistribution rights unverified).
- No real credentials committed; `.env` strictly ignored; raw `customer_id` excluded from research outputs and exports.
- Contribution margin excludes corporate overhead, marketing, technology, and taxes (**not** net profit).
- Local SLSQP optima (`FEASIBLE_LOCAL`) ≠ global optima; deterministic stress counts (`2/10`) ≠ probabilities; static dataset snapshot ends `2026-11-22 IST`.
- See [PORTABLE_SETUP.md](PORTABLE_SETUP.md), [DEVELOPMENT_HANDOVER.md](DEVELOPMENT_HANDOVER.md), [DEPLOYMENT.md](DEPLOYMENT.md), [reports/phase_9_master_final_report.md](reports/phase_9_master_final_report.md), and `submission/`.

# NightOwl Intelligence

**Executive Decision Intelligence Platform** — *Clarity in complexity. Precision in decisions.*  
**Competition:** AccioJob India AI Open — Round 2 (`Data Analyst (Gen AI) — Build`)  
**Business Problem:** *Zippto Night Owl — Are late-night orders making or losing money?*

---

## Project Status

- **Phases 1–5 (Complete):** Raw data audit, reproducible cleaning + DuckDB warehouse (`19/19 PASS`), unit economics (`15/15 PASS`), 42k ITT A/B experiment (`14/14 PASS`), and all 12 official competition business questions (`14/14 PASS`).
- **Phase 6 (Complete — Preserved Fallback):** Midnight-themed **Streamlit + Plotly + DuckDB** dashboard (`app.py` + `pages/`).
- **Phase 6B (Complete):** React + TypeScript + FastAPI architecture (`feat/phase-6b-react-frontend`).
- **Phase 6C (Complete — Current Branch `feat/phase-6c-institutional-ux`):** **Institutional-Grade Product Experience Transformation** — horizontal Midnight Navy & Ivory navigation, Executive Command Centre masthead, live Strategic Decision Queue, expandable financial statement, Regional Financial Viability Matrix, Experiment Research Dossier, click-to-load 2D sensitivity surface, interactive Data Lineage, Metric Evidence Catalog, and live **Executive Presentation Mode**.
- **Phase 7.1 (Complete):** **CFO Strategic Decision Memorandum `v1.1`** — reproducible generator (`src/cfo_memo.py`), executive 3-page A4 vector PDF (`reports/cfo_memo.pdf`), Markdown memo (`reports/cfo_memo.md`), technical appendix (`reports/cfo_memo_appendix.md`), correction audit (`reports/cfo_correction_report.md`), verified unadjusted & Bonferroni 3-arm sample-size tables, portable repository-relative links, 5 CSV registers, validation (`reports/cfo_memo_validation.md`), and compact `/cfo-memo` workspace integration.
- **Phase 8A (Complete):** **Predictive Demand Intelligence** — leakage-free store-night panel (`896` rows = `16 × 56`, `29,343` orders), 7 models compared via strict chronological validation/holdout backtesting (`src/forecasting/`), empirical residual prediction intervals, direct reuse of `src.dashboard.simulator.compute_scenario` for Scenarios A/B/C, DuckDB + Parquet forecast tables, 7 FastAPI `/api/v1/forecast/*` endpoints, CSV exports, and `/forecasting` institutional React workspace.
- **Phase 8B (Complete):** **Strategic Profitability Optimizer** — constrained multi-start nonlinear solver (`SLSQP`) with discrete integer store-night handling (`src/optimization/`), 6 strategy archetypes, genuine 3-objective Pareto frontier (`54/327` non-dominated), 10-shock stress testing, conditional store-portfolio evaluator, Phase 4 experiment & Phase 8A forecast integration, 6 FastAPI `/api/v1/optimizer/*` endpoints, CSV/JSON exports, and `/strategy` **Strategy & Capital Allocation** workspace.
- **Phase 8C (Quality Gate Complete; Live LLM `NOT TESTED`):** **Evidence-Grounded AI Financial Research Intelligence** — typed 21-tool registry (`src/research/`), LLM `ResearchPlan` validator, **pre- & post-synthesis semantic claim-binding verification**, prompt-injection & read-only SQL guards (arbitrary NL2SQL disabled), type-aware CSV formula neutralization, resolvable `EV-*` evidence provenance, validated ECharts specs, configurable external LLM provider (live call **`NOT TESTED`**, no API key configured) + deterministic **Local analytical mode** fallback, **82/82 deterministic eval**, **frozen 42-case Holdout v2 (`39/42 = 92.86%`; business `27/30 = 90.0%`)**, **22/22 original holdout regression**, MD/CSV/JSON exports + browser Print-to-PDF, and `/research` terminal. **`138/138` Pytest PASS**, **`13/13` Vitest PASS**, **`tsc --noEmit` 0 errors**.
- **Next (Not Started — Awaiting Review):** Phase 8D, deployment, final submission packaging, or GitHub push.

> Raw datasets (`data/raw/`) and processed outputs (`data/processed/`) are excluded from Git tracking via `.gitignore`. All 9 raw files remain unmodified.

---

## Launch Commands (Windows PowerShell)

### One-command launcher
```powershell
.\start_app.ps1
```

### Manual two-terminal launch
Terminal 1 — FastAPI read-only backend (`http://127.0.0.1:8000`):
```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```
Terminal 2 — React + Vite frontend (`http://localhost:5173`):
```powershell
Set-Location frontend
npm install   # first time only
npm run dev
```

- **Platform UI:** `http://localhost:5173`
- **FastAPI OpenAPI Docs:** `http://127.0.0.1:8000/docs`
- **Streamlit Fallback:** `.\.venv\Scripts\streamlit.exe run app.py` (`http://localhost:8501`)

---

## Navigation Architecture

- **Command Centre:** Executive Overview (`/`) · Strategic Priorities (`/priorities`)
- **Business Intelligence:** Financial Viability Analysis (`/financials`) · Regional Performance Intelligence (`/markets`) · Consumer & Operational Analytics (`/operations`)
- **Decision Lab:** Experimental Evidence & Policy Evaluation (`/experiment`) · Strategic Scenario Modelling (`/simulator`) · Predictive Demand Intelligence (`/forecasting`) · Strategy & Capital Allocation (`/strategy`)
- **Research:** Research Intelligence (`/research`) · CFO Memorandum (`/cfo-memo`) · Analytical Research Dossier (`/business-answers`) · Official Business Questions (`/business-answers?view=ledger`) · Metric Evidence (`/research/metrics`)
- **Governance:** Data Integrity, Interactive Data Lineage, Methodology, Validation & Limitations (`/data-methodology?tab=...`)
- **Cross-App Controls:** `Present` (6-slide live **Executive Presentation Mode**), **`Ctrl+K` / `⌘K`** Command Palette, and contextual **Evidence Traceability** drawers.

---

## Verification Commands (Windows PowerShell)

```powershell
# Run Phase 8A predictive demand pipeline (DuckDB + Parquet + reports)
.\.venv\Scripts\python.exe -m src.forecasting.pipeline

# Run Phase 8B strategic profitability optimizer pipeline
.\.venv\Scripts\python.exe -m src.optimization.pipeline

# Run Phase 8C 82-case research evaluation suite
.\.venv\Scripts\python.exe -m src.research.evaluation

# Full backend + API + forecasting + optimizer + research + Streamlit fallback tests (110/110 PASS)
.\.venv\Scripts\python.exe -m pytest -v

# Frontend strict typecheck, Vitest (7/7 PASS), and production build
Set-Location frontend
npm run typecheck
npm test
npm run build
```

## Phase 8D — Explainable Decision Intelligence

Run the reproducible Phase 8D pipeline generating all 15 `reports/decision_*` artifacts:

```powershell
.\.venv\Scripts\python.exe -m src.decision_intelligence.pipeline
```

Access the interactive 6-tab workspace at `/decision-intelligence` (under **Decision Lab**), backed by `/api/v1/decisions/*` and integrated into `/research` (29 approved analytical tools). All recommendations require human management approval; live external LLM verification remains `NOT TESTED` without `RESEARCH_API_KEY`.

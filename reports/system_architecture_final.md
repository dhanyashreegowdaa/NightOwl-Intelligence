# NightOwl Intelligence — Final System Architecture

- **Data Layer:** Immutable `data/raw/` (9 files, SHA-256 verified) → reproducible cleaning/ETL (`src/clean_data.py`, `src/unit_economics.py`, `src/experiment_analysis.py`, `src/business_questions.py`) → **DuckDB** (`data/processed/nightowl.duckdb`, 29 tables) + **27 Parquet files**.
- **Analytical Engines:**
  - `src/dashboard/simulator.py` — deterministic unit economics & break-even engine (single source of truth)
  - `src/cfo_memo.py` — CFO Strategic Decision Memorandum `v1.1` & vector A4 PDF
  - `src/forecasting/` — leakage-free chronological backtesting & `gbr_pooled` demand forecasts (Phase 8A)
  - `src/optimization/` — multi-start SLSQP, 3-obj Pareto frontier, 10-shock stress suite, store portfolio evaluator (Phase 8B)
  - `src/research/` — 29-tool evidence-grounded AI research orchestrator, prompt-injection guards, semantic claim binding, optional OpenAI-compatible provider w/ safe local fallback (Phase 8C)
  - `src/decision_intelligence/` — 11 objectives, 4 profiles, exact 64-coalition Shapley bridge, `gbr_pooled` holdout permutation importance, MCDA w/ hard-constraint exclusion, minimax regret, 90-day roadmap (Phase 8D)
- **Serving Layer:** `api/main.py` (FastAPI, narrow local CORS `5173`/`4173`, `GET`/`POST` only, read-only DuckDB access).
- **Presentation Layer:** Institutional React 18 + TypeScript + Vite + Tailwind + ECharts SPA (15 routes, horizontal top nav, `Ctrl+K` Command Palette, Evidence Drawer, Presentation Mode) + preserved Streamlit fallback (`app.py`, `pages/1–7_*.py`).

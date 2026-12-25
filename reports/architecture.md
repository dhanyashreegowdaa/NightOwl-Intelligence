# NightOwl Intelligence — Architecture Overview

See also `README.md` Mermaid diagram and `reports/system_architecture_final.md`.
- **Data Layer:** Immutable `data/raw/` (9 files) → reproducible ETL → DuckDB (`nightowl.duckdb`, 29 tables, read-only serving) + 27 Parquet exports.
- **Core Engine:** `src/dashboard/simulator.py` (`compute_scenario`, single source of truth shared by Simulator, Optimizer, Research, and Decision Intelligence).
- **Analytics Packages:** `src/forecasting/` (`gbr_pooled`), `src/optimization/` (multi-start SLSQP, Pareto, stress, portfolio), `src/research/` (29 approved tools, semantic claim binding, offline `local` mode), `src/decision_intelligence/` (exact 64-coalition Shapley bridge, MCDA, minimax regret, 90-day roadmap).
- **Serving & UI:** FastAPI (`api/main.py`, 49 OpenAPI routes, narrow CORS `5173`/`4173`) → React 18 / TS / Vite / ECharts (15 routes) + preserved Streamlit fallback (`app.py`, `pages/1–7_*.py`).

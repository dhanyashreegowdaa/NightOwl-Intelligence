# Phase 9E — Performance Engineering Report

**Environment:** Windows 11, Python `3.14.0`, DuckDB `2.0.1`, FastAPI `TestClient` (in-process, cold + 4 warm requests per endpoint = `75` total calls, **`0` errors**).

- **Fastest cached/static endpoints:** `/api/v1/health` (`9.9 ms`), `/api/v1/decisions/capabilities` (`9.8 ms`), `/api/v1/optimizer/baseline` (`9.9 ms`), `/api/v1/cfo-memo` (`10.0 ms`), `/api/v1/experiment` (`13.2 ms`).
- **Core DuckDB analytical endpoints:** `/api/v1/markets` (`113.3 ms`), `/api/v1/operations` (`132.2 ms`), `/api/v1/financials` (`133.7 ms`), `/api/v1/overview` (`193.1 ms`).
- **Compute-heavy intelligence endpoints:** `/api/v1/optimizer/solve` (`222.5 ms`), `/api/v1/research/query` (`362.9 ms`), `/api/v1/decisions/analyze` (`530.6 ms` — executes Shapley 64 coalitions, 6 optimizer archetypes, 10-shock stress/regret, 30 OAT weight perturbations, and 4-city/16-store + portfolio sweeps).
- **Frontend production bundle:** `vite build` completed in `14.71s` (`index` `344 kB` / `78 kB` gzip; `echarts` vendor chunk `1,036 kB` / `343 kB` gzip).
- **Scope caveat:** Measurements reflect single-user local execution — no multi-user load-test capacity claims are made.

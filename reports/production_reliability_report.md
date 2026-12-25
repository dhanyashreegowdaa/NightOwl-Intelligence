# Production Reliability Report — Phase 10.5

- **Read-Only Warehouse:** DuckDB opened strictly read-only by FastAPI (`duckdb_read_only: true`).
- **Error Rate (Benchmarked Endpoints):** `0 / 75` HTTP requests failed (`15` endpoints × `5` runs, all HTTP `200`).
- **Browser Runtime Reliability:** `0` console errors, `0` failed network requests across live `vite preview` + FastAPI.
- **Offline Resilience:** Core app and Research Intelligence work completely offline without external LLM API keys via `Local Analytical Mode`.
- **Fallback Interface:** Legacy Streamlit application remains preserved.
- **Known Advisories:** ECharts vendor chunk `641.31 kB` (>500 kB Vite warning, reduced `−38.1%` from `1,036.34 kB`); benign `StarletteDeprecationWarning` & React Router v6 future-flag notices (`BLK-07`).

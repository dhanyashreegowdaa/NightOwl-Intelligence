# Performance Validation Report (Phase 9.4)

Single-user local Windows measurements (`75` in-process `TestClient` calls, **`0` errors**, `reports/performance_benchmark.csv`):
- Fast endpoints: `/health` (`9.9 ms`), `/decisions/capabilities` (`9.8 ms`), `/optimizer/baseline` (`9.9 ms`), `/cfo-memo` (`10.0 ms`), `/experiment` (`13.2 ms`).
- Core DuckDB endpoints: `/markets` (`113.3 ms`), `/operations` (`132.2 ms`), `/financials` (`133.7 ms`), `/overview` (`193.1 ms`).
- Compute-heavy endpoints: `/optimizer/solve` (`222.5 ms`), `/research/query` (`362.9 ms`), `/decisions/analyze` (`530.6 ms`).
- Frontend bundle: `index` `344 kB` (`78 kB` gzip), `echarts` vendor `1,036 kB` (`343 kB` gzip). No multi-user load-test capacity claimed.

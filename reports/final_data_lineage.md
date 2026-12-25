# Phase 9B — Final Data Lineage

```
data/raw/ (9 immutable files, SHA-256 verified unchanged)
  orders.csv (340,249 rows) + customers.csv + stores.csv + riders.csv
  + experiment_assignment.csv (42,000) + cost_sheet.json + cost_rider_by_hour.csv
        │
        ▼  src/clean_data.py  (IST conversion, city mapping, exact+semantic dedup, refund link)
  data/processed/orders_delivered_clean.parquet   (316,981 rows)
  data/processed/orders_reconciled.parquet        (316,981 rows, 1 row/delivered order)
  data/processed/refund_transactions.parquet      (10,005 rows, dup refunds removed)
  data/processed/orders_excluded_audit.parquet    (13,263 rows w/ reasons)
  data/processed/night_store_calendar.parquet     (896 store-nights: 16 × 56)
        │
        ▼  src/unit_economics.py & src/experiment_analysis.py & src/business_questions.py
  data/processed/nightowl.duckdb                  (29 materialized analytical tables)
    • order_unit_economics, store_night_profitability, city_profitability,
      hourly_profitability, weekly_profitability, refund_sensitivity_analysis, break_even_analysis
    • experiment_user_metrics (42,000), experiment_itt_summary, experiment_city_summary
    • business_questions_answers (Q1–Q12 + inline SQL)
        │
        ├──► src/cfo_memo.py ──────────────────► reports/cfo_memo.{md,pdf,html,json}
        ├──► src/forecasting/pipeline.py ──────► forecast_* DuckDB tables + reports/forecast*
        ├──► src/optimization/pipeline.py ─────► reports/optimization_*
        ├──► src/decision_intelligence/pipeline.py ► reports/decision_*
        │
        ▼  Read-Only Analytical Serving Layer
  api/main.py (FastAPI) ──► React/TypeScript Frontend (Vite, ECharts)
  src/research/ (29 approved tools) ──► /research (local deterministic mode; live LLM NOT TESTED)
  app.py + pages/1–7_*.py ──► Streamlit Fallback Dashboard
```

- Zero duplicated financial formulas across Phase 6–8D: `src.dashboard.simulator.compute_scenario` is reused by Simulator, Optimizer, Research, and Decision Intelligence.
- All analytical queries run against read-only DuckDB connections.

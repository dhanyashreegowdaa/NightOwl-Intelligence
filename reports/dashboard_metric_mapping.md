# Dashboard Metric-to-Source Mapping — NightOwl Intelligence (Phase 6)

Every metric rendered in the Streamlit dashboard traces directly to validated DuckDB tables or JSON/CSV pipeline outputs (zero hardcoded KPIs).

| Dashboard Metric | DuckDB Table / Report Source | Formula / Filter Logic |
| --- | --- | --- |
| Cleaned Delivered Orders (16 wks) | `order_unit_economics` | `COUNT(*)` filtered by selected cities (pre + post launch) |
| Selected-Window Orders / Night Orders | `order_unit_economics` | `COUNT(*)` filtered by `(start_date, end_date, cities, stores, band)` |
| Gross GMV / Discounts / Delivery Fees / Refunds | `order_unit_economics` | `SUM(gross_gmv)`, `SUM(discount)`, `SUM(delivery_fee)`, `SUM(refund_amount)` |
| Net GMV | `order_unit_economics` | `SUM(gross_gmv) - SUM(refund_amount)` |
| Net Revenue (Scenario A / B / C) | `order_unit_economics` | `SUM(net_revenue_scenario_a) - factor * SUM(refund_amount)` where `factor ∈ {0, 0.22, 1.0}` |
| Variable Costs (Rider + Packaging) | `order_unit_economics` | `SUM(rider_cost) + SUM(packaging_cost)` |
| Fixed Night Store Costs | `night_store_calendar` | `SUM(fixed_store_night_cost_inr)` filtered by `(date, city, store)` when band ≠ `'day'` (preserves zero-order nights!) |
| CM Before / After Fixed Costs | Computed in `summarize_slice()` | `net_revenue - variable_costs`, minus `fixed_store_costs` |
| Order-Weighted AOV | `order_unit_economics` | `SUM(gross_gmv) / COUNT(*)` (`NULL` if 0 orders) |
| Night Repeat Rate | `order_unit_economics` | Customers with `≥2` night delivered orders ÷ customers with `≥1` night delivered order (8-wk caveat shown) |
| On-Time % & Avg Delivery Minutes | `order_unit_economics` | Valid `(delivered_minutes, promised_minutes)` pairs; `15m` night vs `10m` day SLA caveat shown |
| Refund GMV % vs. Order Incidence % | `order_unit_economics` | `SUM(refund_amount)/SUM(gross_gmv)` vs. `SUM(has_refund)/COUNT(*)` |
| Store-Night Heatmap & Table | `store_night_profitability` | Precomputed `896` rows filtered by `(date, city, store)` |
| Break-Even Orders (Cont. & Rounded) | `break_even_analysis.csv` / `simulator.py` | `fixed / cm_before_per_order` and `CEIL(...)` (`NULL` / Unattainable if `<= 0`) |
| Experiment ITT Metrics, CIs, Holm p-vals | `experiment_summary.json`, `experiment_hypothesis_tests.csv`, `experiment_city_analysis.csv`, `experiment_integrity_checks.csv`, `experiment_incremental_economics.csv` | Fixed `42,000` assigned users (zero-order customers never excluded) |
| Official 12 Business Answers (Q1–Q12) | DuckDB `business_questions_answers` | Loaded verbatim (fixed to official competition scope) |
| Raw-to-Clean Lineage & SHA-256 Status | `cleaning_summary.json`, `data_quality_issues.csv`, `*_validation.md` | No customer-level PII exposed |

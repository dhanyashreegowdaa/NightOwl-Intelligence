# Validation Results — NightOwl Intelligence (Phase 2)

**Overall Status:** ALL PASSED (19/19 checks passed, 0 failed)  
**Executed Script:** [`src/validate_data.py`](../src/validate_data.py)  
**Database:** `data/processed/nightowl.duckdb`

| Check ID | Status | Validation Check | Actual | Expected |
| --- | --- | --- | --- | --- |
| VAL-01 | **PASS** | All 9 original files in data/raw/ remain unchanged (SHA-256) | `9/9 matched` | `9/9 matched` |
| VAL-02 | **PASS** | All 10 expected tables exist in DuckDB | `missing=[]` | `missing=[]` |
| VAL-03 | **PASS** | Parquet row counts match DuckDB table row counts (all 10 tables) | `mismatches=[]` | `mismatches=[]` |
| VAL-04 | **PASS** | orders_delivered_clean has unique order_ids and matches orders_reconciled 1:1 | `deliv=316981/316981, rec=316981/316981` | `all four counts equal` |
| VAL-05 | **PASS** | Exact raw-to-cleaned row reconciliation (delivered + refunds + excluded == raw) | `316981 + 10005 + 13263 = 340249` | `340249` |
| VAL-06 | **PASS** | No test orders (C_TEST_QA), non-DELIVERED rows, or non-positive GMV in delivered table | `0` | `0` |
| VAL-07 | **PASS** | All cleaned tables contain strictly canonical city names | `0` | `0` |
| VAL-08 | **PASS** | IST timestamp, order_date, order_hour, is_night, and is_post_launch agree in DuckDB | `0` | `0` |
| VAL-09 | **PASS** | All delivered orders fall within 16-week window [2026-08-03, 2026-11-23) IST | `0` | `0` |
| VAL-10 | **PASS** | Zero orphan foreign keys across customers, stores, riders, experiment, and hourly costs | `0` | `0` |
| VAL-11 | **PASS** | Delivered order city matches both store city and rider city | `0` | `0` |
| VAL-12 | **PASS** | Zero orphan, negative-amount, or parent-exceeding refunds in refund_transactions | `0` | `0` |
| VAL-13 | **PASS** | Monetary reconciliation: SUM(refund_transactions) == SUM(orders_reconciled.refund_amount) & gross - refund == net | `tx=3374553.45 (10005), rec_ref=3374553.45 (10005), gross-net=3374553.45` | `exact match within rounding tolerance (<0.05 INR)` |
| VAL-14 | **PASS** | Official net revenue formula 0.22*(GMV - discount) + delivery_fee verified row-by-row | `0` | `0` |
| VAL-15 | **PASS** | Experiment assignments 1:1 with all customers, preserving zero-order assigned users | `exp=42000/42000, cust=42000, zero_order_users=1666` | `exp==cust==42000, zero_order_users>0` |
| VAL-16 | **PASS** | Store-night calendar complete (896 store-nights, INR 2,060,800 fixed cost, exact order total match) | `rows=896, uniq=896, cost=2060800.0, cal_orders=29343, actual=29343` | `rows=896, uniq=896, cost=2060800.0, orders match` |
| VAL-17 | **PASS** | Hourly rider cost lookup covers every hour 0-23 with no duplicates | `cnt=24, uniq=24, min=0, max=23` | `cnt=24, uniq=24, min=0, max=23` |
| VAL-18 | **PASS** | Zero missing or non-positive delivered_minutes / promised_minutes on delivered orders | `0` | `0` |
| VAL-19 | **PASS** | Full analytical join produces zero row multiplication (exact cardinality match) | `316981` | `316981` |

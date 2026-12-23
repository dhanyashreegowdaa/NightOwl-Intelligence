# Experiment Validation Results — NightOwl Intelligence (Phase 4)

**Overall Status:** ALL PASSED (14/14 checks passed, 0 failed)  
**Executed Script:** [`src/validate_experiment.py`](../src/validate_experiment.py)  
**Database:** `data/processed/nightowl.duckdb`

| Check ID | Status | Validation Check | Actual | Expected |
| --- | --- | --- | --- | --- |
| EXP-01 | **PASS** | All 9 raw files in data/raw/ remain unchanged (SHA-256) | `changed=[]` | `changed=[]` |
| EXP-02 | **PASS** | experiment_user_metrics has exactly 1 row per assigned customer | `42000/42000 vs assigned=42000` | `42000/42000` |
| EXP-03 | **PASS** | experiment_user_metrics Parquet row count matches DuckDB | `42000` | `42000` |
| EXP-04 | **PASS** | Exact group denominators and zero-order user counts verified | `[('control', 20902, 16476, 876), ('free_delivery', 21098, 16556, 790)]` | `ctrl=(20902,16476,876), free=(21098,16556,790)` |
| EXP-05 | **PASS** | Valid treatment labels only and zero NULLs in additive ITT fields | `bad_lbl=0, null_add=0` | `0, 0` |
| EXP-06 | **PASS** | Conditional metrics (AOV, duration, SLA) remain NULL for zero-order night users | `0` | `0` |
| EXP-07 | **PASS** | 100% night delivery-fee compliance and zero multi-fee contamination | `0` | `0` |
| EXP-08 | **PASS** | Customer-level ITT sums reconcile identically with Phase 3 order_unit_economics | `n=29343/29343, cm_pre=1429286.57/1429286.57, cm_post=-631513.43/-631513.43` | `exact match` |
| EXP-09 | **PASS** | Pre-launch + post-day + post-night orders sum equals total delivered orders | `316981` | `316981` |
| EXP-10 | **PASS** | experiment_city_summary sums match total assigned users and night orders | `users=42000, orders=29343` | `users=42000, orders=29343` |
| EXP-11 | **PASS** | Customer-level 10,000-iteration bootstrap CI is bit-for-bit reproducible | `(0.067008, 0.126874)` | `(0.067008, 0.126874)` |
| EXP-12 | **PASS** | Holm-Bonferroni adjusted p-values satisfy raw_p <= adj_p <= 1.0 | `checked=16 secondary tests` | `all valid` |
| EXP-13 | **PASS** | No misleading relative % lift reported on zero or negative baselines | `bad=[]` | `bad=[]` |
| EXP-14 | **PASS** | All required Phase 4 report CSVs exist | `missing=[]` | `missing=[]` |

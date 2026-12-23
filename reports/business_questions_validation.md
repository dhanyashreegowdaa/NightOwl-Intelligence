# Business Questions Validation Results — NightOwl Intelligence (Phase 5)

**Overall Status:** ALL PASSED (14/14 checks passed, 0 failed)  
**Executed Script:** [`src/validate_business_questions.py`](../src/validate_business_questions.py)  
**Cross-Validation Method:** Independent Pandas / raw CSV recomputation + Phase 1–4 reconciliation

| Check ID | Status | Validation Check | Actual | Expected |
| --- | --- | --- | --- | --- |
| BQ-00 | **PASS** | All 9 raw files in data/raw/ remain unchanged (SHA-256) | `changed=[]` | `changed=[]` |
| BQ-01 | **PASS** | Q1 total delivered orders matches Parquet & Phase 2 summary | `316981` | `316981` |
| BQ-02 | **PASS** | Q2 city net GMV and descending rank match independent Pandas calculation | `top=Bengaluru:32123771.74, sum=95121024.41` | `sum=95121024.41` |
| BQ-03 | **PASS** | Q3 night share % and day+night partition completeness verified | `16.890391%` | `16.890391%` |
| BQ-04 | **PASS** | Q4 order-weighted AOV matches independent SUM/COUNT calculation | `N=475.0760, D=575.3008` | `N=475.0760, D=575.3008` |
| BQ-05 | **PASS** | Q5 on-time % matches independent delivered_minutes <= promised_minutes | `N=80.3122%, D=66.5840%` | `N=80.3122%, D=66.5840%` |
| BQ-06 | **PASS** | Q6 CM/order (Scenario A) and fixed store costs reconcile with Phase 3 & calendar | `N=-21.5218, D=97.1743, fixed=2060800.00` | `N=-21.5218, D=97.1743, fixed=2060800.00` |
| BQ-07 | **PASS** | Q7 worst city matches Phase 3 city_night_ranked | `Hyderabad (-52.1431)` | `Hyderabad (-52.1431)` |
| BQ-08 | **PASS** | Q8 night repeat rate matches independent customer count calculation | `7687/8968=85.7159%` | `85.7159%` |
| BQ-09 | **PASS** | Q9 refund rate (refunded GMV / gross GMV) matches independent Pandas calc | `N=2.7188%, D=1.8104%` | `N=2.7188%, D=1.8104%` |
| BQ-10 | **PASS** | Q10 duplicate counts match orders_excluded_audit and Phase 2 cleaning_summary | `exact=1133.0, sem=2569.0, tot=3702.0` | `exact=1133, sem=2569, tot=3702` |
| BQ-11 | **PASS** | Q11 raw UTC timestamp row count matches direct raw CSV count & Phase 1 | `102224` | `102224` |
| BQ-12 | **PASS** | Q12 experiment ITT rates and % lift match Phase 4 & direct Pandas calc | `free=0.746706, ctrl=0.650129, lift=14.8550%` | `lift=14.8550%` |
| BQ-13 | **PASS** | Consolidated DuckDB table business_questions_answers has 12 rows | `12` | `12` |

# Unit Economics Validation Results — NightOwl Intelligence (Phase 3)

**Overall Status:** ALL PASSED (15/15 checks passed, 0 failed)  
**Executed Script:** [`src/validate_unit_economics.py`](../src/validate_unit_economics.py)  
**Database:** `data/processed/nightowl.duckdb`

| Check ID | Status | Validation Check | Actual | Expected |
| --- | --- | --- | --- | --- |
| UE-01 | **PASS** | All 9 raw files in data/raw/ remain unchanged (SHA-256) | `changed=[]` | `changed=[]` |
| UE-02 | **PASS** | order_unit_economics has 1 row per delivered order (zero join multiplication) | `316981/316981 vs rec=316981` | `316981` |
| UE-03 | **PASS** | Scenario A net revenue formula verified row-by-row | `0` | `0` |
| UE-04 | **PASS** | Rider cost matches hourly lookup table on every delivered order | `0` | `0` |
| UE-05 | **PASS** | Packaging cost = INR 7.00 charged exactly once per order | `0` | `0` |
| UE-06 | **PASS** | Zero fixed night store cost allocated to day or pre-launch orders | `0` | `0` |
| UE-07 | **PASS** | Total fixed night store cost reconciles exactly across calendar, orders, store-nights, city, hour, and week tables | `cal=2060800.00, ord=2060800.00, snp=2060800.00, city=2060800.00, hr=2060800.00, wk=2060800.00` | `2060800.00` |
| UE-08 | **PASS** | store_night_profitability contains all 896 unique store-nights | `896/896` | `896/896` |
| UE-09 | **PASS** | Contribution margin equations (Scenarios A, B, C) hold row-by-row | `0` | `0` |
| UE-10 | **PASS** | Linked refund total matches refund_transactions (zero double-counting) | `ue=3374553.45, tx=3374553.45` | `exact match` |
| UE-11 | **PASS** | Post-launch Scenario A total contribution margin reconciles across order, city, hour, week, and experiment tables | `ord=13398800.33, city=13398800.33, hr=13398800.33, wk=13398800.33, exp=13398800.33` | `13398800.33` |
| UE-12 | **PASS** | Break-even OVERALL row uses exact order-weighted unit metrics | `orders=29343, cm_pre=48.709627` | `orders=29343, cm_pre=48.709627` |
| UE-13 | **PASS** | Pre-launch + post-launch delivered orders partition equals total (no drops/overlap) | `143255 + 173726 = 316981` | `316981` |
| UE-14 | **PASS** | hourly_profitability covers all 24 IST hours (0-23) | `24/24` | `24/24` |
| UE-15 | **PASS** | Night classification strictly covers IST hours 00:00 inclusive to 04:00 exclusive | `0` | `0` |

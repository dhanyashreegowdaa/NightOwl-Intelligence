# Data Cleaning Report — NightOwl Intelligence (Phase 2)

**Pipeline Script:** [`src/clean_data.py`](../src/clean_data.py)  
**Validation Script:** [`src/validate_data.py`](../src/validate_data.py) (`19/19 PASSED`)  
**Unit & Integration Tests:** `pytest -v` (`18/18 PASSED`)  
**Database:** `data/processed/nightowl.duckdb` (10 tables mirrored as Parquet in `data/processed/`)  
**Raw Data Integrity:** All 9 original files in `data/raw/` verified unchanged via SHA-256 before and after execution.

---

## 1. Phase 1 Verification

Before executing Phase 2 transformations, all Phase 1 counts and SHA-256 checksums were independently re-verified against `data/raw/`:
- **9/9** raw file SHA-256 checksums match `reports/profile_summary.json`.
- `orders.csv`: **340,249** raw rows, **1,133** exact duplicate extra rows, **2,569** semantic duplicate `order_id`s (5,138 rows involved), **10,128** raw `-R` refund rows, **917** raw `is_test = True` rows, **102,224** raw UTC (`Z`) timestamp rows.
- One subtle refinement recorded in Phase 2: **1,598** customers had zero *raw* orders (including `CANCELLED`), whereas **1,666** assigned customers have zero *delivered* orders (`876` `control`, `790` `free_delivery`) — the extra 68 customers placed only `CANCELLED` orders. Both counts are accurate for their respective definitions; Phase 2 preserves all **42,000** assigned users.
- Verified observation boundary of actual non-test `DELIVERED` orders: **`2026-08-03 06:00:31+05:30`** to **`2026-11-22 23:59:33+05:30`**. Non-test `CANCELLED` orders: **`2026-08-03 07:24:45+05:30`** to **`2026-11-22 23:48:35+05:30`**. This confirms the exact 16-week observation window **`[2026-08-03 00:00:00 IST, 2026-11-23 00:00:00 IST)`** and 8-week post-launch window (**56 operating nights × 16 night-enabled stores = 896 store-nights**).

---

## 2. Before-and-After Row Reconciliation

### Sequential Removal Table (Disjoint — Zero Double-Counting)

Source: [`reports/cleaning_audit.csv`](cleaning_audit.csv)

| Step | Stage / Category | Row Delta | Running Total | Disposition |
| ---: | --- | ---: | ---: | --- |
| 0 | `orders.csv` raw input | +340,249 | 340,249 | Read-only string load |
| 1 | Exact duplicate rows removed (all 15 raw cols) | -1,133 | 339,116 | `orders_excluded_audit` (`step_1_exact_dedup`) |
| 2 | Semantic duplicate `order_id`s removed (city/tz variants) | -2,569 | 336,547 | `orders_excluded_audit` (`step_2_semantic_dedup`) |
| 3 | Verified test orders excluded (`is_test = True`, `C_TEST_QA`) | -900 | 335,647 | `orders_excluded_audit` (`step_3_test_exclusion`) |
| 4 | Cancelled orders excluded from delivered KPIs | -8,661 | 326,986 | `orders_excluded_audit` (`step_4_cancelled_exclusion`) |
| 5 | Legitimate refund (`-R`) records separated into ledger | -10,005 | 316,981 | `refund_transactions` + reconciled in `orders_reconciled` |
| 6 | **Final valid delivered orders** | **316,981** | **316,981** | `orders_delivered_clean` & `orders_reconciled` (1 row/order) |

**Exact check:** `1,133 + 2,569 + 900 + 8,661 + 10,005 + 316,981 = 340,249`. Zero records silently discarded.

### Overlapping Issue Counts vs. Sequential Counts

These counts **overlap** and must **not** be summed together:
- **Raw UTC timestamp rows (`legacy_pos`):** **102,224** raw (`94,603` inside final `316,981` delivered orders).
- **Non-canonical raw city rows:** **102,359** raw (`94,796` inside final `316,981` delivered orders).
- **Semantic duplicate source-system pairs (`2,569` unique `order_id`s):** `app+legacy_pos` = **1,547**, `app+app` = **892**, `legacy_pos+legacy_pos` = **130**.
- **Duplicate refund rows (`123` total):** `42` removed in step 1 (exact) + `81` removed in step 2 (semantic).
- **Duplicate test rows (`17` total):** `6` removed in step 1 (exact) + `11` removed in step 2 (semantic), leaving `900` unique test orders removed in step 3.
- **Other exclusions:** `0` orphan FKs remain after removing `C_TEST_QA`; `0` non-refund negative GMV rows; `0` invalid delivery times.

---

## 3. Cleaning Rules Applied & Rationale

1. **Exact duplicate removal first:** Removed `1,133` byte-identical rows across all 15 raw columns before inspecting remaining repeated `order_id`s.
2. **Semantic deduplication with conflict check:** After standardizing `city` and converting timestamps to IST, checked all `2,569` remaining repeated `order_id`s. Verified **0 conflicting non-formatting fields** exist. Selected surviving row deterministically: prefer `source_system = 'app'` over `'legacy_pos'`, then canonical raw city spelling, then earliest raw row number. The pipeline **halts with `ValueError`** if any true conflict ever appears.
3. **City standardization:** Trimmed whitespace, lowercased, and applied verified dictionary mapping (`13` raw values → `{Bengaluru, Mumbai, Gurugram, Hyderabad}`). Strict mode raises on any unmapped city. Preserved `city_raw` for auditing.
4. **Single-pass IST timezone conversion:** Enforced strict coupling (`legacy_pos` = explicit UTC ISO-8601 `Z`, converted once via `tz_convert('Asia/Kolkata')`; `app` = naive IST wall-clock time, localized without shifting). Preserved `created_at_raw`, `source_system`, and `is_utc_raw`. Verified DuckDB `EXTRACT(HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata') == order_hour` on all `316,981` rows (`VAL-08`).
5. **Test-order quarantine:** Excluded all `900` unique `is_test = True` rows (all `customer_id = 'C_TEST_QA'`, `gmv = 1.0`) into `orders_excluded_audit`.
6. **Cancelled-order quarantine:** Retained all `8,661` unique `CANCELLED` rows in `orders_excluded_audit` for auditability while keeping them out of delivered-order tables.
7. **Store-night operating calendar:** Created complete **`896`-row** spine (`16 night_enabled stores × 56 operating nights`, `2026-09-28` to `2026-11-22` IST inclusive), carrying `INR 2,300.00` per store-night (`INR 2,060,800.00` total fixed cost). Function supports zero-order store-nights (`fixed_cost_per_order_inr = NULL`, total retained); actual count on the 56 operating nights is **896 active, 0 zero-order**.
8. **Experiment assignment integrity:** Verified **42,000** unique `customer_id`s (`free_delivery` = `21,098`, `control` = `20,902`, assigned `2026-09-28`). Preserved all `1,666` zero-delivered-order assigned users (`control` = `876`, `free_delivery` = `790`) for Intent-to-Treat denominators in Phase 3.

---

## 4. Processed Tables Created (`data/processed/` & `nightowl.duckdb`)

| Table | Rows | Grain / Purpose |
| --- | ---: | --- |
| `orders_delivered_clean` | 316,981 | 1 row per valid delivered order, with derived IST/band/launch/SLA/official-revenue fields |
| `refund_transactions` | 10,005 | 1 row per unique legitimate `-R` refund, with parent-order cohort attribution |
| `orders_reconciled` | 316,981 | 1 row per valid delivered order with aggregated `refund_amount` and `net_gmv` |
| `customers_clean` | 42,000 | 1 row per customer with experiment group & delivered order count |
| `stores_clean` | 28 | 1 row per store (`16` night-enabled, `12` day-only) |
| `riders_clean` | 240 | 1 row per rider (60 per city) |
| `experiment_assignments_clean` | 42,000 | Full Intent-to-Treat assignment table (includes zero-order users) |
| `cost_rider_by_hour_clean` | 24 | Complete 0–23 IST hourly rider cost lookup |
| `night_store_calendar` | 896 | Complete post-launch store-night spine (16 stores × 56 nights) |
| `orders_excluded_audit` | 13,263 | Every excluded raw row with `exclusion_stage` and `exclusion_reason` |

---

## 5. Derived Analytical Columns (`orders_delivered_clean` / `orders_reconciled`)

- **Audit originals:** `created_at_raw`, `source_system`, `city_raw`, `is_utc_raw`
- **Calendar & bands:** `created_at_ist` (`TIMESTAMPTZ`), `order_date` (`DATE`), `order_hour` (`0–23`), `day_of_week`, `day_of_week_num` (`0=Mon..6=Sun`), `week_number` (`1–16`), `is_night` / `day_night_band` (`00:00–03:59:59 IST`), `is_post_launch` / `launch_period` (`>= 2026-09-28 00:00:00 IST`)
- **SLA & experiment:** `is_on_time` (`delivered_minutes <= promised_minutes`), `delivery_delay_minutes`, `experiment_group`
- **Monetary (pre-refund & reconciled):** `gross_gmv`, `discount`, `delivery_fee`, `refund_amount`, `refund_gmv_signed`, `net_gmv` (`gross_gmv - refund_amount`), `rider_cost_per_order`, `packaging_cost` (`INR 7.00`), `official_net_revenue_pre_refund` (`0.22 × (gross_gmv - discount) + delivery_fee`)

---

## 6. Unresolved Items & Financial Ambiguities (Deferred to Phase 3)

1. **Refund impact on contribution margin:** `cost_sheet.json` gives `Net revenue = 22% × (GMV − discount) + delivery fee` without stating whether refunded GMV reduces contribution margin by `22% × refund_amount` (margin reversal) or `100% × refund_amount` (full cash loss), or whether the **1,790** refunded orders with parent discounts require proportional discount adjustment. Both pre-refund revenue and refund amounts are stored separately so Phase 3 can evaluate clearly and run sensitivity checks.
2. **Official Q10 duplicate wording:** Documented both exact duplicates (`1,133`) and total duplicates (`3,702` = `1,133` exact + `2,569` semantic). Confirm preferred headline phrasing in Phase 3.
3. **Final KPIs and A/B test:** Deliberately **not** calculated in Phase 2 (`Q1–Q12` answers, contribution margin per order, and statistical hypothesis tests belong to Phase 3).

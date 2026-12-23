# Initial Data Audit — NightOwl Intelligence (Phase 1)

**Competition:** AccioJob India AI Open — Round 2 (`Data Analyst (Gen AI) — Build`)  
**Problem:** Zippto Night Owl — Are late-night orders making or losing money?  
**Source Script:** [`src/profile_data.py`](../src/profile_data.py)  
**Machine-Readable Output:** [`reports/profile_summary.json`](profile_summary.json) & [`reports/data_quality_issues.csv`](data_quality_issues.csv)  
**Scope:** Raw data profiling and quality audit only. **No raw files were modified, no cleaning pipeline was executed, and none of the 12 business questions are officially answered in Phase 1.**

---

## 1. Executive Summary

- All **9 original files** exist intact in `data/raw/` (6 CSVs, `cost_sheet.json`, `questions.md`, `README.md`). SHA-256 checksums were recorded before and after profiling.
- The **dimension and lookup tables** (`customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`) are structurally clean: **0 nulls, 0 exact duplicates, 0 non-canonical city spellings, 100% unique primary keys, and complete 0–23 hourly rider-cost coverage**.
- **`orders.csv` (340,249 raw rows × 15 columns)** contains **every** data-quality defect in the dataset, with **175,412 raw rows (51.55%)** carrying at least one diagnostic defect flag (exact duplicate, semantic duplicate, test order, UTC timestamp, non-canonical city, orphan FK, or `discount > gmv`).
- **Four critical forensic discoveries** require explicit design approval before Phase 2 cleaning:
  1. **Hidden semantic duplicates:** Only **1,133** extra duplicate rows are exact string copies across all 15 columns, while **2,569 additional duplicate `order_id`s** differ only in `city` spelling (1,794 `order_id`s) and/or `created_at` + `source_system` UTC/IST encoding (1,547 `order_id`s). **After** city normalization and UTC→IST conversion, **0 conflicting `order_id`s remain**. Naive `df.drop_duplicates()` would miss 2,569 duplicates.
  2. **Refunds (`-R` suffix) use a 6-hour lag:** All **10,128** rows with `-R` suffix match `status = REFUNDED` and negative `gmv` 1-to-1-to-1 (**10,005** unique refund IDs, **0** orphan refunds, all linked to `DELIVERED`, `is_test = False` parent orders by stripping `-R`). Every refund timestamp is **exactly 6.0 hours after** its parent order, causing **4,303** refunds to cross the day/night boundary, **1,473** pre-launch night refund rows, **640** post-launch disabled-store night refund rows, and **36** spillover rows on **`2026-11-23`**.
  3. **Store-night denominator trap (`2026-11-23`):** Across the **56 true operating nights** (`2026-09-28` to `2026-11-22` IST), all **16 night-enabled stores** had orders every night (**896 / 896** active, **0** zero-order store-nights). The **16 zero-order store-nights** seen when spanning through `2026-11-23` (**912** store-nights) occur **exclusively on `2026-11-23`**, a date containing only 36 post-midnight `REFUNDED` spillover rows from `2026-11-22`.
  4. **Test orders explain 100% of relational and extreme-value anomalies:** All **917** raw `is_test = True` rows (900 unique `order_id`s) use a single placeholder customer (`C_TEST_QA`) and `gmv = 1.0`. They account for **100%** of orphan `customer_id` FKs (917), order-vs-customer city mismatches (917), `discount > gmv` rows (171), and non-refund `gmv < 50` rows (917).

---

## 2. Dataset Inventory & Raw Integrity Checksums

| File | Size (Bytes) | Rows | Cols | Exact Dup Extra Rows | SHA-256 Prefix (First 16 Hex) |
| --- | ---: | ---: | ---: | ---: | --- |
| `orders.csv` | 36,922,116 | 340,249 | 15 | 1,133 | `edc4f4fe34450a06` |
| `customers.csv` | 1,172,579 | 42,000 | 3 | 0 | `27f8a912c8571584` |
| `stores.csv` | 628 | 28 | 3 | 0 | `1cb786716e2d85a6` |
| `riders.csv` | 4,094 | 240 | 2 | 0 | `08f1467ad0ae74eb` |
| `experiment_assignment.csv` | 1,260,629 | 42,000 | 3 | 0 | `93f293de82d980d7` |
| `cost_rider_by_hour.csv` | 208 | 24 | 2 | 0 | `4f8ba6517b8b0ee5` |
| `cost_sheet.json` | 324 | — | — | — | `fc6edd8559a59e51` |
| `questions.md` | 1,811 | — | — | — | `182127572eda790d` |
| `README.md` | 810 | — | — | — | `a26302af0458a483` |

Full SHA-256 hashes are recorded in [`reports/profile_summary.json`](profile_summary.json). All 9 raw files remained untouched.

---

## 3. Numerical Ranges & Missingness Profile (`orders.csv` Raw)

Only two columns in `orders.csv` contain blank/null values:
- `promo_code`: **280,899** blank (82.5569%) — expected when no promo code is applied; 0 rows have a blank promo with positive discount, and 0 rows have a promo code with zero discount.
- `delivered_minutes`: **18,921** blank (5.5609%) — **100%** correspond to non-delivered statuses (`REFUNDED`: 10,128; `CANCELLED`: 8,793). **0** missing on `DELIVERED` rows.

All other columns across all 6 CSVs have **0** missing/empty values.

| Column (`orders.csv`) | Non-Null | Min | P05 | P25 | Median | Mean | P75 | P95 | P99 | Max | IQR High Outliers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `gmv` (all raw rows) | 340,249 | -3,166.67 | 197.60 | 362.63 | 501.25 | 538.10 | 685.78 | 1,070.11 | 1,464.26 | 4,088.40 | 11,154 |
| `gmv` (non-REFUNDED) | 330,121 | 1.00 | 239.59 | 375.01 | 510.10 | 564.96 | 693.35 | 1,077.71 | 1,471.72 | 4,088.40 | 11,141 |
| `discount` | 340,249 | 0.00 | 0.00 | 0.00 | 0.00 | 11.35 | 0.00 | 75.00 | 75.00 | 75.00 | 59,350 |
| `delivery_fee` | 340,249 | 0.00 | 0.00 | 15.00 | 15.00 | 14.24 | 15.00 | 15.00 | 25.00 | 25.00 | 14,341 |
| `promised_minutes` | 340,249 | 10.00 | 10.00 | 10.00 | 10.00 | 10.48 | 10.00 | 15.00 | 15.00 | 15.00 | 32,395 |
| `delivered_minutes` (`DELIVERED`) | 321,328 | 4.00 | 4.00 | 7.00 | 9.00 | 9.44 | 12.00 | 15.00 | 18.00 | 27.00 | 1,072 |

*Notes:* For `discount`, `delivery_fee`, and `promised_minutes`, IQR = 0 because the 25th and 75th percentiles coincide; discrete value distributions are more informative (`delivery_fee`: `0.0` = 26,806, `15.0` = 299,102, `25.0` = 14,341; `promised_minutes`: `10` = 307,854, `15` = 32,395; `promo_code`: `SAVE15` = 53,726, `NIGHT15` = 5,624, blank = 280,899). Note that `discount` is capped at **INR 75.00**.

---

## 4. Detailed Investigation of All 14 Data-Quality Checks

### 1. Exact Duplicate Rows and Repeated `order_id`s
- Total raw rows: **340,249**; unique `order_id`s: **336,547** → **3,702** repeated `order_id` extra rows (7,404 total rows involved across duplicate pairs).
- **Exact duplicate extra rows** (identical across all 15 raw columns): **1,133** (2,266 rows involved, every group has size exactly 2).
  - By status: `DELIVERED` = 1,053, `REFUNDED` = 42, `CANCELLED` = 38.
  - By `is_test`: `False` = 1,127, `True` = 6.
  - By `source_system`: `app` = 953, `legacy_pos` = 180.
- **Semantic duplicate `order_id`s** (differing in raw representation only): **2,569** unique `order_id`s (5,138 raw rows involved).
  - Columns differing: `city` (**1,794** `order_id`s), `created_at` (**1,547** `order_id`s), `source_system` (**1,547** `order_id`s).
  - Note: `1,794 + 1,547 - 2,569 = 772` `order_id`s differ in **both** `city` and `created_at`/`source_system`.
  - **Verification:** After standardizing `city` and converting `created_at` to IST, **0** `order_id`s have any conflicting fields!
- Total duplicate `order_id` extra rows breakdown: `DELIVERED` = 3,477, `REFUNDED` = 123, `CANCELLED` = 102; `is_test = False` = 3,685, `is_test = True` = 17.

### 2. Legitimate Refund Rows vs. Duplicate Transactions
- Rows with `-R` suffix: **10,128** (**10,005** unique refund `order_id`s).
- Perfect 1-to-1-to-1 alignment: **10,128** `order_id` ending in `-R` == **10,128** `status = REFUNDED` == **10,128** `gmv < 0`. Zero exceptions.
- **Duplicate refund rows:** **123** (`42` exact raw duplicates + `81` semantic duplicates). After deduplication by `order_id`, **0** parent orders have multiple refund rows.
- **Parent linkage:** Stripping `-R` links **100%** of unique refund IDs (**10,005 / 10,005**) to a `DELIVERED`, `is_test = False` parent order. **0 orphan refunds**.
- **Refund size:** **66** exact full-GMV refunds, **9,939** partial refunds, **0** refunds exceeding parent GMV. All refund rows have `discount = 0.0`, `delivery_fee = 0.0`, and `delivered_minutes = NULL`.
- **Parent discount overlap:** **1,790** of the 10,005 unique refunds belong to parent orders that had a positive discount.
- **Timing anomaly:** Min = median = max time lag after parent order is **exactly 6.0 hours**. Consequently:
  - **4,303** unique refunds fall in a different day/night window than their parent order.
  - **1,473** pre-launch night rows (`00:00–04:00 IST` before `2026-09-28`) are 100% `REFUNDED` rows.
  - **640** post-launch night rows at `night_enabled = False` stores are 100% `REFUNDED` rows.
  - **36** rows on `2026-11-23` (Week 17) are 100% `REFUNDED` rows.

### 3. Test Orders
- `is_test = True`: **917** raw rows (**900** unique `order_id`s; 17 duplicate extra rows = 6 exact + 11 semantic).
- Status breakdown: `DELIVERED` = 886, `CANCELLED` = 31, `REFUNDED` = 0.
- `source_system`: `app` = 663, `legacy_pos` = 254 (UTC).
- All **917** rows use `customer_id = 'C_TEST_QA'` (not in `customers.csv`) and `gmv = 1.0`.
- Hidden test pattern check on `is_test = False` rows: **0** rows with test-like `order_id`, `customer_id`, or `promo_code` patterns.

### 4. Inconsistent City Spellings
- Dimension tables (`customers.csv`, `stores.csv`, `riders.csv`): **0** non-canonical values (strictly `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`).
- `orders.csv`: **13** distinct raw city strings; **102,359** rows (30.0836%) are non-canonical, including **20,665** rows with trailing whitespace (`'bengaluru '` and `'hyderabad '`).

| Raw Value (`repr`) | Row Count | Canonical Target |
| --- | ---: | --- |
| `'Bengaluru'` | 80,300 | `Bengaluru` |
| `'bengaluru '` | 11,624 | `Bengaluru` |
| `'Bangalore'` | 11,578 | `Bengaluru` |
| `'BLR'` | 11,501 | `Bengaluru` |
| `'Mumbai'` | 72,839 | `Mumbai` |
| `'Bombay'` | 15,687 | `Mumbai` |
| `'mumbai'` | 15,577 | `Mumbai` |
| `'Gurugram'` | 42,640 | `Gurugram` |
| `'Gurgaon'` | 9,228 | `Gurugram` |
| `'gurugram'` | 9,088 | `Gurugram` |
| `'Hyderabad'` | 42,111 | `Hyderabad` |
| `'hyderabad '` | 9,041 | `Hyderabad` |
| `'Hyd'` | 9,035 | `Hyderabad` |

- After standardization: **0** unmapped city strings, **0** mismatches vs `stores.city`, **0** mismatches vs `riders.city`, and **917** mismatches vs `customers.city` (100% `C_TEST_QA` test rows).

### 5 & 6. Mixed UTC/IST Timestamps, Formats & `source_system`
- Perfect 1-to-1 coupling between `source_system` and timestamp format:
  - `app`: **238,025** rows — 100% naive space-separated IST (`YYYY-MM-DD HH:MM:SS`).
  - `legacy_pos`: **102,224** rows — 100% ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`).
- **0** unparseable timestamps; **0** mixed formats within either `source_system`.
- Impact of UTC→IST (`+05:30`) conversion on raw UTC rows (**102,224** raw; **102,044** after exact dedup; **101,914** unique `order_id`s):
  - **10,423** rows shift calendar date.
  - **10,206** rows shift **into** the night window (`00:00–04:00 IST`).
  - **7,504** rows shift **out of** the night window.
- `customers.signup_date` and `experiment_assignment.assigned_at`: 100% clean `YYYY-MM-DD` dates.

### 7. Negative Monetary Values & Refund Relationships
- `gmv < 0`: **10,128** rows — **100%** are `REFUNDED` (`-R`). **0** non-refund negative GMV rows.
- `gmv == 0`: **0** rows.
- `discount < 0`: **0** rows; `delivery_fee < 0`: **0** rows.
- `discount > gmv` on non-refund rows: **171** rows — **100%** belong to `is_test = True` (`gmv = 1.0`, `discount = 75.0`). **0** non-test rows affected.
- `promo_code` check:
  - `SAVE15` (53,726 rows): always paired with `delivery_fee = 15.0` (daytime promo).
  - `NIGHT15` (5,624 rows): paired with `delivery_fee = 0.0` (3,019) or `25.0` (2,605) — aligns with free-delivery experiment vs control at night.

### 8. Missing or Invalid Delivery Times
- `delivered_minutes` missing: **18,921** rows — strictly `CANCELLED` (8,793) and `REFUNDED` (10,128).
- `delivered_minutes` missing on `DELIVERED`: **0**.
- `delivered_minutes <= 0`: **0**; `> 60`: **0**; `> 120`: **0**.
- `DELIVERED` range: **4.0 to 27.0 minutes** (median 9.0, p99 18.0). **161** orders exceeded `promised_minutes` by > 10 minutes.
- `promised_minutes`: **0** missing/invalid; values are strictly `10` (307,854) and `15` (32,395).

### 9. Order Status Distribution (Raw)

| Status | Total Raw Rows | % of Raw | `is_test = False` | `is_test = True` |
| --- | ---: | ---: | ---: | ---: |
| `DELIVERED` | 321,328 | 94.4391% | 320,442 | 886 |
| `REFUNDED` | 10,128 | 2.9766% | 10,128 | 0 |
| `CANCELLED` | 8,793 | 2.5843% | 8,762 | 31 |

### 10. Foreign-Key Integrity
- `orders.customer_id` → `customers.customer_id`: **917** missing rows (**1** unique ID: `C_TEST_QA`, 100% `is_test = True`).
- `orders.store_id` → `stores.store_id`: **0** missing.
- `orders.rider_id` → `riders.rider_id`: **0** missing.
- `experiment_assignment.customer_id` ↔ `customers.customer_id`: exact 1-to-1 match (**42,000 / 42,000**; **0** missing in either direction).
- Inactive dimension records: **1,598** customers in `customers.csv` placed 0 orders (**0** stores and **0** riders with 0 orders).

### 11. Experiment Assignment Distribution
- Total assigned customers: **42,000** (100% unique `customer_id`).
- Assignment date: **100%** assigned on `2026-09-28` (exact launch date).
- Overall split: `free_delivery` = **21,098** (50.2333%), `control` = **20,902** (49.7667%) — balanced near 50/50 (worth a formal SRM chi-square check in Phase 2!).
- Split by city: Bengaluru (`free_delivery` 7,255 / `control` 7,119), Mumbai (6,387 / 6,254), Gurugram (3,729 / 3,798), Hyderabad (3,727 / 3,731).

### 12. Night-Enabled Stores & Store-Nights Coverage
- Total stores: **28** (**7 per city**): **16 `night_enabled = True`** (**4 per city**), **12 `night_enabled = False`** (**3 per city**).
- Post-launch operating window (`2026-09-28` to `2026-11-22` = **56 nights**):
  - Expected enabled store-nights: `16 × 56 = 896`.
  - Active enabled store-nights (with ≥1 deduplicated non-test `DELIVERED` night order): **896 / 896 (0 zero-order store-nights)**.
- Calendar span including `2026-11-23` (**57 nights**):
  - Expected: `16 × 57 = 912`.
  - Zero-order store-nights: **16** (1 per enabled store), **all on `2026-11-23`**.
  - Raw rows on `2026-11-23`: **36**, of which **100% are `REFUNDED` spillover rows** from `2026-11-22` evening orders.
- Disabled stores at night (`00:00–04:00 IST`): **0** delivered night orders across the entire dataset (all 640 post-launch night rows at disabled stores are `REFUNDED`).

### 13. Hourly Rider-Cost Coverage
- `cost_rider_by_hour.csv` has **24 rows** covering hours **0–23** with **0 missing hours, 0 duplicates, 0 nulls, 0 negative/zero costs**.
- Three cost tiers:
  - **INR 58.00 / order:** hours `0–3` (official Night window).
  - **INR 42.00 / order:** hours `4–5` and `22–23` (shoulder hours).
  - **INR 34.00 / order:** hours `6–21` (core daytime).
- **0** order hours fall outside the cost lookup table.

### 14. Unexpected Dates & Outliers
- Parsed IST date span: **`2026-08-03 06:00:31+05:30`** to **`2026-11-23 05:03:47+05:30`** (113 calendar dates, 0 missing calendar dates).
  - Pre-launch (Weeks 1–8): `2026-08-03` to `2026-09-27` (56 days, ~19,000–19,400 raw rows/week).
  - Post-launch (Weeks 9–16): `2026-09-28` to `2026-11-22` (56 days, ~23,040–23,638 raw rows/week).
  - Spillover (Week 17): `2026-11-23` (**36** raw rows — all `REFUNDED`).
- Orders before `2026-08-03` IST: **0**.
- `customers.signup_date`: `2025-06-30` to `2026-08-03`. **0** customers have orders prior to `signup_date`.
- Non-test `gmv` outliers: **0** rows `< INR 50` and **0** rows `> INR 5,000` (max **INR 4,088.40**). IQR upper fence (`INR 1,170.86`) flags **11,141** high-basket rows (plausible right-skewed grocery orders; do NOT blindly cap or drop).

---

## 5. Overlap Matrix & Non-Double-Counted Accounting

Many rows in `orders.csv` carry **multiple** flags simultaneously. Never sum individual issue counts directly!

### Pairwise Overlap Matrix (Raw Rows in `orders.csv`)

| Flag | `exact_dup_extra` | `is_test` | `utc_timestamp` | `non_canonical_city` | `refund_row` | `cancelled_status` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `exact_dup_extra` | **1,133** | 6 | 180 | 78 | 42 | 38 |
| `is_test` | 6 | **917** | 254 | 275 | 0 | 31 |
| `utc_timestamp` | 180 | 254 | **102,224** | 30,520 | 2,996 | 2,644 |
| `non_canonical_city` | 78 | 275 | 30,520 | **102,359** | 3,111 | 2,687 |
| `refund_row` | 42 | 0 | 2,996 | 3,111 | **10,128** | 0 |
| `cancelled_status` | 38 | 31 | 2,644 | 2,687 | 0 | **8,793** |

### Defect Count per Row (9 Active Defect Flags)
`0` flags: **164,837** · `1` flag: **143,822** · `2` flags: **31,023** · `3` flags: **425** · `4` flags: **132** · `5` flags: **10**  
Total rows with ≥1 defect flag: **175,412** (51.55% of raw rows).

### Disjoint Raw-Row Reconciliation (Zero Double-Counting)
*Strictly a diagnostic audit reconciliation — NOT a final cleaned dataset or Q1–Q12 answer.*

| Mutually Exclusive Bucket | Rows | Running Balance |
| --- | ---: | ---: |
| Starting raw rows (`orders.csv`) | 340,249 | 340,249 |
| Exact duplicate extra rows (`keep='first'`) | -1,133 | 339,116 |
| Semantic duplicate extra rows (city spelling / UTC-IST format only) | -2,569 | 336,547 |
| Unique `is_test = True` rows (`C_TEST_QA`) | -900 | 335,647 |
| Unique `REFUNDED` (`-R`) rows (retain in separate refund ledger!) | -10,005 | 325,642 |
| Unique `CANCELLED` rows (retain for cancellation audit; excluded from delivered KPIs) | -8,661 | 316,981 |
| Remaining unique non-test `DELIVERED` rows (pending Phase 2 approval) | 316,981 | 0 unexplained |

*Check sum:* `1,133 + 2,569 + 900 + 10,005 + 8,661 + 316,981 = 340,249`.

Among the remaining `316,981` unique non-test `DELIVERED` rows, **95,320** require UTC→IST conversion, **95,247** require city standardization, and **28,485** require **both**.

---

## 6. Official Business Definitions & Flagged Ambiguities

Official definitions extracted from `data/raw/questions.md` and `data/raw/cost_sheet.json`:
- **Night:** `00:00` inclusive to `04:00` exclusive IST; all other hours are Day.
- **Launch:** `2026-09-28 00:00:00 IST` (Week 9).
- **Net revenue:** `0.22 × (GMV − discount) + delivery_fee`.
- **Packaging cost:** `INR 7.00` per order.
- **Rider cost:** Looked up from `cost_rider_by_hour.csv` by IST order hour.
- **Night store operating cost:** `INR 2,300.00` per night-enabled store per night since launch, including zero-order store-nights.
- **Refunds:** Separate negative rows linked via `order_id` (`-R` suffix stripped).

### Ambiguities & Risks Flagged for User Approval (DO NOT Assume Silently)
1. **Refund linkage wording vs. actual key:** `questions.md` says "linked by `order_id`", whereas raw refund rows append **`-R`** (e.g., `O0306630-R` → `O0306630`).
2. **Refund timestamp & window attribution:** All refunds are stamped **+6.0 hours** after the parent order, moving **4,303** refunds across the day/night boundary, creating **1,473** pre-launch night refund rows and **640** disabled-store night refund rows. **Recommendation:** Join refunds to parent `order_id` and attribute them to the **parent order's** timestamp, day/night flag, launch window, and store.
3. **56 operating nights vs. 57 calendar nights (`2026-11-23`):** Including `2026-11-23` (which has only 36 refund spillover rows and 0 orders) adds **16 zero-order store-nights × INR 2,300 = INR 36,800** to night fixed costs. **Recommendation:** Confirm whether the official period ends `2026-11-22 23:59:59 IST` (56 nights, 896 store-nights) or extends to `2026-11-23` (57 nights, 912 store-nights).
4. **Refund impact on net revenue & contribution margin:** `cost_sheet.json` states `Net revenue = 22% × (GMV − discount) + delivery fee` without explicitly specifying whether refunded GMV deducts `0.22 × |refund_gmv|` (gross margin reversal) or `100% × |refund_gmv|` (full refund loss) from contribution margin, or how the **1,790** refunded orders with parent discounts should be adjusted.
5. **Q10 duplicate wording:** Ask whether competition expectations count **all 3,702** duplicate `order_id` rows (exact + semantic) or only **1,133** exact raw copies. We recommend removing **all 3,702** (and documenting both numbers transparently!).
6. **Q12 experiment metric definition:** Clarify whether "night orders per assigned user" uses all **42,000** assigned users as denominator (standard Intent-to-Treat, including the 1,598 users with 0 orders) and whether `CANCELLED` or refunded orders are excluded (per `questions.md`, delivered orders only).
7. **Pre-existing non-standard `delivery_fee`:** Verify whether `NIGHT15` applies only to night orders and whether `free_delivery` treatment applies cleanly to night orders only (note **26,806** zero-fee rows).
8. **Synthetic data check:** Right-skewed `gmv` values up to INR 4,088.40 are plausible grocery orders; **do not** trim/winsorize without business justification.

---

## 7. Recommended Cleaning Decisions (Pending Approval for Phase 2)

1. **Standardize before deduplicating:** Trim whitespace, map all 13 raw city strings to canonical `{Bengaluru, Mumbai, Gurugram, Hyderabad}`, convert `legacy_pos` UTC (`Z`) timestamps to `Asia/Kolkata`, and localize `app` timestamps to `Asia/Kolkata`.
2. **Deduplicate by `order_id`:** Remove all **3,702** duplicate rows (1,133 exact + 2,569 semantic), preferring `source_system = 'app'` deterministically as tie-breaker (all fields verified identical post-normalization).
3. **Quarantine test orders:** Exclude all `is_test = True` rows (**900** unique `order_id`s; `C_TEST_QA`) into an audit table.
4. **Separate refund ledger:** Split `status = 'REFUNDED'` (`-R` suffix, **10,005** unique rows) into a dedicated `refunds` table with `parent_order_id = REPLACE(order_id, '-R', '')`. Attribute refund timing/window to the parent order.
5. **Preserve cancelled orders separately:** Retain `CANCELLED` (**8,661** unique rows) in staging for funnel diagnostics; filter delivered-order KPIs to `status = 'DELIVERED'`.
6. **Build explicit store-night spine:** Generate every `(store_id, night_date)` pair for the **16 `night_enabled` stores** over the approved post-launch date range (56 nights pending confirmation on `2026-11-23`), so fixed INR 2,300/store-night costs are always included.
7. **Validate with automated Pytest checks:** Assert 0 duplicate `order_id`s, 0 orphan FKs, 0 canonical city errors, 0 negative non-refund GMVs, and exact reconciliation back to raw row count **340,249**.

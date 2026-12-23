# Refund Reconciliation Report — NightOwl Intelligence (Phase 2)

**Source Table:** `refund_transactions` (`data/processed/refund_transactions.parquet`) & `orders_reconciled` (`data/processed/orders_reconciled.parquet`)  
**Pipeline Function:** `reconcile_refunds()` in [`src/clean_data.py`](../src/clean_data.py)  
**Validation Checks:** `VAL-12` and `VAL-13` in [`reports/validation_results.md`](validation_results.md) (**PASS**)

---

## 1. Deduplication & Monetary Inflation Prevention

Raw refund rows (`order_id` ending in `-R`, `status = REFUNDED`, negative `gmv`) were **never** discarded as "invalid negative values." However, duplicate refund copies **were** removed so refund totals are not inflated:

| Stage | Refund Row Count | Signed Refund GMV (INR) | Change vs. Prior Stage |
| --- | ---: | ---: | --- |
| Raw `orders.csv` (`-R` rows) | 10,128 | -3,414,789.14 | Baseline |
| After Step 1 exact dedup | 10,086 | -3,399,985.00 | -42 rows (`-14,804.14` INR duplicate inflation removed) |
| After Step 2 semantic dedup | **10,005** | **-3,374,553.45** | -81 rows (`-25,431.55` INR duplicate inflation removed) |

**Total duplicate refund inflation prevented:** **123 rows** = **INR 40,235.69**.

---

## 2. Parent-Order Linkage & Integrity Checks

- **Key transformation:** `parent_order_id = REPLACE(refund_order_id, '-R', '')` (e.g., `O0306630-R` → `O0306630`).
- **Orphan refunds:** **0** (all **10,005 / 10,005** link to a valid, non-test `DELIVERED` parent order).
- **Multiple legitimate refunds per parent order:** **0** in this dataset (pipeline aggregates by `parent_order_id` before left-joining, verified via synthetic unit test `test_refund_reconciliation_multi_partial_orphan_and_exceeding`).
- **Refunds exceeding parent `gross_gmv`:** **0**.
- **Refund type breakdown:** `full` = **66** (|refund| == parent `gross_gmv` within `INR 0.01`), `partial` = **9,939**.
- **Refund row discounts & delivery fees:** `0.00` on all `10,005` refund rows.
- **Parent orders with non-zero discount:** **1,790** of the `10,005` refunded parent orders had a positive discount.

---

## 3. Timing & Cohort Attribution Findings

Every unique refund transaction is stamped **exactly `6.0` hours** after its parent order (`min = median = max = 6.0` hours). If refunds were grouped by their *own* timestamp instead of their *parent order's* cohort:

| Boundary / Spillover Check | Affected Refund Rows | Why Parent Attribution Matters |
| --- | ---: | --- |
| Crossed day/night boundary (`00:00–04:00 IST`) | **4,303** | Evening orders (18:00–21:59) look like "night" refunds; late-night orders look like "day" refunds. |
| Crossed launch boundary (`2026-09-28 00:00 IST`) | **33** | Pre-launch evening orders on `2026-09-27` spill into `2026-09-28` morning. |
| Spilled past observation window (`>= 2026-11-23 00:00 IST`) | **36** | Late-evening `2026-11-22` orders spill into `2026-11-23`, which is NOT an operating night. |

### Refund Count by Parent-Order Cohort (Preserved in `refund_transactions`)
- **Pre-launch parent orders:** **4,328** refund transactions.
- **Post-launch parent orders — Day:** **4,320** refund transactions.
- **Post-launch parent orders — Night:** **1,357** refund transactions.
- **Total post-launch refund amount (by parent cohort):** **INR 1,882,781.03**.

*(Note: Refund timestamps `refund_created_at_ist` are preserved separately in `refund_transactions` and as `refund_first_created_at_ist` / `refund_last_created_at_ist` in `orders_reconciled` for cash-timing analysis if needed.)*

---

## 4. Full-Dataset Monetary Reconciliation

| Field (`orders_reconciled`, `316,981` Delivered Orders) | Amount (INR) |
| --- | ---: |
| Total `gross_gmv` | 179,631,206.20 |
| Total `refund_amount` (`SUM(refund_transactions.refund_amount)`) | 3,374,553.45 |
| Total `net_gmv` (`gross_gmv - refund_amount`) | 176,256,652.75 |
| Check: `gross_gmv - refund_amount - net_gmv` | `0.00` |
| Total `discount` (separate from refund) | 3,707,360.81 |
| Total `delivery_fee` (separate from refund) | 4,654,295.00 |
| Total `official_net_revenue_pre_refund` (`0.22 × (GMV - discount) + delivery_fee`) | 43,357,540.99 |

---

## 5. Documented Accounting Ambiguity (Pending Phase 3)

- `cost_sheet.json` defines `Net revenue = 22% of (GMV − discount) + delivery fee`, and `questions.md` defines net GMV as `GMV minus refunds`.
- In Phase 2, **official pre-refund net revenue (`official_net_revenue_pre_refund`)** and **refund amounts (`refund_amount`, `refund_gmv_signed`)** are intentionally stored as **separate columns**. We do **not** assume whether Phase 3 contribution margin deducts `0.22 × refund_amount` (lost margin on goods) or `1.00 × refund_amount` (full merchandise write-off), nor do we compute final contribution-margin answers here.

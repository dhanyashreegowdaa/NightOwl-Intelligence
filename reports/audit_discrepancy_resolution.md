# Phase 1 vs. Phase 2 Audit Discrepancy Resolution

Verified reproducibly by `resolve_phase1_phase2_discrepancies()` in [`src/unit_economics.py`](../src/unit_economics.py) and stored in [`reports/unit_economics_summary.json`](unit_economics_summary.json). **Zero valid data rows were altered.**

---

## 1. Delivered UTC & Non-Canonical City Count Differences

Both Phase 1 and Phase 2 produce the **exact same `316,981` unique delivered `order_id`s** with identical standardized cities and IST timestamps. The small differences in `is_utc_raw` and `city_raw` counts come **strictly from duplicate survivor selection** inside the `2,569` semantic duplicate pairs:

| Metric (`316,981` Matched Delivered `order_id`s) | Phase 1 (`keep='first'` in raw CSV order) | Phase 2 (prefer `app`, then canonical city) | Difference (`P1 - P2`) | Exact Transition Proof |
| --- | ---: | ---: | ---: | --- |
| Retained UTC (`legacy_pos`) raw rows | 95,320 | 94,603 | **+717** | `717` switched `UTC → app(IST)`, `0` switched `app(IST) → UTC` |
| Retained non-canonical `city_raw` rows | 95,247 | 94,796 | **+451** | `590` switched `non-canon → canon`, `139` switched `canon → non-canon` |

### Why Each Transition Happened
- **UTC difference (`717`):** In `717` semantic duplicate pairs where `legacy_pos` (UTC) appeared earlier in `orders.csv` than `app` (IST), Phase 1's raw file-order `keep='first'` kept the UTC copy, whereas Phase 2 intentionally prioritized `source_system = 'app'` (`_src_rank = 0`).
- **Non-canonical city difference (`451`):**
  - `590` orders switched from non-canonical to canonical because Phase 2 preferred canonical city spellings (or kept `app` which happened to have canonical spelling).
  - `139` orders switched from canonical to non-canonical because `source_system = 'app'` outranked `_city_canon_rank` when the `legacy_pos` copy happened to hold the canonical city string.
  - Because `standardize_city()` maps every raw value to canonical `{Bengaluru, Mumbai, Gurugram, Hyderabad}`, **final standardized `city` is 100% identical** in both cases.

---

## 2. Full-Period vs. Post-Launch Zero-Order Customers (`42,000` Assigned Users)

All counts come directly from `experiment_assignments_clean`, `orders_delivered_clean`, and `orders_excluded_audit`:

| Experiment Group | Assigned Users | Zero Any Non-Test Order (Full 16 Wks, incl. Cancelled) | Zero Delivered Orders (Full 16 Wks) | Zero Delivered Orders (Post-Launch, Day or Night) | Zero Night Delivered Orders (Post-Launch) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `control` | 20,902 | 839 | 876 | 2,204 | 16,476 |
| `free_delivery` | 21,098 | 759 | 790 | 2,216 | 16,556 |
| **Total** | **42,000** | **1,598** | **1,666** | **4,420** | **33,032** |

- **Phase 1's `1,598`** reflects customers with zero *raw non-test orders* (including `CANCELLED`).
- **Phase 2's `1,666`** reflects customers with zero *delivered orders* across all 16 weeks (`68` customers placed only `CANCELLED` orders).
- Neither count replaces the full assigned-user denominator (`42,000` total: `20,902` `control`, `21,098` `free_delivery`) required for Phase 4 Intent-to-Treat analysis.

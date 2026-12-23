# Unit Economics & Profitability Report — NightOwl Intelligence (Phase 3)

**Objective:** Mandatory Requirement M2 — Quick-commerce unit economics, profitability breakdowns, refund sensitivity, and break-even analysis.  
**SQL Models:** [`sql/03_unit_economics.sql`](../sql/03_unit_economics.sql), [`sql/04_profitability_breakdowns.sql`](../sql/04_profitability_breakdowns.sql), [`sql/05_break_even_analysis.sql`](../sql/05_break_even_analysis.sql)  
**Pipeline & Validation:** [`src/unit_economics.py`](../src/unit_economics.py) · [`reports/unit_economics_validation.md`](unit_economics_validation.md) (**15/15 PASS**) · `pytest -v` (**27/27 PASS**)  
**Scope Notice:** This report does **not** complete the 12-question answer table or perform causal A/B hypothesis testing (reserved for Phase 4).

---

## 1. Executive Summary

- **Are late-night orders profitable before fixed store costs?** **Yes.** Post-launch night orders (`29,343` delivered) generate **`+INR 48.71`/order** (`+INR 1,429,286.57` total) before night store fixed costs, with **`86.40%` (`25,351 / 29,343`)** profitable at the variable-margin level.
- **Are they profitable after allocated fixed night store costs (`INR 2,300/store-night` = `INR 2,060,800.00`)?** **No.** Under the official `cost_sheet.json` formula (Scenario A), post-launch night delivery **loses `INR 631,513.43` (`-INR 21.52`/order, `-18.93%` of net revenue)**. Only **`30.00%` (`8,803 / 29,343`)** of night orders and **`15.74%` (`141 / 896`)** of store-nights break even.
- **Does refund treatment change the conclusion?** **No.** Night delivery remains unprofitable across **all three scenarios**: Scenario A (`-INR 21.52`/order), Scenario B (`-INR 24.36`/order), and Scenario C (`-INR 34.44`/order).
- **Best & worst performers (night, Scenario A):**
  - **Best city:** **Bengaluru** (`10,070` orders, `-INR 1.77`/order, `-INR 17,815.72` total).
  - **Worst city (per order):** **Hyderabad** (`5,061` orders, **`-INR 52.14`/order**, `-INR 263,896.17` total). *(Gurugram is close at `-INR 50.65`/order and slightly larger total loss `-INR 265,379.95` due to higher order count `5,239`.)*
  - **Best store:** **`SBEN01`** (Bengaluru) — the **only** store profitable overall under Scenario A (`+INR 0.25`/order, `+INR 636.62` total, `29/56` nights profitable; turns negative `-INR 2.61`/order under Scenario B).
  - **Worst store (per order):** **`SHYD02`** (Hyderabad, `-INR 54.05`/order, `1/56` nights profitable).
- **What is required to reach break-even?** Overall night requires **`47.22` orders/store-night** continuously (`+44.18%` additional volume over `32.75` actual), or **`48` orders/store-night** as the rounded operational target (`+46.57%` additional volume, gap **`-15.25`** orders/store-night). Equivalently, average basket GMV must rise to **`INR 572.90`** vs. **`INR 475.08`** actual (`-INR 97.83` gap, `+20.59%` AOV). In static math, no single tested lever (`+30%` volume, `+15%` basket GMV, or `INR 25` flat fee) reaches break-even alone.
- **Scope distinction:** Contribution margin measures order/store-level economics using `cost_sheet.json` direct costs only; it is **not** company-wide net profit (corporate overhead, marketing, technology, warehousing, and taxes are outside the dataset).
- **Key uncertainties:** Official `cost_sheet.json` does not define refund accounting explicitly (so Scenarios A/B/C are presented separately). Discounted refunded orders (`1,790` across full dataset) and static demand assumptions are flagged below.

---

## 2. Official Financial Model & Scenario Definitions

Source of truth: `data/raw/cost_sheet.json` (loaded dynamically into `cost_sheet_params`):
- `gross_margin_on_goods` = **`0.22`** (22%)
- `packaging_cost_per_order` = **`INR 7.00`**
- `night_store_cost_per_store_per_night_inr` = **`INR 2,300.00`**
- `rider_cost` = hourly lookup from `cost_rider_by_hour.csv` (`INR 58` for `00:00–03:59`, `INR 42` for `04:00–05:59` & `22:00–23:59`, `INR 34` for `06:00–21:59` IST).

**Three Financial Scenarios (full DOUBLE precision internally; rounded for display):**
- **Scenario A (Official Pre-Refund Baseline):** `0.22 × (Gross GMV − discount) + delivery_fee − rider_cost − packaging_cost − allocated_store_cost`.
- **Scenario B (Goods-Margin Reversal Sensitivity):** Scenario A minus `0.22 × refund_amount`.
- **Scenario C (Full Refund-Loss Stress Test):** Scenario A minus `1.00 × refund_amount`.

> **Important:** Scenarios B and C are **sensitivity tests**, not verified accounting policies. Refunds are attributed to their original parent order's city, store, hour band, and launch period. **Limitation:** For refunded parent orders that also received promo discounts (`1,790` full-dataset orders), subtracting `0.22 × refund_amount` does not reverse a proportional share of the original discount; Scenario B is therefore a **simplified sensitivity assumption** for goods-margin reversal. Note also that contribution margin is **not** company-wide net profit.

---

## 3. Post-Launch Day vs. Night Profitability

Operating window: **`2026-09-28 00:00 IST` to `2026-11-23 00:00 IST` exclusive** (`56` operating nights, `16` night-enabled stores = `896` store-nights, **`INR 2,060,800.00`** fixed cost).

| Metric | Day (Post-Launch) | Night (Post-Launch) |
| --- | ---: | ---: |
| Delivered orders | 144,383 | 29,343 |
| Gross GMV (INR) | 83,063,651.18 | 13,940,154.26 |
| Refund amount (INR) | 1,503,782.75 | 378,998.28 |
| Net GMV (INR) | 81,559,868.43 | 13,561,155.98 |
| Weighted AOV — Gross GMV (INR) | 575.30 | 475.08 |
| Discounts (INR) | 1,693,106.82 | 318,078.94 |
| Delivery fees (INR) | 2,165,745.00 | 339,725.00 |
| **Net revenue — Scenario A (INR)** | **20,067,264.76** | **3,336,581.57** |
| Rider costs (INR) | 5,026,270.00 | 1,701,894.00 |
| Packaging costs (INR) | 1,010,681.00 | 205,401.00 |
| Allocated night store costs (INR) | 0.00 | 2,060,800.00 |
| Total CM before store costs — A (INR) | 14,030,313.76 | 1,429,286.57 |
| CM/order before store costs — A (INR) | **+97.17** | **+48.71** |
| **Total CM after store costs — A (INR)** | **14,030,313.76** | **-631,513.43** |
| **CM/order after store costs — A (INR)** | **+97.17** | **-21.52** |
| CM % of Net Revenue — Scenario A | +69.92% | -18.93% |
| Total CM after store costs — B (INR) | 13,699,481.55 | -714,893.05 |
| CM/order after store costs — B (INR) | +94.88 | -24.36 |
| Total CM after store costs — C (INR) | 12,526,531.01 | -1,010,511.71 |
| CM/order after store costs — C (INR) | +86.76 | -34.44 |
| Profitable orders before store costs (A) | 144,241 (99.90%) | 25,351 (86.40%) |
| Profitable orders after store costs (A) | 144,241 (99.90%) | 8,803 (30.00%) |
| Profitable store-nights (A / B / C) | N/A | 141 / 101 / 49 of 896 (15.74% / 11.27% / 5.47%) |

---

## 4. City Profitability — Post-Launch Night (Ranked Best to Worst CM/Order)

Full table (including Day): [`reports/city_profitability.csv`](city_profitability.csv). Each city has `4` enabled stores × `56` nights = `224` store-nights (`INR 515,200.00` fixed cost).

| City | Orders | AOV (INR) | Net Rev A (INR) | CM Pre-Store/Order (INR) | Fixed Cost (INR) | CM Post-Store A (INR) | CM/Order A | CM % Rev A | CM/Order B | CM/Order C | Profitable Orders (A) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Bengaluru** | 10,070 | 477.32 | 1,151,934.28 | +49.39 | 515,200.00 | -17,815.72 | **-1.77** | -1.55% | -4.69 | -15.06 | 4,087 (40.59%) |
| **Mumbai** | 8,973 | 472.94 | 1,014,023.42 | +48.01 | 515,200.00 | -84,421.58 | **-9.41** | -8.33% | -12.34 | -22.73 | 3,135 (34.94%) |
| **Gurugram** | 5,239 | 471.39 | 590,355.05 | +47.68 | 515,200.00 | -265,379.95 | **-50.65** | -44.95% | -53.49 | -63.53 | 803 (15.33%) |
| **Hyderabad** | 5,061 | 478.21 | 580,268.83 | +49.65 | 515,200.00 | -263,896.17 | **-52.14** | -45.48% | -54.67 | -63.64 | 778 (15.37%) |

---

## 5. Additional Breakdowns Summary

- **Hourly (0–23 IST):** [`reports/hourly_profitability.csv`](hourly_profitability.csv). Night hours `0–3` all show similar unit losses (`-INR 21.24` to `-INR 21.84`/order) because order demand falls steeply from `12,281` (hour 0) to `2,963` (hour 3) while variable rider cost is flat at `INR 58`/order. Hours `4–5` have **0** orders. Peak daytime profitability occurs at hour `12` (`+INR 99.32`/order).
- **Weekly (Weeks 1–16):** [`reports/weekly_profitability.csv`](weekly_profitability.csv). Pre-launch Weeks 1–8 (day only) are remarkably stable (`+INR 96.90` to `+INR 97.97`/order). Post-launch night loses between `-INR 71,907.15` (Week 10) and `-INR 84,807.77` (Week 12) every single week.
- **Individual Night Stores (`16` stores × `56` nights):** [`reports/store_night_profitability.csv`](store_night_profitability.csv). Only `SBEN01` is positive in Scenario A (`+INR 636.62` total, `+INR 0.25`/order, `29/56` nights profitable). All 4 Gurugram stores and all 4 Hyderabad stores lose `-INR 48.53` to `-INR 54.05`/order (`0/56` profitable nights except `SHYD02`: `1/56`).
- **Refund Sensitivity (All Segments × A/B/C):** [`reports/refund_sensitivity_analysis.csv`](refund_sensitivity_analysis.csv).
- **Experiment Group Descriptive Profitability (Non-Causal!):**
  - Post-launch Night `control` (`20,902` assigned users, `13,589` orders, `INR 339,725.00` delivery fees): Scenario A CM/order **`-INR 8.31`** (`-INR 112,991.48` total; B: `-INR 11.17`; C: `-INR 21.29`).
  - Post-launch Night `free_delivery` (`21,098` assigned users, `15,754` orders, `INR 0.00` delivery fees): Scenario A CM/order **`-INR 32.91`** (`-INR 518,521.94` total; B: `-INR 35.74`; C: `-INR 45.78`).
  - *Do not treat this descriptive gap as causal lift or A/B conclusion; formal causal testing belongs to Phase 4.*

---

## 6. Break-Even & Static What-If Sensitivity

Full store & city breakdown: [`reports/break_even_analysis.csv`](break_even_analysis.csv) (all `21` rows = `ATTAINABLE` because unit contribution before fixed costs is positive everywhere).

| Level | Actual Orders / Store-Night | Continuous Break-Even | % Vol Needed (Cont.) | Rounded Operational Target | % Vol Needed (Rounded) | Actual Avg Basket (INR) | Break-Even Basket (INR) | Basket Gap (INR) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Overall Night** | 32.75 | **47.22** | +44.18% | **48** | +46.57% | 475.08 | **572.90** | -97.83 |
| Bengaluru | 44.96 | **46.57** | +3.58% | **47** | +4.55% | 477.32 | **485.36** | -8.04 |
| Mumbai | 40.06 | **47.91** | +19.60% | **48** | +19.83% | 472.94 | **515.70** | -42.77 |
| Gurugram | 23.39 | **48.23** | +106.23% | **49** | +109.51% | 471.39 | **701.64** | -230.25 |
| Hyderabad | 22.59 | **46.32** | +105.01% | **47** | +108.02% | 478.21 | **715.23** | -237.01 |

### Static Non-Causal Scenarios (Overall Night, Scenario A)
*Assumes customer demand, discounts, and variable cost/order do NOT change when prices or baskets move.*

| Lever | Scenario | Assumed Orders | Net Revenue (INR) | Total CM After Store (INR) | CM/Order (INR) | Profitable? |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Baseline | Actual night | 29,343 | 3,336,581.57 | -631,513.43 | -21.52 | No |
| Volume | +10% | 32,277.3 | 3,670,239.73 | -488,584.77 | -15.14 | No |
| Volume | +20% | 35,211.6 | 4,003,897.88 | -345,656.12 | -9.82 | No |
| Volume | +30% | 38,145.9 | 4,337,556.04 | -202,727.46 | -5.31 | No |
| Delivery Fee | Flat INR 0 | 29,343 | 2,996,856.57 | -971,238.43 | -33.10 | No |
| Delivery Fee | Flat INR 10 | 29,343 | 3,290,286.57 | -677,808.43 | -23.10 | No |
| Delivery Fee | Flat INR 15 | 29,343 | 3,437,001.57 | -531,093.43 | -18.10 | No |
| Delivery Fee | Flat INR 20 | 29,343 | 3,583,716.57 | -384,378.43 | -13.10 | No |
| Delivery Fee | Flat INR 25 | 29,343 | 3,730,431.57 | -237,663.43 | -8.10 | No |
| Basket Value | +5% GMV | 29,343 | 3,489,923.27 | -478,171.73 | -16.30 | No |
| Basket Value | +10% GMV | 29,343 | 3,643,264.96 | -324,830.04 | -11.07 | No |
| Basket Value | +15% GMV | 29,343 | 3,796,606.66 | -171,488.34 | -5.84 | No |

---

## 7. Key Business Takeaway

The core night-delivery problem is **fixed-cost density**, not negative average variable margin: **`86.40%` (`25,351 / 29,343`)** of night orders have positive contribution before fixed store costs (average **`+INR 48.71`/order**; the remaining `13.60%` do not cover their `INR 65` variable cost individually). Even so, **Gurugram** (`23.4` orders/store-night) and **Hyderabad** (`22.6` orders/store-night) sell less than **half** the `47–49` orders needed to cover the `INR 2,300/night` fixed dark-store cost. Bengaluru (`45.0`) and Mumbai (`40.1`) are closest to break-even. *(Contribution margin measures order/store-level economics only—not company-wide net profit.)*

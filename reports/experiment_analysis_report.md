# A/B Experiment Analysis Report — NightOwl Intelligence (Phase 4)

**Objective:** Causal evaluation of Zippto's night free-delivery experiment (`control`: `INR 25` night fee vs. `free_delivery`: `INR 0` night fee).  
**Method:** Customer-level **Intent-to-Treat (ITT)** using all **`42,000` assigned customers** (`control`: `20,902`; `free_delivery`: `21,098`).  
**SQL & Code:** [`sql/06_experiment_user_metrics.sql`](../sql/06_experiment_user_metrics.sql) · [`sql/07_experiment_analysis.sql`](../sql/07_experiment_analysis.sql) · [`src/experiment_analysis.py`](../src/experiment_analysis.py)  
**Validation & Tests:** [`reports/experiment_validation.md`](experiment_validation.md) (**14/14 PASS**) · `pytest -v` (**35/35 PASS**)  
**Scope Notice:** Does **not** complete the 12-question answer table or build the dashboard (reserved for later phases).

---

## 1. Executive Conclusion (Answers to the 8 Core Questions)

1. **Does free delivery increase night orders significantly?** **Yes.** Night delivered orders rose from **`0.6501`** to **`0.7467`** per assigned customer (**`+0.0966` orders/user, `+14.85%`**, Welch 95% CI `[+0.0670, +0.1262]`, 10,000-iter bootstrap 95% CI `[+0.0670, +0.1269]`, **`p = 1.66e-10`**).
2. **Does it increase the probability of becoming a night customer?** **No statistically significant conversion increase was detected.** Night conversion was **`21.18%`** vs **`21.53%`** (**`+0.35 pp`**, 95% CI `[-0.43 pp, +1.14 pp]`, raw `p = 0.377`, Holm `p = 0.550`). **Results are consistent with increased ordering frequency among night-ordering customers**, rather than statistically detectable customer acquisition.
3. **Does it increase total customer demand or shift demand from daytime?** **No statistically significant evidence of daytime cannibalization.** Daytime orders moved slightly upward (`3.4213` → `3.4539`, `+0.0326`, raw `p = 0.275`, Holm `p = 0.550`). Total post-launch orders rose **`+0.1292`/user (`+3.17%`, raw `p = 1.15e-4`, Holm `p = 6.93e-4`)**; CUPED adjustment using `pre_launch_orders` confirms this with `32.32%` variance reduction (`+0.1334`, `p = 1.31e-6`).
4. **Does incremental demand compensate for lost delivery fee revenue?** **No.** Foregone delivery fees averaged **`-INR 16.25`/assigned user** (`INR 168.29` in foregone fees per incremental night order). Incremental goods margin does **not** cover the fee subsidy or variable rider/packaging costs on extra orders.
5. **What is the economic effect per assigned customer?**
   - **Primary economic outcome (Night CM before fixed store costs, Scenario A):** **`-INR 12.48`/assigned user** (`40.30` → `27.82`, **`-30.96%`**, 95% CI `[-14.16, -10.80]`, **`p = 5.50e-48`**).
   - **Scenario B (`-22%` refund sensitivity):** **`-INR 12.73`/user** (`p = 7.31e-54`, Holm `p = 8.77e-53`).
   - **Scenario C (`-100%` refund stress test):** **`-INR 13.64`/user** (`p = 3.45e-53`, Holm `p = 3.79e-52`).
   - **Additional metric — Night CM after allocated fixed store costs (interference caveat):** **`-INR 19.17`/user** (Scenario A, `p = 4.88e-174`). *(No `% lift` reported because control baseline is negative `-INR 5.41`.)*
   - **Total post-launch CM before store cost (day + night):** `-INR 7.47`/user (`-2.01%`, raw `p = 0.020`, Holm `p = 0.081`).
6. **Which cities show promising results?** **None economically.** Formal HC3 Wald interaction tests show **no statistically significant heterogeneity** across cities (`post_night_orders` `p = 0.321`; `night_converted` `p = 0.379`; `post_night_cm_before_store_a` `p = 0.604`). While raw order lift was highest in Gurugram (`+21.9%`) and Mumbai (`+18.1%`), **all four cities lose `-INR 10.43` to `-INR 14.23`/assigned user** in variable contribution (`Holm p <= 2.44e-7` in every city).
7. **Should Zippto continue, modify, or discontinue the free-delivery offer?** **Discontinue the blanket `INR 0` free-delivery offer.** It is *statistically* effective at driving volume (`+14.85%`), but *economically* destructive: the **estimated full-treatment vs. full-control variable contribution reduction for 42,000 customers is `-INR 524,050.24`** (not the realized half-split experiment loss; scaled linearly to `100K` customers = `-INR 1.25M`). **Proposed future experiment hypotheses** *(not validated optimal policies)* include conditional free delivery above a minimum basket GMV (e.g., `INR 600–700`) or a reduced fee (e.g., `INR 10–15`).
8. **What uncertainty remains?** **Causal interpretation depends on the validity of customer assignment, whose exact randomization mechanism and target split are undocumented** (the 50:50 SRM check is an assumption, not proof). Long-term retention/habit formation beyond 8 weeks is unobserved; `cost_sheet.json` excludes company-wide overhead (contribution margin ≠ net profit); and fixed night store costs create volume-dependent allocation interference.

---

## 2. Experiment Design & Integrity Verification

Full table: [`reports/experiment_integrity_checks.csv`](experiment_integrity_checks.csv).

- **Randomization unit:** Individual `customer_id` (`42,000` unique, 1:1 with `customers.csv`).
- **Assignment date & window:** 100% assigned on `2026-09-28`; exposure window `[2026-09-28 00:00 IST, 2026-11-23 00:00 IST)` (8 weeks).
- **Zero-order customer preservation:** Full 16-week zero-delivered (`control`: `876`, `free_delivery`: `790`); post-launch any zero-delivered (`2,204` / `2,216`); post-launch **night zero-delivered (`control`: `16,476`, `free_delivery`: `16,556`)**.
- **SRM test (assumed 50:50 split):** `control = 20,902` (`49.77%`), `free_delivery = 21,098` (`50.23%`), `chi2 = 0.9147`, **`p = 0.3389`** → No SRM detected. *(Note: non-significant SRM alone does NOT prove randomization validity.)*
- **City balance (chi-square independence):** `chi2 = 2.4062`, **`p = 0.4925`** (balanced).
- **Pre-treatment covariate balance (6 checks):** Every `|SMD| < 0.03` (well below `0.05` convention). `pre_launch_orders` (`SMD = -0.0022`, `p = 0.826`), `pre_launch_gmv` (`SMD = -0.0061`, `p = 0.534`), `pre_launch_cm_a` (`SMD = -0.0068`, `p = 0.484`), `pre_launch_on_time_rate` (`SMD = -0.0126`, `p = 0.231`). *Minor nominal flag:* `tenure_days_at_launch` differs by `~2.95` days (`256.57` vs. `253.62`, `SMD = -0.0256`, `p = 0.0088`) — practically negligible and expected occasionally with `N = 42,000`.
- **Treatment compliance & contamination:** **100.00% compliant.** Every post-launch night `control` order paid `INR 25.00` (`13,589` orders); every `free_delivery` order paid `INR 0.00` (`15,754` orders); **0** multi-fee customers; **0** pre-launch or daytime fee leakage (`INR 15.00` throughout).

---

## 3. Primary, Secondary & Conditional Hypothesis Tests

Full table (with SE, Welch/z CI, and 10,000-iter bootstrap CI): [`reports/experiment_hypothesis_tests.csv`](experiment_hypothesis_tests.csv).  
*Note: Primary outcomes are **analyst-selected** (not claimed preregistered); Holm-Bonferroni controls family-wise error across the 16 `SECONDARY_ITT` outcomes at `alpha = 0.05`.*

| Family | Outcome | Ctrl Mean | Treat Mean | Diff (T−C) | Rel Lift | 95% Bootstrap CI | Raw p | Holm p | Sig? |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |
| **PRIMARY** | Night orders / user (`Q12`) | 0.6501 | 0.7467 | **+0.0966** | +14.85% | `[+0.0670, +0.1269]` | `1.66e-10` | `1.66e-10` | **Yes** |
| **PRIMARY** | Night CM pre-store / user (A) | 40.30 | 27.82 | **-12.48** | -30.96% | `[-14.14, -10.82]` | `5.50e-48` | `5.50e-48` | **Yes** |
| Secondary | Night conversion rate | 21.18% | 21.53% | +0.35 pp | +1.67% | `[-0.43 pp, +1.14 pp]` | `0.377` | `0.550` | No |
| Secondary | Night gross GMV / user (INR) | 308.51 | 355.09 | +46.57 | +15.10% | `[+32.21, +60.93]` | `3.47e-10` | `3.47e-09` | **Yes** |
| Secondary | Night net GMV / user (INR) | 300.08 | 345.48 | +45.40 | +15.13% | `[+31.33, +59.49]` | `3.53e-10` | `3.47e-09` | **Yes** |
| Secondary | Night net revenue / user (A) | 82.56 | 76.36 | -6.20 | -7.51% | `[-9.64, -2.77]` | `4.61e-04` | `2.31e-03` | **Yes** |
| Secondary | Night delivery fee / user (INR) | 16.25 | 0.00 | -16.25 | -100.0% | `[-16.75, -15.77]` | `<1e-300` | `<1e-300` | **Yes** |
| Secondary | Night refund amount / user | 8.44 | 9.60 | +1.17 | +13.83% | `[-0.07, +2.41]` | `0.064` | `0.191` | No |
| Secondary | Night CM pre-store / user (B) | 38.44 | 25.71 | -12.73 | -33.13% | `[-14.36, -11.17]` | `7.31e-54` | `8.77e-53` | **Yes** |
| Secondary | Night CM pre-store / user (C) | 31.86 | 18.22 | -13.64 | -42.82% | `[-15.39, -11.90]` | `3.45e-53` | `3.79e-52` | **Yes** |
| Secondary | Night CM post-store / user (A)* | -5.41 | -24.58 | -19.17 | N/A** | `[-20.50, -17.87]` | `4.88e-174` | `7.32e-173` | **Yes** |
| Secondary | Daytime orders / user | 3.4213 | 3.4539 | +0.0326 | +0.95% | `[-0.0265, +0.0921]` | `0.275` | `0.550` | No |
| Secondary | Total post-launch orders / user | 4.0714 | 4.2006 | +0.1292 | +3.17% | `[+0.0644, +0.1954]` | `1.15e-04` | `6.93e-04` | **Yes** |
| Secondary | Total CM pre-store / user (A) | 371.84 | 364.37 | -7.47 | -2.01% | `[-13.87, -1.32]` | `0.020` | `0.081` | No |
| Secondary | Night on-time orders / user | 0.5218 | 0.6001 | +0.0783 | +15.00% | `[+0.0531, +0.1023]` | `4.88e-10` | `3.91e-09` | **Yes** |
| *Cond. Desc.* | *Customer-weighted night AOV (ordering users)* | *474.34* | *473.89* | *-0.45* | *-0.09%* | *[-6.45, +5.56]* | *0.884* | *—* | *Non-causal* |
| *Cond. Desc.* | *Customer-weighted night avg minutes (ordering)* | *12.53* | *12.56* | *+0.03* | *+0.21%* | *[-0.07, +0.12]* | *0.587* | *—* | *Non-causal* |
| *Cond. Desc.* | *Customer-weighted night on-time % (ordering)* | *80.07%* | *80.21%* | *+0.14 pp* | *+0.18%* | *[-0.93 pp, +1.19 pp]* | *0.797* | *—* | *Non-causal* |

*\*Allocated fixed store cost per order depends on realized volume, introducing shared-cost interference; interpret post-store ITT cautiously.*  
*\*\*Relative % lift suppressed because control baseline is negative.*  
*\*\*\*Note: Customer-weighted conditional AOV weights each night-ordering customer equally, whereas order-weighted AOV (Phase 3 / Q4) weights each delivered order equally. Also, p-values underflowing float64 are displayed as `< 1e-300` rather than exact zero.*

### CUPED Pre-Treatment Precision Check (Strict Pre-Launch Covariates Only)
- `post_night_orders` (~`pre_launch_orders`): var reduction `0.01%`, diff **`+0.0966`** (`p = 1.64e-10`) — virtually identical to unadjusted.
- `post_night_cm_before_store_a` (~`pre_launch_cm_a`): var reduction `0.00%`, diff **`-12.4733`** (`p = 5.87e-48`).
- `post_total_orders` (~`pre_launch_orders`): var reduction **`32.32%`**, diff **`+0.1334`** (SE drops `0.0335 → 0.0276`, `p = 1.31e-6`).

---

## 4. Incremental Business Economics & Rollout Projections

Full table: [`reports/experiment_incremental_economics.csv`](experiment_incremental_economics.csv). Uses normalized per-assigned-user ITT differences; linear extrapolation assumes constant treatment effect and unchanged store/rider capacity.

| Metric | Per Assigned User (95% CI) | Observed `42,000` Users | Illustrative `100,000` Rollout |
| --- | ---: | ---: | ---: |
| Incremental night orders | `+0.0966` `[+0.0670, +0.1262]` | **+4,056** `[+2,812, +5,300]` | **+9,658** `[+6,696, +12,619]` |
| Incremental night gross GMV (INR) | `+46.57` `[+32.03, +61.11]` | +1,955,999 | +4,657,140 |
| Delivery fee revenue delta (INR) | `-16.25` `[-16.75, -15.76]` | -682,636 | -1,625,323 |
| Incremental night CM pre-store — A (INR) | **`-12.48`** `[-14.16, -10.80]` | **-524,050** `[-594,529, -453,572]` | **-1,247,739** `[-1,415,545, -1,079,933]` |
| Incremental night CM pre-store — B (INR) | `-12.73` `[-14.35, -11.12]` | -534,833 | -1,273,411 |
| Incremental night CM pre-store — C (INR) | `-13.64` `[-15.38, -11.90]` | -573,061 | -1,364,432 |

- **Foregone delivery fee per incremental night order:** `-(−16.2532) / 0.0966` = **`INR 168.29`** per extra night order.
- **Variable CM (A) change per incremental night order:** `-12.4774 / 0.0966` = **`-INR 129.20`** per extra night order.

---

## 5. City-Level Heterogeneous Effects (Exploratory)

Full table: [`reports/experiment_city_analysis.csv`](experiment_city_analysis.csv).  
**Joint HC3 Wald interaction tests (Treatment × City):** `post_night_orders` `p = 0.321` · `night_converted` `p = 0.379` · `post_night_cm_before_store_a` `p = 0.604` → **No statistically significant evidence of heterogeneous treatment effects across cities.**

| City | n (`ctrl` / `treat`) | Night Orders Diff (`rel %`, Holm p) | Conversion Diff (Holm p) | Night CM Pre-Store A Diff (Holm p) |
| --- | ---: | ---: | ---: | ---: |
| Bengaluru | `7,119` / `7,255` | `+0.0713` (`+10.74%`, `p = 0.011`) | `-0.31 pp` (`p = 1.00`) | **`-INR 12.85`** (`p = 8.01e-18`) |
| Mumbai | `6,254` / `6,387` | `+0.1178` (`+18.12%`, `p = 8.20e-5`) | `+1.13 pp` (`p = 0.496`) | **`-INR 12.26`** (`p = 9.92e-15`) |
| Gurugram | `3,798` / `3,729` | `+0.1374` (`+21.88%`, `p = 4.39e-4`) | `+1.00 pp` (`p = 0.866`) | **`-INR 10.43`** (`p = 2.44e-7`) |
| Hyderabad | `3,731` / `3,727` | `+0.0675` (`+10.47%`, `p = 0.056`) | `-0.35 pp` (`p = 1.00`) | **`-INR 14.23`** (`p = 7.62e-12`) |

---

## 6. Fixed-Cost Interference Note

Allocated night store cost per order equals `INR 2,300 / store-night order count`. Because treatment increases order volume, it **mechanically changes** the fixed-cost denominator for **both** treatment and control orders in the same store (a classic violation of SUTVA / shared-cost interference). Therefore, **contribution before fixed store costs** is the clean primary causal economic metric, while the decision to keep individual stores open (`INR 2,300/night` fixed cost) is evaluated separately via Phase 3's break-even framework.

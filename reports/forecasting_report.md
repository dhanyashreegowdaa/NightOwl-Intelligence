# Phase 8A — Predictive Demand Intelligence Report

**Forecast Origin (Historical Cutoff):** `2026-11-22` IST (forecasting next 7 nights `2026-11-23 → 2026-11-29` and 14 nights `2026-11-23 → 2026-12-06`)  
**Historical Base:** `896` eligible store-nights (`16` night-enabled stores × `56` post-launch nights; `29,343` delivered night orders; `0` zero-order nights)  
**Selected Model (chosen strictly on validation 7-day WAPE):** **`gbr_pooled`** — *Pooled Gradient Boosting*  
**Competition Classification:** Forecasting is an **additional analytical & product enhancement** — not one of the 12 mandatory numbered questions in `data/raw/questions.md`.

---

## 1. Chronological Backtesting Results (No Random Splits)

- **Validation Window (Model Selection Only):** `2026-10-19 to 2026-11-08` (21 nights)
- **Final Chronological Holdout (Strictly Unseen):** `2026-11-09 to 2026-11-22` (14 nights)

### Validation 7-Day Horizon (Selection Criterion)
| Model | MAE | RMSE | WAPE | Bias | Δ vs. Mean Baseline |
| --- | ---: | ---: | ---: | ---: | ---: |
| `gbr_pooled` | 4.70 | 5.87 | 14.73% | +0.48 | +0.11% |
| `historical_mean` | 4.71 | 5.99 | 14.74% | +1.74 | +0.00% |
| `exp_smoothing` | 5.00 | 6.20 | 15.66% | +0.62 | -6.26% |
| `ridge_pooled` | 5.06 | 6.26 | 15.84% | -0.04 | -7.43% |
| `moving_avg_7` | 5.06 | 6.25 | 15.85% | +0.51 | -7.50% |
| `dow_mean` | 5.21 | 6.59 | 16.30% | +1.74 | -10.58% |
| `seasonal_naive_7` | 6.60 | 8.36 | 20.64% | +0.46 | -40.03% |

### Final Holdout 7-Day Horizon (Out-of-Sample Check)
| Model | MAE | RMSE | WAPE | Bias | Δ vs. Mean Baseline |
| --- | ---: | ---: | ---: | ---: | ---: |
| `gbr_pooled` | 4.61 | 5.96 | 14.53% | +0.58 | +2.38% |
| `historical_mean` | 4.72 | 6.06 | 14.89% | +1.28 | +0.00% |
| `dow_mean` | 4.83 | 6.17 | 15.23% | +1.28 | -2.32% |
| `ridge_pooled` | 4.87 | 6.22 | 15.36% | +0.12 | -3.18% |
| `exp_smoothing` | 4.93 | 6.39 | 15.53% | +0.37 | -4.31% |
| `moving_avg_7` | 5.05 | 6.49 | 15.93% | +0.41 | -6.97% |
| `seasonal_naive_7` | 6.39 | 8.01 | 20.14% | +0.44 | -35.28% |

---

## 2. Uncertainty Calibration (Honest Holdout Coverage)

- **Method:** Empirical validation-set residual quantiles (`q10/q90` for 80%, `q025/q975` for 95%), clipped `>= 0` on lower bounds.
- **Empirical Holdout 7-Day Coverage (Store-Level):** 80% interval covered **`83.93%`** · 95% interval covered **`93.30%`** of holdout store-nights.
- **Important label:** Intervals are **approximate / exploratory** given only `56` post-launch nights. Aggregate city/overall intervals are computed from aggregated validation residuals (not summed store endpoints).

---

## 3. Conditional Forecast & Financial Outlook (Scenario A)

- **Next 7 Nights (`2026-11-23 → 2026-11-29`):** **`3,556.7`** expected night orders (`31.76` orders/store-night vs. `47.23` cont. BE) → conditional post-fixed CM **`₹-84,379.23`** (`BELOW_BREAK_EVEN`).
- **Next 14 Nights (`2026-11-23 → 2026-12-06`):** **`7,127.4`** expected night orders (`31.82` orders/store-night vs. `47.23` cont. BE) → conditional post-fixed CM **`₹-168,088.34`** (`BELOW_BREAK_EVEN`).

---

## 4. Honest Limitations

- Only 8 weeks (56 nights) of post-launch night observations exist — long-term seasonality and holidays are unobservable.
- Forecasts are historical-origin projections starting 2026-11-23 IST (not live operational forecasts).
- Empirical residual quantile intervals are approximate / exploratory given the short calibration window.
- City and overall aggregate intervals use aggregate validation residuals rather than summed store endpoints.
- Conditional contribution projections assume observed post-launch unit economics remain constant; future pricing elasticity is untested.
- Contribution margin excludes corporate overhead, marketing, technology, and taxes — not company-wide net profit.

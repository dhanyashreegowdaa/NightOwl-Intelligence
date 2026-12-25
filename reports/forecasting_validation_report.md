# Forecasting Validation Report (Phase 9.3)

- **Model Selected:** `gbr_pooled` (`HistGradientBoostingRegressor`, depth 3, L2=5) — chosen on chronological validation split (`2026-10-19`–`2026-11-08`), final 14-night holdout (`2026-11-09`–`2026-11-22`) strictly unseen.
- **Validation 7d WAPE:** `historical_mean` `14.7420%` vs `gbr_pooled` `14.7251%` (**`0.0169 pp`**, **`0.11%` relative improvement**).
- **Holdout 7d WAPE:** `historical_mean` `14.8886%` vs `gbr_pooled` **`14.5344%`** (**`0.35 pp`**, **`2.38%` relative improvement**); empirical `80%` coverage `83.93%`, `95%` coverage `93.30%`.
- **Leakage Checks:** Past-only lags, recursive multi-step prediction, mutation-invariance tests in `tests/test_forecasting.py` **PASS**.
- **Limitations:** Short 56-night sample, historical forecast origin `2026-11-22 IST`, no annual seasonality or weather/event features, permutation importance ≠ causality.

"""Forecasting models with leakage-free recursive multi-step prediction.

Implements 4 baselines + 3 statistical/ML candidates:
  1. historical_mean   — per-store expanding mean
  2. moving_avg_7      — per-store last-7-night moving average
  3. seasonal_naive_7  — per-store t-7 same-weekday lag
  4. dow_mean          — per-store day-of-week historical mean
  5. exp_smoothing     — per-store simple exponential smoothing (alpha=0.25)
  6. ridge_pooled      — pooled Ridge regression across stores
  7. gbr_pooled        — pooled shallow HistGradientBoostingRegressor (deterministic)
"""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


RANDOM_SEED = 20261122

MODEL_METADATA: dict[str, dict[str, str]] = {
    "historical_mean": {
        "label": "Historical Mean (Baseline)",
        "family": "Baseline",
        "description": "Per-store arithmetic mean of all observed post-launch nights up to the forecast origin.",
    },
    "moving_avg_7": {
        "label": "7-Night Moving Average",
        "family": "Baseline",
        "description": "Per-store mean of the 7 most recent nights available at forecast origin (recursive for h > 1).",
    },
    "seasonal_naive_7": {
        "label": "Seasonal Naive (t−7)",
        "family": "Baseline",
        "description": "Uses the same store's observed demand from 7 nights prior (recursive for h > 7).",
    },
    "dow_mean": {
        "label": "Day-of-Week Mean",
        "family": "Baseline",
        "description": "Per-store historical mean by weekday (Mon–Sun), falling back to store mean if unseen.",
    },
    "exp_smoothing": {
        "label": "Simple Exponential Smoothing",
        "family": "Statistical",
        "description": "Per-store level-only exponential smoothing (α = 0.25) weighting recent nights higher.",
    },
    "ridge_pooled": {
        "label": "Pooled Ridge Regression",
        "family": "Linear ML",
        "description": "Regularized regression (α = 10) pooled across 16 stores with store/DOW effects and past-only lags.",
    },
    "gbr_pooled": {
        "label": "Pooled Gradient Boosting",
        "family": "Tree ML",
        "description": "Deterministic shallow HistGradientBoostingRegressor (depth 3, L2=5) pooled across stores with recursive lags.",
    },
}

MODEL_NAMES: list[str] = list(MODEL_METADATA.keys())


def _clip_nonneg(val: float) -> float:
    return float(max(0.0, val)) if np.isfinite(val) else 0.0


def _ses_level(series: np.ndarray, alpha: float = 0.25) -> float:
    if len(series) == 0:
        return 0.0
    level = float(series[0])
    for x in series[1:]:
        level = alpha * float(x) + (1.0 - alpha) * level
    return _clip_nonneg(level)


def _predict_single_store_stat(
    model_name: str,
    hist_df: pd.DataFrame,
    future_dates: pd.DatetimeIndex,
) -> list[float]:
    y_hist = list(hist_df["delivered_orders"].astype(float).values)
    d_hist = list(hist_df["dow"].astype(int).values)
    store_mean = float(np.mean(y_hist)) if y_hist else 0.0

    preds: list[float] = []
    if model_name == "historical_mean":
        return [_clip_nonneg(store_mean) for _ in future_dates]

    if model_name == "dow_mean":
        dow_means: dict[int, float] = {}
        for d in range(7):
            vals = [y for y, dw in zip(y_hist, d_hist) if dw == d]
            if vals:
                dow_means[d] = float(np.mean(vals))
        return [_clip_nonneg(dow_means.get(int(dt.day_of_week), store_mean)) for dt in future_dates]

    if model_name == "exp_smoothing":
        lvl = _ses_level(np.asarray(y_hist, dtype=float), alpha=0.25)
        return [_clip_nonneg(lvl) for _ in future_dates]

    work = list(y_hist)
    for _ in future_dates:
        if model_name == "moving_avg_7":
            p = float(np.mean(work[-7:])) if work else 0.0
        elif model_name == "seasonal_naive_7":
            p = float(work[-7]) if len(work) >= 7 else store_mean
        else:
            raise ValueError(f"Unknown statistical model: {model_name}")
        p = _clip_nonneg(p)
        preds.append(p)
        work.append(p)
    return preds


def _fit_predict_ridge_pooled(
    train_df: pd.DataFrame,
    future_dates: pd.DatetimeIndex,
    origin_date: pd.Timestamp,
) -> pd.DataFrame:
    launch_date = train_df["night_date"].min()
    df = train_df.sort_values(["store_id", "night_date"]).copy()
    g = df.groupby("store_id", sort=False)["delivered_orders"]
    df["lag_1"] = g.shift(1)
    df["roll_mean_7"] = g.transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
    fit_df = df.dropna(subset=["lag_1", "roll_mean_7"]).copy()

    cat_cols = ["store_id", "dow"]
    num_cols = ["lag_1", "roll_mean_7", "day_index", "is_weekend"]
    pipe = Pipeline([
        ("prep", ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
            ("num", "passthrough", num_cols),
        ])),
        ("reg", Ridge(alpha=10.0, random_state=RANDOM_SEED)),
    ])
    pipe.fit(fit_df[cat_cols + num_cols], fit_df["delivered_orders"].values)

    # Strictly recursive multi-step forecast using only history up to origin_date
    out_rows: list[dict] = []
    for store_id, sdf in df.groupby("store_id", sort=True):
        city = sdf["city"].iloc[0]
        hist_vals = list(sdf[sdf["night_date"] <= origin_date]["delivered_orders"].astype(float).values)
        for step, dt in enumerate(future_dates, start=1):
            lag_1 = hist_vals[-1] if hist_vals else 0.0
            roll_7 = float(np.mean(hist_vals[-7:])) if hist_vals else 0.0
            day_idx = int((dt - launch_date).days)
            dow = int(dt.day_of_week)
            x = pd.DataFrame([{
                "store_id": store_id,
                "dow": dow,
                "lag_1": lag_1,
                "roll_mean_7": roll_7,
                "day_index": day_idx,
                "is_weekend": int(dow >= 5),
            }])
            p = _clip_nonneg(float(pipe.predict(x)[0]))
            hist_vals.append(p)
            out_rows.append({
                "store_id": store_id,
                "city": city,
                "night_date": dt,
                "step": step,
                "y_pred": p,
            })
    return pd.DataFrame(out_rows)


def _fit_predict_gbr_pooled(
    train_df: pd.DataFrame,
    future_dates: pd.DatetimeIndex,
    origin_date: pd.Timestamp,
) -> pd.DataFrame:
    launch_date = train_df["night_date"].min()
    df = train_df.sort_values(["store_id", "night_date"]).copy()
    stores_sorted = sorted(df["store_id"].unique())
    cities_sorted = sorted(df["city"].unique())
    s_map = {s: i for i, s in enumerate(stores_sorted)}
    c_map = {c: i for i, c in enumerate(cities_sorted)}

    g = df.groupby("store_id", sort=False)["delivered_orders"]
    df["store_code"] = df["store_id"].map(s_map)
    df["city_code"] = df["city"].map(c_map)
    df["lag_1"] = g.shift(1)
    df["lag_7"] = g.shift(7)
    df["roll_mean_7"] = g.transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
    df["roll_std_7"] = g.transform(lambda s: s.shift(1).rolling(7, min_periods=2).std(ddof=1).fillna(0.0))
    fit_df = df.dropna(subset=["lag_1", "lag_7", "roll_mean_7"]).copy()

    feat_cols = ["store_code", "city_code", "dow", "is_weekend", "day_index", "lag_1", "lag_7", "roll_mean_7", "roll_std_7"]
    model = HistGradientBoostingRegressor(
        max_iter=80,
        max_depth=3,
        learning_rate=0.06,
        l2_regularization=5.0,
        min_samples_leaf=15,
        random_state=RANDOM_SEED,
    )
    model.fit(fit_df[feat_cols], fit_df["delivered_orders"].values)

    out_rows: list[dict] = []
    for store_id, sdf in df.groupby("store_id", sort=True):
        city = sdf["city"].iloc[0]
        hist_vals = list(sdf[sdf["night_date"] <= origin_date]["delivered_orders"].astype(float).values)
        for step, dt in enumerate(future_dates, start=1):
            lag_1 = hist_vals[-1] if hist_vals else 0.0
            lag_7 = hist_vals[-7] if len(hist_vals) >= 7 else float(np.mean(hist_vals) if hist_vals else 0.0)
            recent_7 = hist_vals[-7:] if hist_vals else [0.0]
            roll_7 = float(np.mean(recent_7))
            roll_std_7 = float(np.std(recent_7, ddof=1)) if len(recent_7) >= 2 else 0.0
            dow = int(dt.day_of_week)
            x = pd.DataFrame([{
                "store_code": s_map[store_id],
                "city_code": c_map[city],
                "dow": dow,
                "is_weekend": int(dow >= 5),
                "day_index": int((dt - launch_date).days),
                "lag_1": lag_1,
                "lag_7": lag_7,
                "roll_mean_7": roll_7,
                "roll_std_7": roll_std_7,
            }])
            p = _clip_nonneg(float(model.predict(x)[0]))
            hist_vals.append(p)
            out_rows.append({
                "store_id": store_id,
                "city": city,
                "night_date": dt,
                "step": step,
                "y_pred": p,
            })
    return pd.DataFrame(out_rows)


def forecast_all_stores(
    model_name: str,
    panel: pd.DataFrame,
    origin_date: pd.Timestamp,
    horizon: int,
) -> pd.DataFrame:
    """Produce strictly causal multi-step forecasts for all stores from origin_date.

    NEVER reads any row with night_date > origin_date.
    """
    if horizon < 1:
        raise ValueError(f"horizon must be >= 1, got {horizon}")
    train_df = panel[panel["night_date"] <= origin_date].copy()
    if train_df.empty:
        raise ValueError(f"No training observations on or before {origin_date}")

    future_dates = pd.date_range(origin_date + pd.Timedelta(days=1), periods=horizon, freq="D")

    if model_name == "ridge_pooled":
        return _fit_predict_ridge_pooled(train_df, future_dates, origin_date)
    if model_name == "gbr_pooled":
        return _fit_predict_gbr_pooled(train_df, future_dates, origin_date)

    rows: list[dict] = []
    for store_id, sdf in train_df.groupby("store_id", sort=True):
        city = sdf["city"].iloc[0]
        preds = _predict_single_store_stat(model_name, sdf, future_dates)
        for step, (dt, p) in enumerate(zip(future_dates, preds), start=1):
            rows.append({
                "store_id": store_id,
                "city": city,
                "night_date": dt,
                "step": step,
                "y_pred": p,
            })
    return pd.DataFrame(rows)

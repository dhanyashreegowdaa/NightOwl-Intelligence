"""Chronological rolling-origin backtesting, metrics, and residual uncertainty intervals."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.forecasting.models import MODEL_NAMES, forecast_all_stores


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float | int | None]:
    """Compute MAE, RMSE, WAPE, and Bias with zero-denominator safety."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    if len(yt) == 0:
        return {"n": 0, "mae": None, "rmse": None, "wape_pct": None, "bias": None}
    err = yp - yt
    abs_err = np.abs(err)
    sum_true = float(np.sum(yt))
    return {
        "n": int(len(yt)),
        "mae": float(np.mean(abs_err)),
        "rmse": float(np.sqrt(np.mean(err ** 2))),
        "wape_pct": float(100.0 * np.sum(abs_err) / sum_true) if sum_true > 0 else None,
        "bias": float(np.mean(err)),
    }


def _evaluate_origins(
    panel: pd.DataFrame,
    model_name: str,
    origins: list[pd.Timestamp],
    horizon: int,
    split_label: str,
) -> pd.DataFrame:
    actual_idx = panel.set_index(["store_id", "night_date"])["delivered_orders"]
    rows: list[pd.DataFrame] = []
    for origin in origins:
        fc = forecast_all_stores(model_name, panel, origin, horizon)
        fc["model_name"] = model_name
        fc["split"] = split_label
        fc["origin_date"] = origin
        fc["horizon_days"] = horizon
        fc["y_true"] = [
            float(actual_idx.loc[(s, d)]) if (s, d) in actual_idx.index else np.nan
            for s, d in zip(fc["store_id"], fc["night_date"])
        ]
        fc = fc.dropna(subset=["y_true"]).copy()
        rows.append(fc)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def run_chronological_backtest(panel: pd.DataFrame) -> dict:
    """Strict chronological split separating model selection from final holdout.

    56 observed nights (indices 0..55 = 2026-09-28 .. 2026-11-22):
      - Selection / Validation: nights 21..41 (origins at idx 21, 28, 35 for 1d/7d; idx 21, 28 for 14d).
        Final holdout (indices 42..55) is NEVER seen during model selection!
      - Final Chronological Holdout: last 14 nights (2026-11-09 .. 2026-11-22):
          * 1d: rolling daily origins idx 41..54 (14 windows × 16 stores = 224 store-nights)
          * 7d: origins idx 41 & 48 (2 windows × 16 stores × 7 nights = 224 store-nights)
          * 14d: origin idx 41 (1 window × 16 stores × 14 nights = 224 store-nights)
    """
    dates = sorted(panel["night_date"].unique())
    if len(dates) < 56:
        raise ValueError(f"Expected >= 56 nights, found {len(dates)}")

    val_origins_7d = [dates[20], dates[27], dates[34]]       # end at day 27, 34, 41 (< holdout start 42!)
    val_origins_1d = [dates[i] for i in range(27, 41)]        # predict days 28..41
    val_origins_14d = [dates[20], dates[27]]                  # predict days 21..34 and 28..41

    hold_origins_1d = [dates[i] for i in range(41, 55)]       # predict days 42..55 (last 14 nights)
    hold_origins_7d = [dates[41], dates[48]]                  # predict 42..48 & 49..55
    hold_origins_14d = [dates[41]]                            # predict 42..55

    all_bt_frames: list[pd.DataFrame] = []
    comparison_rows: list[dict] = []

    for m in MODEL_NAMES:
        v1 = _evaluate_origins(panel, m, val_origins_1d, 1, "validation")
        v7 = _evaluate_origins(panel, m, val_origins_7d, 7, "validation")
        v14 = _evaluate_origins(panel, m, val_origins_14d, 14, "validation")
        h1 = _evaluate_origins(panel, m, hold_origins_1d, 1, "holdout")
        h7 = _evaluate_origins(panel, m, hold_origins_7d, 7, "holdout")
        h14 = _evaluate_origins(panel, m, hold_origins_14d, 14, "holdout")

        for df_part in (v1, v7, v14, h1, h7, h14):
            if not df_part.empty:
                all_bt_frames.append(df_part)

        for split, hor, df_p, n_win in [
            ("validation", 1, v1, len(val_origins_1d)),
            ("validation", 7, v7, len(val_origins_7d)),
            ("validation", 14, v14, len(val_origins_14d)),
            ("holdout", 1, h1, len(hold_origins_1d)),
            ("holdout", 7, h7, len(hold_origins_7d)),
            ("holdout", 14, h14, len(hold_origins_14d)),
        ]:
            met = compute_metrics(df_p["y_true"].values, df_p["y_pred"].values)
            comparison_rows.append({
                "model_name": m,
                "split": split,
                "horizon_days": hor,
                "eval_windows": n_win,
                **met,
            })

    bt_df = pd.concat(all_bt_frames, ignore_index=True)
    comp_df = pd.DataFrame(comparison_rows)

    # Select best model strictly on VALIDATION 7-day WAPE (never touching final holdout!)
    val7 = comp_df[(comp_df["split"] == "validation") & (comp_df["horizon_days"] == 7)].copy()
    val7 = val7.sort_values(["wape_pct", "mae"], ascending=[True, True]).reset_index(drop=True)
    selected_model = str(val7.iloc[0]["model_name"])

    # Compute % improvement over historical_mean baseline for every row
    base_lookup = {
        (r["split"], int(r["horizon_days"])): float(r["wape_pct"])
        for _, r in comp_df[comp_df["model_name"] == "historical_mean"].iterrows()
        if r["wape_pct"] is not None
    }
    comp_df["wape_improvement_vs_mean_pct"] = [
        round(100.0 * (base_lookup[(r["split"], int(r["horizon_days"]))] - r["wape_pct"]) / base_lookup[(r["split"], int(r["horizon_days"]))], 2)
        if r["wape_pct"] is not None and base_lookup.get((r["split"], int(r["horizon_days"])), 0.0) > 0
        else None
        for _, r in comp_df.iterrows()
    ]

    # Empirical residual quantiles for selected model from VALIDATION residuals (leakage-free!)
    sel_val7_res = (
        bt_df[(bt_df["model_name"] == selected_model) & (bt_df["split"] == "validation") & (bt_df["horizon_days"] == 7)]
        .assign(resid=lambda d: d["y_true"] - d["y_pred"])
    )
    q10_s, q90_s = float(np.quantile(sel_val7_res["resid"], 0.10)), float(np.quantile(sel_val7_res["resid"], 0.90))
    q025_s, q975_s = float(np.quantile(sel_val7_res["resid"], 0.025)), float(np.quantile(sel_val7_res["resid"], 0.975))

    # Empirical holdout coverage check (honest validation!)
    sel_h7 = bt_df[(bt_df["model_name"] == selected_model) & (bt_df["split"] == "holdout") & (bt_df["horizon_days"] == 7)].copy()
    sel_h7["lo80"] = np.maximum(0.0, sel_h7["y_pred"] + q10_s)
    sel_h7["hi80"] = np.maximum(sel_h7["lo80"], sel_h7["y_pred"] + q90_s)
    sel_h7["lo95"] = np.maximum(0.0, sel_h7["y_pred"] + q025_s)
    sel_h7["hi95"] = np.maximum(sel_h7["lo95"], sel_h7["y_pred"] + q975_s)
    cov_80 = float(np.mean((sel_h7["y_true"] >= sel_h7["lo80"]) & (sel_h7["y_true"] <= sel_h7["hi80"])) * 100.0)
    cov_95 = float(np.mean((sel_h7["y_true"] >= sel_h7["lo95"]) & (sel_h7["y_true"] <= sel_h7["hi95"])) * 100.0)

    # Approximate aggregate city/overall residual quantiles from summed daily validation residuals
    agg_city_res = (
        sel_val7_res.groupby(["city", "origin_date", "night_date"], as_index=False)[["y_true", "y_pred"]]
        .sum()
        .assign(resid=lambda d: d["y_true"] - d["y_pred"])
    )
    city_quantiles = {
        city: {
            "q10": float(np.quantile(g["resid"], 0.10)),
            "q90": float(np.quantile(g["resid"], 0.90)),
            "q025": float(np.quantile(g["resid"], 0.025)),
            "q975": float(np.quantile(g["resid"], 0.975)),
        }
        for city, g in agg_city_res.groupby("city")
    }
    agg_all_res = (
        sel_val7_res.groupby(["origin_date", "night_date"], as_index=False)[["y_true", "y_pred"]]
        .sum()
        .assign(resid=lambda d: d["y_true"] - d["y_pred"])
    )
    overall_quantiles = {
        "q10": float(np.quantile(agg_all_res["resid"], 0.10)),
        "q90": float(np.quantile(agg_all_res["resid"], 0.90)),
        "q025": float(np.quantile(agg_all_res["resid"], 0.025)),
        "q975": float(np.quantile(agg_all_res["resid"], 0.975)),
    }

    return {
        "selected_model": selected_model,
        "comparison_df": comp_df,
        "backtest_df": bt_df,
        "store_quantiles": {"q10": q10_s, "q90": q90_s, "q025": q025_s, "q975": q975_s},
        "city_quantiles": city_quantiles,
        "overall_quantiles": overall_quantiles,
        "holdout_coverage_80_pct": round(cov_80, 2),
        "holdout_coverage_95_pct": round(cov_95, 2),
        "split_metadata": {
            "validation_window": f"{dates[21].strftime('%Y-%m-%d')} to {dates[41].strftime('%Y-%m-%d')}",
            "holdout_window": f"{dates[42].strftime('%Y-%m-%d')} to {dates[55].strftime('%Y-%m-%d')}",
            "cutoff_date": dates[55].strftime("%Y-%m-%d"),
            "n_validation_nights": 21,
            "n_holdout_nights": 14,
            "interval_method": "Empirical validation-set residual quantiles (10/90 & 2.5/97.5); lower bounds clipped at 0. Approximate / exploratory due to 56-night sample.",
        },
    }

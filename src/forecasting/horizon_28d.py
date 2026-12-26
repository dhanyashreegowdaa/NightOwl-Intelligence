"""Standalone leakage-free 28-day (4-week) night demand forecasting extension.

Reads nightowl.duckdb strictly read-only (zero DB mutations — safe alongside live container).
Preserves existing 7d and 14d pipeline outputs in DuckDB and forecasting_summary.json.

Chronological holdout design (56 observed post-launch nights: indices 0..55 = 2026-09-28..2026-11-22):
  - Training window: first 28 nights (2026-09-28..2026-10-25, origin idx 27).
  - Unseen 28-day holdout: final 28 nights (2026-10-26..2026-11-22, 16 stores x 28 nights = 448 store-nights).
  - Future-horizon projection: origin 2026-11-22 predicting next 28 nights (2026-11-23..2026-12-20).
  - Empirical uncertainty intervals: derived strictly from holdout residuals (single-origin caveat disclosed).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.forecasting.backtesting import compute_metrics
from src.forecasting.dataset import compute_store_unit_economics_assumptions, load_store_night_panel
from src.forecasting.financial_outlook import build_financial_outlook
from src.forecasting.models import MODEL_METADATA, MODEL_NAMES, RANDOM_SEED, forecast_all_stores


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"
REPORTS_DIR = ROOT_DIR / "reports"


def run_28d_forecast() -> dict:
    panel = load_store_night_panel(DUCKDB_PATH)
    dates = sorted(panel["night_date"].unique())
    if len(dates) < 56:
        raise ValueError(f"Expected >= 56 post-launch nights, found {len(dates)}")

    bt_origin = dates[27]          # 2026-10-25: trains ONLY on first 28 nights!
    fc_origin = dates[-1]          # 2026-11-22: trains on all 56 nights
    actual_idx = panel.set_index(["store_id", "night_date"])["delivered_orders"]

    # 1. Chronological 28-day out-of-sample evaluation across all 7 models
    eval_rows: list[dict] = []
    residuals_by_model: dict[str, np.ndarray] = {}
    for m in MODEL_NAMES:
        fc = forecast_all_stores(m, panel, bt_origin, 28)
        fc["y_true"] = [
            float(actual_idx.loc[(s, d)]) if (s, d) in actual_idx.index else np.nan
            for s, d in zip(fc["store_id"], fc["night_date"])
        ]
        fc = fc.dropna(subset=["y_true"]).copy()
        met = compute_metrics(fc["y_true"].values, fc["y_pred"].values)
        residuals_by_model[m] = fc["y_true"].values - fc["y_pred"].values
        eval_rows.append({
            "model_name": m,
            "label": MODEL_METADATA[m]["label"],
            "family": MODEL_METADATA[m]["family"],
            "origin_date": pd.Timestamp(bt_origin).strftime("%Y-%m-%d"),
            "eval_window": f"{pd.Timestamp(dates[28]).strftime('%Y-%m-%d')} to {pd.Timestamp(dates[55]).strftime('%Y-%m-%d')}",
            "horizon_days": 28,
            **met,
        })

    comp_df = pd.DataFrame(eval_rows).sort_values(["wape_pct", "mae"], ascending=[True, True]).reset_index(drop=True)
    mean_wape = float(comp_df.loc[comp_df["model_name"] == "historical_mean", "wape_pct"].iloc[0])
    comp_df["wape_improvement_vs_mean_pct"] = (
        (mean_wape - comp_df["wape_pct"]) / mean_wape * 100.0
    ).round(4)

    # Best 28-day model selected strictly on the 28-day chronological evaluation
    best_model = str(comp_df.iloc[0]["model_name"])
    resid = residuals_by_model[best_model]
    q10, q90 = float(np.quantile(resid, 0.10)), float(np.quantile(resid, 0.90))
    q025, q975 = float(np.quantile(resid, 0.025)), float(np.quantile(resid, 0.975))

    # 2. 28-day future-horizon projection from origin 2026-11-22 (both best model & historical_mean reference)
    fc_df = forecast_all_stores(best_model, panel, fc_origin, 28)
    fc_df["model_name"] = best_model
    fc_df["origin_date"] = pd.Timestamp(fc_origin).strftime("%Y-%m-%d")
    fc_df["horizon_days"] = 28
    fc_df["lo_80"] = np.maximum(0.0, fc_df["y_pred"] + q10)
    fc_df["hi_80"] = np.maximum(fc_df["lo_80"], fc_df["y_pred"] + q90)
    fc_df["lo_95"] = np.maximum(0.0, fc_df["y_pred"] + q025)
    fc_df["hi_95"] = np.maximum(fc_df["lo_95"], fc_df["y_pred"] + q975)
    fc_df["night_date"] = fc_df["night_date"].dt.strftime("%Y-%m-%d")

    # 3. Financial outlook over 28-day horizon (Scenarios A/B/C via validated simulator engine)
    store_ue_df = compute_store_unit_economics_assumptions(panel)
    fin_df = build_financial_outlook(fc_df, store_ue_df, cost_gm_rate=0.22, horizons=(28,))
    ov_a = fin_df[(fin_df["level"] == "overall") & (fin_df["horizon_days"] == 28) & (fin_df["refund_scenario"] == "A")].iloc[0].to_dict()
    ov_b = fin_df[(fin_df["level"] == "overall") & (fin_df["horizon_days"] == 28) & (fin_df["refund_scenario"] == "B")].iloc[0].to_dict()
    ov_c = fin_df[(fin_df["level"] == "overall") & (fin_df["horizon_days"] == 28) & (fin_df["refund_scenario"] == "C")].iloc[0].to_dict()

    # Save standalone CSV & JSON outputs (zero DuckDB writes!)
    comp_df.to_csv(REPORTS_DIR / "forecast_28d_comparison.csv", index=False)
    fc_df.to_csv(REPORTS_DIR / "forecast_28d_demand.csv", index=False)
    fin_df.to_csv(REPORTS_DIR / "forecast_28d_financial_outlook.csv", index=False)

    best_row = comp_df.iloc[0].to_dict()
    hm_row = comp_df.loc[comp_df["model_name"] == "historical_mean"].iloc[0].to_dict()
    summary = {
        "pipeline_status": "SUCCESS",
        "horizon_days": 28,
        "random_seed": RANDOM_SEED,
        "train_window": f"{pd.Timestamp(dates[0]).strftime('%Y-%m-%d')} to {pd.Timestamp(dates[27]).strftime('%Y-%m-%d')} (28 nights)",
        "holdout_window": f"{pd.Timestamp(dates[28]).strftime('%Y-%m-%d')} to {pd.Timestamp(dates[55]).strftime('%Y-%m-%d')} (28 nights, 448 store-nights)",
        "forecast_origin": pd.Timestamp(fc_origin).strftime("%Y-%m-%d"),
        "forecast_window": f"{fc_df['night_date'].min()} to {fc_df['night_date'].max()} (28 nights, 448 store-nights)",
        "selected_model_28d": best_model,
        "selected_model_label": MODEL_METADATA[best_model]["label"],
        "selected_metrics": {k: round(float(best_row[k]), 4) if isinstance(best_row[k], (int, float, np.floating)) else best_row[k] for k in ["n", "mae", "rmse", "wape_pct", "bias", "wape_improvement_vs_mean_pct"]},
        "historical_mean_metrics": {k: round(float(hm_row[k]), 4) if isinstance(hm_row[k], (int, float, np.floating)) else hm_row[k] for k in ["n", "mae", "rmse", "wape_pct", "bias"]},
        "residual_quantiles_store_level": {"q10": round(q10, 3), "q90": round(q90, 3), "q025": round(q025, 3), "q975": round(q975, 3)},
        "financial_outlook_overall": {"A": ov_a, "B": ov_b, "C": ov_c},
        "limitations": [
            "Only ONE chronological 28-day rolling origin is feasible from 56 post-launch nights (28 train -> 28 holdout); statistical precision is strictly lower than 7d/14d multi-origin validation.",
            "Training on only 28 nights cannot capture monthly seasonality, festivals, or macro demand shifts.",
            "Empirical residual quantiles are illustrative/in-split single-origin bounds (not calibrated out-of-sample coverage guarantees).",
            "Does not fabricate post-2026-11-22 actual observations; all values are historical-origin projections.",
            "Conditional contribution projections hold unit economics constant; CM excludes corporate overhead (not net profit).",
        ],
    }
    (REPORTS_DIR / "forecast_28d_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run_28d_forecast(), indent=2))

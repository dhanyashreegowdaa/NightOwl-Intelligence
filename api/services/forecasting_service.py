"""Read-only FastAPI service for Phase 8A Predictive Demand Intelligence.

Reads precomputed, chronologically validated DuckDB tables produced by
`src.forecasting.pipeline` — zero model training or duplicated financial logic
inside the API layer.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from api.services import aggregate_store
from api.services.analytics import DUCKDB_PATH, REPORTS_DIR, VALID_CITIES, _connect_ro, sanitize_json


SUMMARY_PATH = REPORTS_DIR / "forecasting_summary.json"
VALID_HORIZONS = (7, 14)
VALID_SCENARIOS = ("A", "B", "C")
VALID_SPLITS = ("validation", "holdout")
VALID_BT_HORIZONS = (1, 7, 14)


def _require_tables() -> None:
    if not SUMMARY_PATH.exists():
        raise FileNotFoundError(
            "Forecasting outputs not found. Run `python -m src.forecasting.pipeline` first."
        )


def get_forecast_overview() -> dict[str, Any]:
    _require_tables()
    raw = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    if aggregate_store.active_data_mode() == "aggregate_snapshot":
        raw.update(aggregate_store.get_forecast_overview_meta())
        raw["data_mode"] = "aggregate_snapshot"
        return sanitize_json(raw)
    con = _connect_ro()
    try:
        cities = [
            r[0]
            for r in con.execute(
                "SELECT DISTINCT city FROM forecast_store_demand ORDER BY city"
            ).fetchall()
        ]
        stores = [
            {"store_id": r[0], "city": r[1]}
            for r in con.execute(
                "SELECT DISTINCT store_id, city FROM forecast_store_demand ORDER BY city, store_id"
            ).fetchall()
        ]
    finally:
        con.close()
    raw["available_cities"] = cities
    raw["available_stores"] = stores
    return sanitize_json(raw)


def get_forecast_demand(
    horizon: int = 7,
    city: str | None = None,
    store_id: str | None = None,
) -> dict[str, Any]:
    if horizon not in VALID_HORIZONS:
        raise ValueError(f"horizon must be one of {VALID_HORIZONS}")
    _require_tables()
    if aggregate_store.active_data_mode() == "aggregate_snapshot":
        return aggregate_store.get_forecast_demand(horizon=horizon, city=city, store_id=store_id, valid_cities=VALID_CITIES)

    con = _connect_ro()
    try:
        if store_id:
            chk = con.execute(
                "SELECT DISTINCT city FROM forecast_store_demand WHERE store_id = ?",
                [store_id],
            ).fetchone()
            if chk is None:
                raise KeyError(f"Unknown night-enabled store_id: {store_id}")
            resolved_city = str(chk[0])
            level = "store"
            entity_id = store_id
            store_count = 1

            hist_df = con.execute(
                """
                SELECT CAST(night_date AS DATE) AS night_date,
                       CAST(delivered_orders AS DOUBLE) AS orders,
                       1 AS store_count
                FROM store_night_profitability
                WHERE store_id = ?
                ORDER BY night_date
                """,
                [store_id],
            ).df()
            fc_df = con.execute(
                """
                SELECT night_date, step, y_pred, lo_80, hi_80, lo_95, hi_95, model_name, origin_date
                FROM forecast_store_demand
                WHERE store_id = ? AND horizon_days = ?
                ORDER BY night_date
                """,
                [store_id, horizon],
            ).df()
            be_row = con.execute(
                """
                SELECT be_orders_continuous, be_orders_rounded
                FROM forecast_financial_outlook
                WHERE level = 'store' AND entity_id = ? AND horizon_days = ? AND refund_scenario = 'A'
                """,
                [store_id, horizon],
            ).fetchone()
            interval_note = (
                "Empirical validation-set residual quantiles (store-level, 10/90 & 2.5/97.5; "
                "lower bounds clipped at 0). Approximate / exploratory due to 56-night sample."
            )
        elif city:
            if city not in VALID_CITIES:
                raise KeyError(f"Unknown city: {city}")
            resolved_city = city
            level = "city"
            entity_id = city
            hist_df = con.execute(
                """
                SELECT CAST(night_date AS DATE) AS night_date,
                       CAST(SUM(delivered_orders) AS DOUBLE) AS orders,
                       COUNT(*) AS store_count
                FROM store_night_profitability
                WHERE city = ?
                GROUP BY night_date
                ORDER BY night_date
                """,
                [city],
            ).df()
            fc_df = con.execute(
                """
                SELECT night_date,
                       ROW_NUMBER() OVER (ORDER BY night_date) AS step,
                       y_pred, lo_80, hi_80, lo_95, hi_95, model_name, origin_date, store_count
                FROM forecast_city_demand
                WHERE level = 'city' AND city = ? AND horizon_days = ?
                ORDER BY night_date
                """,
                [city, horizon],
            ).df()
            store_count = int(fc_df["store_count"].iloc[0]) if not fc_df.empty else 4
            be_row = con.execute(
                """
                SELECT be_orders_continuous, be_orders_rounded
                FROM forecast_financial_outlook
                WHERE level = 'city' AND entity_id = ? AND horizon_days = ? AND refund_scenario = 'A'
                """,
                [city, horizon],
            ).fetchone()
            interval_note = (
                "Aggregate city validation residuals (NOT summed store interval endpoints). "
                "Approximate / exploratory due to 56-night sample."
            )
        else:
            resolved_city = "All 4 Markets"
            level = "overall"
            entity_id = "ALL_NIGHT_STORES"
            hist_df = con.execute(
                """
                SELECT CAST(night_date AS DATE) AS night_date,
                       CAST(SUM(delivered_orders) AS DOUBLE) AS orders,
                       COUNT(*) AS store_count
                FROM store_night_profitability
                GROUP BY night_date
                ORDER BY night_date
                """
            ).df()
            fc_df = con.execute(
                """
                SELECT night_date,
                       ROW_NUMBER() OVER (ORDER BY night_date) AS step,
                       y_pred, lo_80, hi_80, lo_95, hi_95, model_name, origin_date, store_count
                FROM forecast_city_demand
                WHERE level = 'overall' AND horizon_days = ?
                ORDER BY night_date
                """,
                [horizon],
            ).df()
            store_count = int(fc_df["store_count"].iloc[0]) if not fc_df.empty else 16
            be_row = con.execute(
                """
                SELECT be_orders_continuous, be_orders_rounded
                FROM forecast_financial_outlook
                WHERE level = 'overall' AND entity_id = 'ALL_NIGHT_STORES' AND horizon_days = ? AND refund_scenario = 'A'
                """,
                [horizon],
            ).fetchone()
            interval_note = (
                "Aggregate portfolio validation residuals (NOT summed store interval endpoints). "
                "Approximate / exploratory due to 56-night sample."
            )

        be_cont = float(be_row[0]) if (be_row and be_row[0] is not None) else None
        be_round = int(be_row[1]) if (be_row and be_row[1] is not None) else None
        be_total_per_night = (be_cont * store_count) if be_cont is not None else None

        hist_records = [
            {
                "night_date": pd.to_datetime(r["night_date"]).strftime("%Y-%m-%d"),
                "orders": round(float(r["orders"]), 2),
                "density_per_store_night": round(float(r["orders"]) / max(1, int(r["store_count"])), 2),
            }
            for _, r in hist_df.iterrows()
        ]
        fc_records = [
            {
                "night_date": str(r["night_date"]),
                "step": int(r["step"]),
                "y_pred": round(float(r["y_pred"]), 2),
                "lo_80": round(float(r["lo_80"]), 2),
                "hi_80": round(float(r["hi_80"]), 2),
                "lo_95": round(float(r["lo_95"]), 2),
                "hi_95": round(float(r["hi_95"]), 2),
                "density_per_store_night": round(float(r["y_pred"]) / max(1, store_count), 2),
                "density_lo_80": round(float(r["lo_80"]) / max(1, store_count), 2),
                "density_hi_80": round(float(r["hi_80"]) / max(1, store_count), 2),
            }
            for _, r in fc_df.iterrows()
        ]

        return sanitize_json({
            "level": level,
            "entity_id": entity_id,
            "city": resolved_city,
            "horizon_days": horizon,
            "store_count": store_count,
            "origin_date": str(fc_df["origin_date"].iloc[0]) if not fc_df.empty else "2026-11-22",
            "model_name": str(fc_df["model_name"].iloc[0]) if not fc_df.empty else "",
            "is_historical_origin": True,
            "interval_note": interval_note,
            "be_orders_continuous_per_sn": round(be_cont, 2) if be_cont is not None else None,
            "be_orders_rounded_per_sn": be_round,
            "be_orders_total_per_night": round(be_total_per_night, 2) if be_total_per_night is not None else None,
            "historical": hist_records,
            "forecast": fc_records,
        })
    finally:
        con.close()


def get_forecast_models() -> dict[str, Any]:
    _require_tables()
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    if aggregate_store.active_data_mode() == "aggregate_snapshot":
        rows = aggregate_store.get_forecast_models_rows()
    else:
        con = _connect_ro()
        try:
            rows = con.execute(
                """
                SELECT model_name, split, horizon_days, eval_windows, n,
                       mae, rmse, wape_pct, bias, wape_improvement_vs_mean_pct
                FROM forecast_model_comparison
                ORDER BY split, horizon_days, wape_pct ASC
                """
            ).df().to_dict(orient="records")
        finally:
            con.close()

    meta = summary.get("model_metadata", {})
    for r in rows:
        m = meta.get(r["model_name"], {})
        r["label"] = m.get("label", r["model_name"])
        r["family"] = m.get("family", "")
        r["description"] = m.get("description", "")

    return sanitize_json({
        "selected_model": summary.get("selected_model"),
        "selected_model_label": summary.get("selected_model_label"),
        "selection_criterion": summary.get("selection_criterion"),
        "split_metadata": summary.get("split_metadata"),
        "holdout_coverage_80_pct": summary.get("holdout_coverage_80_pct"),
        "holdout_coverage_95_pct": summary.get("holdout_coverage_95_pct"),
        "models": rows,
        "model_metadata": meta,
    })


def get_forecast_backtesting(
    model: str | None = None,
    split: str = "holdout",
    horizon: int = 7,
    city: str | None = None,
) -> dict[str, Any]:
    if split not in VALID_SPLITS:
        raise ValueError(f"split must be one of {VALID_SPLITS}")
    if horizon not in VALID_BT_HORIZONS:
        raise ValueError(f"horizon must be one of {VALID_BT_HORIZONS}")
    if city and city not in VALID_CITIES:
        raise KeyError(f"Unknown city: {city}")
    _require_tables()

    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    chosen_model = model or summary.get("selected_model", "gbr_pooled")
    if aggregate_store.active_data_mode() == "aggregate_snapshot":
        return aggregate_store.get_forecast_backtesting(chosen_model=chosen_model, split=split, horizon=horizon, city=city)

    con = _connect_ro()
    try:
        valid_models = {
            r[0] for r in con.execute("SELECT DISTINCT model_name FROM forecast_backtest_results").fetchall()
        }
        if chosen_model not in valid_models:
            raise KeyError(f"Unknown model: {chosen_model}")

        params: list[Any] = [chosen_model, split, horizon]
        city_clause = ""
        if city:
            city_clause = "AND city = ?"
            params.append(city)

        # Store-night metrics (for accurate MAE/RMSE/WAPE/Bias matching comparison table)
        met_df = con.execute(
            f"""
            SELECT y_true, y_pred
            FROM forecast_backtest_results
            WHERE model_name = ? AND split = ? AND horizon_days = ? {city_clause}
            """,
            params,
        ).df()

        # Daily series aggregated across matching stores & averaged across overlapping windows on same date
        series_df = con.execute(
            f"""
            WITH win_daily AS (
                SELECT origin_date, night_date,
                       SUM(y_true) AS y_true_sum,
                       SUM(y_pred) AS y_pred_sum
                FROM forecast_backtest_results
                WHERE model_name = ? AND split = ? AND horizon_days = ? {city_clause}
                GROUP BY origin_date, night_date
            )
            SELECT night_date,
                   AVG(y_true_sum) AS y_true,
                   AVG(y_pred_sum) AS y_pred,
                   COUNT(*) AS eval_windows
            FROM win_daily
            GROUP BY night_date
            ORDER BY night_date
            """,
            params,
        ).df()

        # City breakdown for this model/split/horizon
        city_df = con.execute(
            """
            SELECT city,
                   COUNT(*) AS n,
                   AVG(ABS(y_pred - y_true)) AS mae,
                   SQRT(AVG(POWER(y_pred - y_true, 2))) AS rmse,
                   CASE WHEN SUM(y_true) > 0 THEN 100.0 * SUM(ABS(y_pred - y_true)) / SUM(y_true) ELSE NULL END AS wape_pct,
                   AVG(y_pred - y_true) AS bias
            FROM forecast_backtest_results
            WHERE model_name = ? AND split = ? AND horizon_days = ?
            GROUP BY city
            ORDER BY city
            """,
            [chosen_model, split, horizon],
        ).df()
    finally:
        con.close()

    if len(met_df) > 0:
        err = met_df["y_pred"] - met_df["y_true"]
        sum_true = float(met_df["y_true"].sum())
        metrics = {
            "n": int(len(met_df)),
            "mae": round(float(err.abs().mean()), 2),
            "rmse": round(float((err ** 2).mean() ** 0.5), 2),
            "wape_pct": round(100.0 * float(err.abs().sum()) / sum_true, 2) if sum_true > 0 else None,
            "bias": round(float(err.mean()), 2),
        }
    else:
        metrics = {"n": 0, "mae": None, "rmse": None, "wape_pct": None, "bias": None}

    return sanitize_json({
        "model_name": chosen_model,
        "split": split,
        "horizon_days": horizon,
        "city": city or "All 4 Markets",
        "metrics": metrics,
        "daily_series": [
            {
                "night_date": str(r["night_date"]),
                "y_true": round(float(r["y_true"]), 2),
                "y_pred": round(float(r["y_pred"]), 2),
                "residual": round(float(r["y_true"]) - float(r["y_pred"]), 2),
                "eval_windows": int(r["eval_windows"]),
            }
            for _, r in series_df.iterrows()
        ],
        "city_breakdown": [
            {
                "city": str(r["city"]),
                "n": int(r["n"]),
                "mae": round(float(r["mae"]), 2),
                "rmse": round(float(r["rmse"]), 2),
                "wape_pct": round(float(r["wape_pct"]), 2) if r["wape_pct"] is not None else None,
                "bias": round(float(r["bias"]), 2),
            }
            for _, r in city_df.iterrows()
        ],
    })


def get_forecast_financial_outlook(
    horizon: int = 7,
    scenario: str = "A",
    city: str | None = None,
) -> dict[str, Any]:
    if horizon not in VALID_HORIZONS:
        raise ValueError(f"horizon must be one of {VALID_HORIZONS}")
    if scenario not in VALID_SCENARIOS:
        raise ValueError(f"scenario must be one of {VALID_SCENARIOS}")
    if city and city not in VALID_CITIES:
        raise KeyError(f"Unknown city: {city}")
    _require_tables()
    if aggregate_store.active_data_mode() == "aggregate_snapshot":
        return aggregate_store.get_forecast_financial_outlook(horizon=horizon, scenario=scenario, city=city)

    con = _connect_ro()
    try:
        overall_row = con.execute(
            """
            SELECT * FROM forecast_financial_outlook
            WHERE level = 'overall' AND horizon_days = ? AND refund_scenario = ?
            """,
            [horizon, scenario],
        ).df().to_dict(orient="records")

        city_rows = con.execute(
            """
            SELECT * FROM forecast_financial_outlook
            WHERE level = 'city' AND horizon_days = ? AND refund_scenario = ?
            ORDER BY city
            """,
            [horizon, scenario],
        ).df().to_dict(orient="records")

        store_params: list[Any] = [horizon, scenario]
        city_clause = ""
        if city:
            city_clause = "AND city = ?"
            store_params.append(city)
        store_rows = con.execute(
            f"""
            SELECT * FROM forecast_financial_outlook
            WHERE level = 'store' AND horizon_days = ? AND refund_scenario = ? {city_clause}
            ORDER BY city, entity_id
            """,
            store_params,
        ).df().to_dict(orient="records")

        # Scenarios A/B/C comparison for selected scope (overall or city)
        target_level = "city" if city else "overall"
        target_entity = city if city else "ALL_NIGHT_STORES"
        scen_rows = con.execute(
            """
            SELECT * FROM forecast_financial_outlook
            WHERE level = ? AND entity_id = ? AND horizon_days = ?
            ORDER BY refund_scenario
            """,
            [target_level, target_entity, horizon],
        ).df().to_dict(orient="records")
    finally:
        con.close()

    return sanitize_json({
        "horizon_days": horizon,
        "refund_scenario": scenario,
        "city_filter": city or "All 4 Markets",
        "overall": overall_row[0] if overall_row else None,
        "cities": city_rows,
        "stores": store_rows,
        "scenario_comparison": scen_rows,
        "notes": [
            "Conditional on forecasted demand and constant observed post-launch unit economics per store.",
            "Contribution margin excludes corporate overhead, marketing, technology, and taxes — not company-wide net profit.",
            "City/overall interval densities reflect weighted store 80% bounds for risk screening; demand chart intervals use aggregate validation residuals.",
            "Risk classifications compare the 80% forecast density range against break-even — no fabricated probabilities or automatic store-closure directives.",
        ],
    })


def get_forecast_export_rows(horizon: int = 7) -> list[dict[str, Any]]:
    if horizon not in VALID_HORIZONS:
        raise ValueError(f"horizon must be one of {VALID_HORIZONS}")
    _require_tables()
    if aggregate_store.active_data_mode() == "aggregate_snapshot":
        return aggregate_store.get_forecast_export_rows(horizon=horizon)
    con = _connect_ro()
    try:
        df = con.execute(
            """
            SELECT store_id, city, night_date, step, origin_date, horizon_days, model_name,
                   y_pred, lo_80, hi_80, lo_95, hi_95
            FROM forecast_store_demand
            WHERE horizon_days = ?
            ORDER BY city, store_id, night_date
            """,
            [horizon],
        ).df()
    finally:
        con.close()
    return sanitize_json(df.to_dict(orient="records"))


def get_backtest_export_rows() -> list[dict[str, Any]]:
    _require_tables()
    if aggregate_store.active_data_mode() == "aggregate_snapshot":
        return sanitize_json(aggregate_store.get_forecast_models_rows())
    con = _connect_ro()
    try:
        df = con.execute(
            """
            SELECT model_name, split, horizon_days, eval_windows, n,
                   mae, rmse, wape_pct, bias, wape_improvement_vs_mean_pct
            FROM forecast_model_comparison
            ORDER BY split, horizon_days, wape_pct ASC
            """
        ).df()
    finally:
        con.close()
    return sanitize_json(df.to_dict(orient="records"))

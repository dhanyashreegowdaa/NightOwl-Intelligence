"""Export a compact, privacy-safe aggregate snapshot from read-only DuckDB.

NEVER exports raw rows, order IDs, customer IDs, rider IDs, or small cells (< 10 orders/customers).
Enables explicit `DATA_MODE=aggregate` deployment when hosting `nightowl.duckdb` is unavailable
or awaiting organizer authorization.

Run from repository root:
    .\\.venv\\Scripts\\python.exe -m src.export_aggregate_snapshot
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"
OUTPUT_PATH = ROOT_DIR / "data" / "aggregate" / "nightowl_aggregate_snapshot.json"
REPORTS_DIR = ROOT_DIR / "reports"

SCHEMA_VERSION = "1.0.0"
MIN_CELL_THRESHOLD = 10

FORBIDDEN_KEYS = frozenset({
    "order_id",
    "customer_id",
    "rider_id",
    "promo_code",
    "email",
    "phone",
    "customer_name",
    "rider_name",
    "address",
})

EXCLUDED_TABLES = [
    "orders_delivered_clean",
    "orders_reconciled",
    "orders_excluded_audit",
    "refund_transactions",
    "order_unit_economics",
    "customers_clean",
    "riders_clean",
    "experiment_assignments_clean",
    "experiment_user_metrics",
    "forecast_backtest_results (store-night raw rows; only city/model aggregates retained)",
]


def _sanitize(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return round(v, 6)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, pd.Timestamp):
        return obj.strftime("%Y-%m-%d")
    if hasattr(obj, "isoformat"):
        return obj.isoformat()[:10]
    return obj


def _assert_no_forbidden_keys(obj: Any, path: str = "$") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_KEYS:
                raise ValueError(f"Privacy violation: forbidden key '{k}' at {path}")
            _assert_no_forbidden_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_forbidden_keys(item, f"{path}[{idx}]")


def _check_min_count(name: str, rows: list[dict[str, Any]], col: str, min_allowed: int = MIN_CELL_THRESHOLD) -> int:
    if not rows:
        raise ValueError(f"Aggregate cube '{name}' is unexpectedly empty")
    min_val = min(int(r[col]) for r in rows if r.get(col) is not None)
    if min_val < min_allowed:
        raise ValueError(f"Privacy violation in '{name}': min({col})={min_val} < {min_allowed}")
    return min_val


def _metric_block(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty:
        return {"n": 0, "mae": None, "rmse": None, "wape_pct": None, "bias": None}
    err = df["y_pred"] - df["y_true"]
    sum_true = float(df["y_true"].sum())
    return {
        "n": int(len(df)),
        "mae": round(float(err.abs().mean()), 2),
        "rmse": round(float((err ** 2).mean() ** 0.5), 2),
        "wape_pct": round(100.0 * float(err.abs().sum()) / sum_true, 2) if sum_true > 0 else None,
        "bias": round(float(err.mean()), 2),
    }


def _agg_measures_sql(group_cols: str, where_sql: str = "1=1", extra_select: str = "") -> str:
    prefix = f"{extra_select}, " if extra_select else ""
    return f"""
        SELECT
            {group_cols},
            {prefix}
            COUNT(*) AS orders,
            COALESCE(SUM(gross_gmv), 0.0) AS gross_gmv,
            COALESCE(SUM(refund_amount), 0.0) AS refund_amount,
            COALESCE(SUM(discount), 0.0) AS discounts,
            COALESCE(SUM(delivery_fee), 0.0) AS delivery_fees,
            COALESCE(SUM(net_revenue_scenario_a), 0.0) AS net_revenue_a,
            COALESCE(SUM(rider_cost), 0.0) AS rider_costs,
            COALESCE(SUM(packaging_cost), 0.0) AS packaging_costs,
            COALESCE(SUM(variable_cost), 0.0) AS variable_costs,
            COALESCE(SUM(allocated_store_cost), 0.0) AS pro_rata_store_costs,
            COALESCE(SUM(CASE WHEN has_refund THEN 1 ELSE 0 END), 0) AS refunded_orders,
            COALESCE(SUM(CASE WHEN delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL AND delivered_minutes <= promised_minutes THEN 1 ELSE 0 END), 0) AS on_time_orders,
            COALESCE(SUM(CASE WHEN delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL THEN 1 ELSE 0 END), 0) AS sla_valid_orders,
            COALESCE(SUM(delivered_minutes), 0.0) AS sum_delivered_minutes,
            COALESCE(SUM(CASE WHEN delivered_minutes IS NOT NULL THEN 1 ELSE 0 END), 0) AS count_delivered_minutes,
            COALESCE(SUM(promised_minutes), 0.0) AS sum_promised_minutes,
            COALESCE(SUM(CASE WHEN promised_minutes IS NOT NULL THEN 1 ELSE 0 END), 0) AS count_promised_minutes,
            COALESCE(SUM(CASE WHEN (net_revenue_scenario_a - variable_cost) > 0 THEN 1 ELSE 0 END), 0) AS pos_var_orders_a,
            COALESCE(SUM(CASE WHEN (net_revenue_scenario_a - 0.22 * refund_amount - variable_cost) > 0 THEN 1 ELSE 0 END), 0) AS pos_var_orders_b,
            COALESCE(SUM(CASE WHEN (net_revenue_scenario_a - 1.00 * refund_amount - variable_cost) > 0 THEN 1 ELSE 0 END), 0) AS pos_var_orders_c
        FROM order_unit_economics
        WHERE {where_sql}
        GROUP BY {group_cols}
        ORDER BY {group_cols}
    """


def build_snapshot(duckdb_path: Path = DUCKDB_PATH, output_path: Path = OUTPUT_PATH) -> dict[str, Any]:
    if not duckdb_path.exists():
        raise FileNotFoundError(f"DuckDB warehouse missing at {duckdb_path}")

    con = duckdb.connect(str(duckdb_path), read_only=True)
    try:
        con.execute("SET TimeZone = 'Asia/Kolkata';")

        min_dt, max_dt = con.execute(
            "SELECT MIN(order_date), MAX(order_date) FROM orders_delivered_clean"
        ).fetchone()

        stores = con.execute(
            "SELECT store_id, city, night_enabled FROM stores_clean ORDER BY city, store_id"
        ).df().to_dict(orient="records")

        weeks = con.execute(
            """
            SELECT week_number, launch_period,
                   MIN(order_date) AS start_date,
                   MAX(order_date) AS end_date
            FROM order_unit_economics
            GROUP BY week_number, launch_period
            ORDER BY week_number
            """
        ).df().to_dict(orient="records")

        cost_rider = con.execute(
            "SELECT hour, rider_cost_per_order, is_night_hour FROM cost_rider_by_hour_clean ORDER BY hour"
        ).df().to_dict(orient="records")

        cost_sheet_rows = con.execute("SELECT * FROM cost_sheet_params").df().to_dict(orient="records")

        # ── Privacy-safe aggregate cubes (all verified >= 10 orders/row) ─────────
        daily_city_band_arm = con.execute(
            _agg_measures_sql("order_date, week_number, launch_period, city, day_night_band, experiment_group")
        ).df().to_dict(orient="records")

        week_hour_arm = con.execute(
            _agg_measures_sql("week_number, launch_period, order_hour, day_night_band, experiment_group")
        ).df().to_dict(orient="records")

        post_city_hour_arm = con.execute(
            _agg_measures_sql(
                "city, order_hour, day_night_band, experiment_group",
                where_sql="is_post_launch",
            )
        ).df().to_dict(orient="records")

        post_city_store_band_arm = con.execute(
            _agg_measures_sql(
                "city, store_id, day_night_band, experiment_group",
                where_sql="is_post_launch",
            )
        ).df().to_dict(orient="records")

        # Store-night profitability (896 rows; matches reports/store_night_profitability.csv; min 10 orders)
        store_night_prof = con.execute(
            "SELECT * FROM store_night_profitability ORDER BY night_date, store_id"
        ).df().to_dict(orient="records")

        # Precomputed night repeat-rate slices (NEVER sum distinct counts across overlapping slices!)
        def _repeat_rows(extra_cols: str, where_sql: str = "is_post_launch AND is_night") -> list[dict[str, Any]]:
            if extra_cols:
                sql = f"""
                    WITH cc AS (
                        SELECT {extra_cols}, customer_id, COUNT(*) AS cnt
                        FROM order_unit_economics WHERE {where_sql}
                        GROUP BY {extra_cols}, customer_id
                    )
                    SELECT {extra_cols},
                           COUNT(*) AS unique_customers,
                           COALESCE(SUM(CASE WHEN cnt = 1 THEN 1 ELSE 0 END), 0) AS one_time_customers,
                           COALESCE(SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END), 0) AS repeat_customers,
                           100.0 * COALESCE(SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END), 0) / NULLIF(COUNT(*), 0) AS repeat_rate_pct
                    FROM cc
                    GROUP BY {extra_cols}
                    ORDER BY {extra_cols}
                """
            else:
                sql = f"""
                    WITH cc AS (
                        SELECT customer_id, COUNT(*) AS cnt
                        FROM order_unit_economics WHERE {where_sql}
                        GROUP BY customer_id
                    )
                    SELECT COUNT(*) AS unique_customers,
                           COALESCE(SUM(CASE WHEN cnt = 1 THEN 1 ELSE 0 END), 0) AS one_time_customers,
                           COALESCE(SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END), 0) AS repeat_customers,
                           100.0 * COALESCE(SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END), 0) / NULLIF(COUNT(*), 0) AS repeat_rate_pct
                    FROM cc
                """
            return con.execute(sql).df().to_dict(orient="records")

        repeat_slices = {
            "overall_post_launch": _repeat_rows("")[0],
            "by_arm": _repeat_rows("experiment_group"),
            "by_city": _repeat_rows("city"),
            "by_city_arm": _repeat_rows("city, experiment_group"),
            "by_week": _repeat_rows("week_number"),
            "by_week_arm": _repeat_rows("week_number, experiment_group"),
        }

        # Order-frequency histograms (overall 10+ min=13; arm-level capped at 9+ min=19)
        freq_all = con.execute(
            """
            WITH cc AS (
                SELECT customer_id, COUNT(*) AS cnt
                FROM order_unit_economics WHERE is_post_launch AND is_night GROUP BY 1
            )
            SELECT CASE WHEN cnt >= 10 THEN '10+' ELSE CAST(cnt AS VARCHAR) END AS bucket,
                   CASE WHEN cnt >= 10 THEN 10 ELSE cnt END AS sort_key,
                   COUNT(*) AS customers
            FROM cc GROUP BY 1, 2 ORDER BY 2
            """
        ).df().to_dict(orient="records")

        freq_by_arm_raw = con.execute(
            """
            WITH cc AS (
                SELECT experiment_group, customer_id, COUNT(*) AS cnt
                FROM order_unit_economics WHERE is_post_launch AND is_night GROUP BY 1, 2
            )
            SELECT experiment_group,
                   CASE WHEN cnt >= 9 THEN '9+' ELSE CAST(cnt AS VARCHAR) END AS bucket,
                   CASE WHEN cnt >= 9 THEN 9 ELSE cnt END AS sort_key,
                   COUNT(*) AS customers
            FROM cc GROUP BY 1, 2, 3 ORDER BY 1, 3
            """
        ).df().to_dict(orient="records")

        # Validated reference tables
        break_even_analysis = con.execute("SELECT * FROM break_even_analysis").df().to_dict(orient="records")
        refund_sensitivity = con.execute("SELECT * FROM refund_sensitivity_analysis").df().to_dict(orient="records")
        city_profitability = con.execute("SELECT * FROM city_profitability").df().to_dict(orient="records")
        hourly_profitability = con.execute("SELECT * FROM hourly_profitability").df().to_dict(orient="records")
        weekly_profitability = con.execute("SELECT * FROM weekly_profitability").df().to_dict(orient="records")
        static_sensitivity = con.execute("SELECT * FROM static_sensitivity_scenarios").df().to_dict(orient="records")
        business_answers = con.execute(
            "SELECT * FROM business_questions_answers ORDER BY CAST(SUBSTR(question_id, 2) AS INTEGER)"
        ).df().to_dict(orient="records")

        # Simulator baseline row (exact unrounded aggregates)
        sim_night = con.execute(
            """
            SELECT COUNT(*) AS orders, SUM(gross_gmv) AS gross_gmv,
                   SUM(delivery_fee) AS delivery_fees, SUM(discount) AS discounts,
                   SUM(rider_cost) AS rider_costs, SUM(packaging_cost) AS packaging_costs,
                   SUM(refund_amount) AS refund_amount
            FROM order_unit_economics WHERE is_post_launch AND is_night
            """
        ).fetchone()
        sim_cal = con.execute(
            "SELECT COUNT(*) AS store_nights, SUM(fixed_store_night_cost_inr) AS fixed_total FROM night_store_calendar"
        ).fetchone()
        simulator_baseline = {
            "orders": int(sim_night[0]),
            "gross_gmv": float(sim_night[1]),
            "delivery_fees": float(sim_night[2]),
            "discounts": float(sim_night[3]),
            "rider_costs": float(sim_night[4]),
            "packaging_costs": float(sim_night[5]),
            "refund_amount": float(sim_night[6]),
            "store_nights": int(sim_cal[0]),
            "fixed_total": float(sim_cal[1]),
        }

        # Forecasting aggregate tables (no raw store-night backtest rows!)
        fc_store_demand = con.execute("SELECT * FROM forecast_store_demand ORDER BY horizon_days, store_id, night_date").df().to_dict(orient="records")
        fc_city_demand = con.execute("SELECT * FROM forecast_city_demand ORDER BY horizon_days, level, city, night_date").df().to_dict(orient="records")
        fc_model_comp = con.execute("SELECT * FROM forecast_model_comparison ORDER BY split, horizon_days, wape_pct ASC").df().to_dict(orient="records")
        fc_fin_outlook = con.execute("SELECT * FROM forecast_financial_outlook ORDER BY horizon_days, level, entity_id, refund_scenario").df().to_dict(orient="records")

        # Aggregated backtest metrics & daily series (exact match to store-night error stats)
        bt_raw = con.execute(
            "SELECT model_name, split, horizon_days, city, origin_date, night_date, y_true, y_pred FROM forecast_backtest_results"
        ).df()
        bt_metrics_overall: dict[str, dict[str, Any]] = {}
        bt_metrics_city: dict[str, dict[str, Any]] = {}
        bt_city_breakdowns: dict[str, list[dict[str, Any]]] = {}
        for (model_name, split, horizon), g in bt_raw.groupby(["model_name", "split", "horizon_days"], sort=True):
            key = f"{model_name}|{split}|{int(horizon)}"
            bt_metrics_overall[key] = _metric_block(g)
            city_list = []
            for city, cg in g.groupby("city", sort=True):
                blk = _metric_block(cg)
                bt_metrics_city[f"{key}|{city}"] = blk
                city_list.append({"city": str(city), **blk})
            bt_city_breakdowns[key] = city_list

        # City-origin-date summed backtest series (2,940 rows; allows exact daily chart for any city or overall)
        bt_series_city = con.execute(
            """
            SELECT model_name, split, horizon_days, city, origin_date, night_date,
                   SUM(y_true) AS y_true_sum,
                   SUM(y_pred) AS y_pred_sum
            FROM forecast_backtest_results
            GROUP BY 1, 2, 3, 4, 5, 6
            ORDER BY 1, 2, 3, 4, 5, 6
            """
        ).df().to_dict(orient="records")

    finally:
        con.close()

    # ── Privacy & Minimum-Cell Assertions ────────────────────────────────────────
    min_cells = {
        "daily_city_band_arm": _check_min_count("daily_city_band_arm", daily_city_band_arm, "orders"),
        "week_hour_arm": _check_min_count("week_hour_arm", week_hour_arm, "orders"),
        "post_city_hour_arm": _check_min_count("post_city_hour_arm", post_city_hour_arm, "orders"),
        "post_city_store_band_arm": _check_min_count("post_city_store_band_arm", post_city_store_band_arm, "orders"),
        "store_night_profitability": _check_min_count("store_night_profitability", store_night_prof, "delivered_orders"),
        "repeat_by_city_arm": _check_min_count("repeat_by_city_arm", repeat_slices["by_city_arm"], "unique_customers"),
        "repeat_by_week_arm": _check_min_count("repeat_by_week_arm", repeat_slices["by_week_arm"], "unique_customers"),
        "freq_all": _check_min_count("freq_all", freq_all, "customers"),
        "freq_by_arm": _check_min_count("freq_by_arm", freq_by_arm_raw, "customers"),
    }

    snapshot = _sanitize({
        "meta": {
            "schema_version": SCHEMA_VERSION,
            "data_mode": "aggregate_snapshot",
            "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "source_warehouse": "nightowl.duckdb (local read-only aggregation; DB itself NOT included)",
            "privacy_policy": f"All order/customer/rider identifiers excluded. Every retained order/customer aggregate cell verified >= {MIN_CELL_THRESHOLD}.",
            "min_cell_counts": min_cells,
            "excluded_tables": EXCLUDED_TABLES,
            "min_date": str(min_dt)[:10],
            "max_date": str(max_dt)[:10],
            "post_launch_start": "2026-09-28",
            "cities": sorted({str(s["city"]) for s in stores}),
            "stores": stores,
            "weeks": weeks,
            "cost_rider_by_hour": cost_rider,
            "cost_sheet_params": cost_sheet_rows,
            "known_limitations": [
                "Individual order-level, customer-level, and rider-level records are not present.",
                "Arbitrary custom date-range or multi-city distinct-customer repeat rates are unavailable (distinct counts are never summed across slices).",
                "Hourly profitability filters by exact custom date ranges fall back to week-level or post-launch aggregate cubes where cell privacy holds.",
                "Single-arm (control / free_delivery) store-night heatmaps are unavailable because store-night x arm cells contain as few as 1 order.",
                "No written dataset redistribution clause exists in data/raw/README.md; aggregate publication status should be confirmed with organizers.",
            ],
        },
        "cubes": {
            "daily_city_band_arm": daily_city_band_arm,
            "week_hour_arm": week_hour_arm,
            "post_city_hour_arm": post_city_hour_arm,
            "post_city_store_band_arm": post_city_store_band_arm,
        },
        "tables": {
            "store_night_profitability": store_night_prof,
            "break_even_analysis": break_even_analysis,
            "refund_sensitivity_analysis": refund_sensitivity,
            "city_profitability": city_profitability,
            "hourly_profitability": hourly_profitability,
            "weekly_profitability": weekly_profitability,
            "static_sensitivity_scenarios": static_sensitivity,
            "business_questions_answers": business_answers,
        },
        "customer_aggregates": {
            "repeat_slices": repeat_slices,
            "order_frequency": {
                "all": freq_all,
                "by_arm": freq_by_arm_raw,
            },
        },
        "simulator_baseline": simulator_baseline,
        "forecast": {
            "store_demand": fc_store_demand,
            "city_demand": fc_city_demand,
            "model_comparison": fc_model_comp,
            "financial_outlook": fc_fin_outlook,
            "backtest_metrics_overall": bt_metrics_overall,
            "backtest_metrics_city": bt_metrics_city,
            "backtest_city_breakdowns": bt_city_breakdowns,
            "backtest_series_city": bt_series_city,
        },
    })

    _assert_no_forbidden_keys(snapshot)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    raw_bytes = json.dumps(snapshot, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    output_path.write_bytes(raw_bytes)
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    return {
        "output_path": str(output_path),
        "bytes": len(raw_bytes),
        "mb": round(len(raw_bytes) / (1024 * 1024), 3),
        "sha256": sha256,
        "min_cell_counts": min_cells,
    }


def main() -> None:
    info = build_snapshot()
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()

"""Read-only analytics service connecting FastAPI to DuckDB, simulator, and validated reports.

Guarantees:
- Read-only DuckDB connections only.
- Parameterized SQL queries (no string interpolation of user input).
- Safe JSON sanitizer turning NaN/Infinity/numpy scalars into valid JSON primitives.
- Reuses existing src.dashboard.simulator directly (zero duplicated financial logic).
"""

from __future__ import annotations

import json
import math
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from api.schemas.models import SimulatorRequest
from api.services.metrics_catalog import METRICS_BY_ID, METRICS_CATALOG
from src.dashboard.simulator import (
    REFUND_FACTORS,
    SimulatorInputs,
    build_presets,
    build_sensitivity_heatmap_df,
    compute_scenario,
    make_grid,
)


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"
RAW_DIR = ROOT_DIR / "data" / "raw"
REPORTS_DIR = ROOT_DIR / "reports"

VALID_CITIES = ("Bengaluru", "Mumbai", "Gurugram", "Hyderabad")


def sanitize_json(obj: Any) -> Any:
    """Recursively convert numpy/pandas values and non-finite floats to safe JSON."""
    if obj is None:
        return None
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (int,)):
        return obj
    if isinstance(obj, (float, np.floating)):
        f = float(obj)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    if isinstance(obj, (date, pd.Timestamp)):
        return obj.isoformat()[:10]
    if isinstance(obj, dict):
        return {str(k): sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_json(x) for x in obj]
    try:
        if pd.isna(obj):
            return None
    except (TypeError, ValueError):
        pass
    return str(obj)


def _connect_ro() -> duckdb.DuckDBPyConnection:
    if not DUCKDB_PATH.exists():
        raise FileNotFoundError(f"DuckDB warehouse missing at {DUCKDB_PATH}")
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    con.execute("SET TimeZone = 'Asia/Kolkata';")
    return con


@lru_cache(maxsize=8)
def _load_json(filename: str) -> dict[str, Any]:
    return json.loads((REPORTS_DIR / filename).read_text(encoding="utf-8"))


@lru_cache(maxsize=16)
def _load_csv_records(filename: str) -> list[dict[str, Any]]:
    df = pd.read_csv(REPORTS_DIR / filename)
    return sanitize_json(df.to_dict(orient="records"))


@lru_cache(maxsize=1)
def _load_cost_sheet() -> dict[str, Any]:
    path = RAW_DIR / "cost_sheet.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    # Fallback to documented non-sensitive formula constants when data/raw/ is excluded (e.g. container deploy)
    return {
        "gross_margin_on_goods": 0.22,
        "packaging_cost_per_order": 7.0,
        "night_store_cost_per_store_per_night_inr": 2300.0,
    }


from api.services import aggregate_store


def _use_aggregate() -> bool:
    return aggregate_store.active_data_mode() == "aggregate_snapshot"


def get_health() -> dict[str, Any]:
    exists = DUCKDB_PATH.exists()
    snap_exists = aggregate_store.resolve_snapshot_path() is not None
    mode = aggregate_store.active_data_mode()
    cleaning = _load_json("cleaning_summary.json") if (REPORTS_DIR / "cleaning_summary.json").exists() else {}
    obs = cleaning.get("observation_window", {})
    if mode == "duckdb":
        status = "ok"
        data_mode = "historical_snapshot"
        disclosures: list[str] = []
    elif mode == "aggregate_snapshot":
        status = "ok"
        data_mode = "aggregate_snapshot"
        disclosures = list(aggregate_store.AGGREGATE_DISCLOSURES)
    else:
        status = "degraded"
        data_mode = "unavailable"
        disclosures = ["Neither nightowl.duckdb nor aggregate_snapshot.json is available. Data pages will return errors until an authorized data source is mounted."]
    return sanitize_json({
        "status": status,
        "duckdb_exists": exists,
        "duckdb_read_only": True,
        "analysis_period_start": str(obs.get("start_ist", "2026-08-03"))[:10],
        "analysis_period_end": "2026-11-22",
        "raw_files_verified": bool(cleaning.get("raw_files_unchanged", False)),
        "data_mode": data_mode,
        "aggregate_snapshot_exists": snap_exists,
        "duckdb_active": mode == "duckdb",
        "disclosures": disclosures,
    })


def get_filters() -> dict[str, Any]:
    if _use_aggregate():
        return aggregate_store.get_filters()
    with _connect_ro() as con:
        min_dt, max_dt = con.execute(
            "SELECT MIN(order_date), MAX(order_date) FROM orders_delivered_clean"
        ).fetchone()
        stores = con.execute(
            "SELECT store_id, city, night_enabled FROM stores_clean ORDER BY city, store_id"
        ).df()
        weeks_df = con.execute(
            """
            SELECT week_number, launch_period,
                   MIN(order_date) AS start_date,
                   MAX(order_date) AS end_date
            FROM order_unit_economics
            GROUP BY week_number, launch_period
            ORDER BY week_number
            """
        ).df()
    weeks = [
        {
            "week_number": int(r["week_number"]),
            "launch_period": str(r["launch_period"]),
            "start_date": str(r["start_date"])[:10],
            "end_date": str(r["end_date"])[:10],
            "label": (
                f"Wk {int(r['week_number'])} "
                f"({pd.Timestamp(r['start_date']).strftime('%d %b')}–{pd.Timestamp(r['end_date']).strftime('%d %b')}) "
                f"· {'Post' if r['launch_period'] == 'post_launch' else 'Pre'}"
            ),
        }
        for _, r in weeks_df.iterrows()
    ]
    return sanitize_json({
        "min_date": min_dt,
        "max_date": max_dt,
        "post_launch_start": "2026-09-28",
        "cities": sorted(stores["city"].unique().tolist()),
        "stores": stores.to_dict(orient="records"),
        "weeks": weeks,
        "experiment_groups": [
            {"id": "all", "label": "All Arms"},
            {"id": "control", "label": "Control (INR 25 night fee)"},
            {"id": "free_delivery", "label": "Free Delivery (INR 0 night fee)"},
        ],
        "refund_scenarios": [
            {"id": "A", "label": "Scenario A — Official pre-refund formula"},
            {"id": "B", "label": "Scenario B — Margin reversal (−22% refund GMV)"},
            {"id": "C", "label": "Scenario C — Full refund-loss stress (−100% refund GMV)"},
        ],
    })


_PRO_RATA_NOTE = (
    "Single-arm filter active: store-nights are shared across both experiment arms. "
    "Fixed night store costs reflect order-level pro-rata allocated_store_cost (sums exactly to INR 20,60,800 across both arms). "
    "Store-night density, break-even density, and profitable-night % are marked unavailable because they are not attributable to a single randomized customer arm."
)


def _build_where_orders(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    band: str = "all",
    experiment_group: str = "all",
) -> tuple[str, list[Any]]:
    clauses = ["order_date >= ?", "order_date <= ?"]
    params: list[Any] = [start_date, end_date]
    if cities:
        placeholders = ",".join(["?"] * len(cities))
        clauses.append(f"city IN ({placeholders})")
        params.extend(cities)
    if stores:
        placeholders = ",".join(["?"] * len(stores))
        clauses.append(f"store_id IN ({placeholders})")
        params.extend(stores)
    if band in ("night", "day"):
        clauses.append("day_night_band = ?")
        params.append(band)
    if experiment_group in ("control", "free_delivery"):
        clauses.append("experiment_group = ?")
        params.append(experiment_group)
    return " AND ".join(clauses), params


def _build_where_calendar(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    band: str = "all",
) -> tuple[str, list[Any]]:
    if band == "day":
        return "1 = 0", []
    clauses = ["night_date >= ?", "night_date <= ?"]
    params: list[Any] = [start_date, end_date]
    if cities:
        placeholders = ",".join(["?"] * len(cities))
        clauses.append(f"city IN ({placeholders})")
        params.extend(cities)
    if stores:
        placeholders = ",".join(["?"] * len(stores))
        clauses.append(f"store_id IN ({placeholders})")
        params.extend(stores)
    return " AND ".join(clauses), params


def _summarize_slice_sql(
    con: duckdb.DuckDBPyConnection,
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    band: str,
    scenario: str,
    experiment_group: str = "all",
) -> dict[str, Any]:
    rf = REFUND_FACTORS[scenario]
    w_ord, p_ord = _build_where_orders(start_date, end_date, cities, stores, band, experiment_group)
    w_cal, p_cal = _build_where_calendar(start_date, end_date, cities, stores, band)

    ord_row = con.execute(
        f"""
        SELECT
            COUNT(*) AS orders,
            COALESCE(SUM(gross_gmv), 0.0) AS gross_gmv,
            COALESCE(SUM(refund_amount), 0.0) AS refund_amount,
            COALESCE(SUM(discount), 0.0) AS discounts,
            COALESCE(SUM(delivery_fee), 0.0) AS delivery_fees,
            COALESCE(SUM(net_revenue_scenario_a), 0.0) AS net_revenue_a,
            COALESCE(SUM(rider_cost), 0.0) AS rider_costs,
            COALESCE(SUM(packaging_cost), 0.0) AS packaging_costs,
            COALESCE(SUM(variable_cost), 0.0) AS variable_costs,
            COALESCE(SUM(CASE WHEN has_refund THEN 1 ELSE 0 END), 0) AS refunded_orders,
            COALESCE(SUM(CASE WHEN delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL AND delivered_minutes <= promised_minutes THEN 1 ELSE 0 END), 0) AS on_time_orders,
            COALESCE(SUM(CASE WHEN delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL THEN 1 ELSE 0 END), 0) AS sla_valid_orders,
            AVG(delivered_minutes) AS avg_delivered_minutes,
            AVG(promised_minutes) AS avg_promised_minutes,
            COALESCE(SUM(allocated_store_cost), 0.0) AS pro_rata_store_costs
        FROM order_unit_economics
        WHERE {w_ord}
        """,
        p_ord,
    ).fetchone()

    cal_row = con.execute(
        f"""
        SELECT
            COUNT(*) AS store_nights,
            COALESCE(SUM(CASE WHEN has_zero_orders THEN 1 ELSE 0 END), 0) AS zero_order_nights,
            COALESCE(SUM(fixed_store_night_cost_inr), 0.0) AS fixed_store_costs
        FROM night_store_calendar
        WHERE {w_cal}
        """,
        p_cal,
    ).fetchone()

    orders = int(ord_row[0])
    gross_gmv = float(ord_row[1])
    refund_amount = float(ord_row[2])
    discounts = float(ord_row[3])
    delivery_fees = float(ord_row[4])
    net_revenue_a = float(ord_row[5])
    rider_costs = float(ord_row[6])
    packaging_costs = float(ord_row[7])
    variable_costs = float(ord_row[8])
    refunded_orders = int(ord_row[9])
    on_time_orders = int(ord_row[10])
    sla_valid_orders = int(ord_row[11])
    avg_delivered_minutes = float(ord_row[12]) if ord_row[12] is not None else None
    avg_promised_minutes = float(ord_row[13]) if ord_row[13] is not None else None
    pro_rata_store_costs = float(ord_row[14])

    is_single_arm = experiment_group in ("control", "free_delivery")
    store_nights = int(cal_row[0])
    zero_order_nights = 0 if is_single_arm else int(cal_row[1])
    fixed_store_costs = pro_rata_store_costs if is_single_arm else float(cal_row[2])

    refund_deduction = rf * refund_amount
    net_revenue = net_revenue_a - refund_deduction
    cm_before = net_revenue - variable_costs
    cm_after = cm_before - fixed_store_costs

    return {
        "orders": orders,
        "store_nights": store_nights,
        "zero_order_nights": zero_order_nights,
        "gross_gmv": gross_gmv,
        "refund_amount": refund_amount,
        "net_gmv": gross_gmv - refund_amount,
        "discounts": discounts,
        "delivery_fees": delivery_fees,
        "net_revenue_a": net_revenue_a,
        "refund_deduction": refund_deduction,
        "net_revenue": net_revenue,
        "rider_costs": rider_costs,
        "packaging_costs": packaging_costs,
        "variable_costs": variable_costs,
        "fixed_store_costs": fixed_store_costs,
        "cm_before_store": cm_before,
        "cm_after_store": cm_after,
        "aov_gross_gmv": (gross_gmv / orders) if orders > 0 else None,
        "cm_before_per_order": (cm_before / orders) if orders > 0 else None,
        "cm_after_per_order": (cm_after / orders) if orders > 0 else None,
        "cm_pct_net_rev": (cm_after / net_revenue * 100.0) if net_revenue != 0.0 else None,
        "orders_per_store_night": None if is_single_arm else ((orders / store_nights) if store_nights > 0 else None),
        "refund_rate_pct": (refund_amount / gross_gmv * 100.0) if gross_gmv > 0 else None,
        "refund_incidence_pct": (refunded_orders / orders * 100.0) if orders > 0 else None,
        "on_time_pct": (on_time_orders / sla_valid_orders * 100.0) if sla_valid_orders > 0 else None,
        "avg_delivered_minutes": avg_delivered_minutes,
        "avg_promised_minutes": avg_promised_minutes,
        "fixed_cost_basis": "pro_rata_shared_store_night" if is_single_arm else "full_store_night_calendar",
    }


def get_overview(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    scenario: str,
    experiment_group: str = "all",
) -> dict[str, Any]:
    if _use_aggregate():
        return aggregate_store.get_overview(start_date, end_date, cities, scenario, experiment_group)
    is_single_arm = experiment_group in ("control", "free_delivery")
    with _connect_ro() as con:
        all_sum = _summarize_slice_sql(con, start_date, end_date, cities, None, "all", scenario, experiment_group)
        night_sum = _summarize_slice_sql(con, start_date, end_date, cities, None, "night", scenario, experiment_group)
        day_sum = _summarize_slice_sql(con, start_date, end_date, cities, None, "day", scenario, experiment_group)

        # Full 16-week delivered count for selected cities & experiment arm
        c_clauses: list[str] = []
        c_params: list[Any] = []
        if cities:
            c_clauses.append("city IN (" + ",".join(["?"] * len(cities)) + ")")
            c_params.extend(cities)
        if is_single_arm:
            c_clauses.append("experiment_group = ?")
            c_params.append(experiment_group)
        c_clause = " AND ".join(c_clauses) if c_clauses else "1=1"
        delivered_16wk = int(
            con.execute(f"SELECT COUNT(*) FROM order_unit_economics WHERE {c_clause}", c_params).fetchone()[0]
        )

        # Night repeat rate inside selected scope
        w_n, p_n = _build_where_orders(start_date, end_date, cities, None, "night", experiment_group)
        rep_row = con.execute(
            f"""
            WITH cc AS (
                SELECT customer_id, COUNT(*) AS cnt FROM order_unit_economics WHERE {w_n} GROUP BY customer_id
            )
            SELECT COUNT(*), COALESCE(SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END), 0) FROM cc
            """,
            p_n,
        ).fetchone()
        night_cust_1plus, night_cust_2plus = int(rep_row[0]), int(rep_row[1])
        repeat_rate = (night_cust_2plus / night_cust_1plus * 100.0) if night_cust_1plus > 0 else None

        # Weekly demand trend across all 16 weeks (selected cities & arm)
        weekly = con.execute(
            f"""
            SELECT week_number, launch_period, day_night_band, COUNT(*) AS orders,
                   MIN(order_date) AS week_start, MAX(order_date) AS week_end
            FROM order_unit_economics
            WHERE {c_clause}
            GROUP BY 1,2,3 ORDER BY 1,3
            """,
            c_params,
        ).df().to_dict(orient="records")

        # City night profitability & net GMV inside selected scope
        city_list = cities if cities else list(VALID_CITIES)
        city_comparison = []
        for city in sorted(city_list):
            cn = _summarize_slice_sql(con, start_date, end_date, [city], None, "night", scenario, experiment_group)
            ca = _summarize_slice_sql(con, start_date, end_date, [city], None, "all", scenario, experiment_group)
            city_comparison.append({
                "city": city,
                "net_gmv_all": ca["net_gmv"],
                "night_orders": cn["orders"],
                "store_nights": cn["store_nights"],
                "orders_per_store_night": cn["orders_per_store_night"],
                "night_cm_after_store": cn["cm_after_store"],
                "night_cm_per_order": cn["cm_after_per_order"],
                "night_cm_before_per_order": cn["cm_before_per_order"],
            })

        # Break-even metrics (only attributable when all experiment arms included)
        be_cont = None
        be_round = None
        if (not is_single_arm) and night_sum["store_nights"] > 0 and night_sum["cm_before_per_order"] is not None and night_sum["cm_before_per_order"] > 0:
            fixed_per_sn = night_sum["fixed_store_costs"] / night_sum["store_nights"]
            be_cont = fixed_per_sn / night_sum["cm_before_per_order"]
            be_round = int(math.ceil(be_cont))

        night_share = (night_sum["orders"] / all_sum["orders"] * 100.0) if all_sum["orders"] > 0 else None

        # Check positive variable contribution % for selected night orders
        rf = REFUND_FACTORS[scenario]
        pos_var_row = con.execute(
            f"""
            SELECT COALESCE(SUM(CASE WHEN (net_revenue_scenario_a - ? * refund_amount - variable_cost) > 0 THEN 1 ELSE 0 END), 0),
                   COUNT(*)
            FROM order_unit_economics WHERE {w_n}
            """,
            [rf] + p_n,
        ).fetchone()
        pos_var_pct = (int(pos_var_row[0]) / int(pos_var_row[1]) * 100.0) if int(pos_var_row[1]) > 0 else None

    return sanitize_json({
        "meta": {
            "start_date": start_date,
            "end_date": end_date,
            "cities": city_list,
            "refund_scenario": scenario,
            "experiment_group": experiment_group,
            "fixed_cost_basis": "pro_rata_shared_store_night" if is_single_arm else "full_store_night_calendar",
            "fixed_cost_allocation_note": _PRO_RATA_NOTE if is_single_arm else None,
            "metric_basis": "contribution_margin_not_company_net_profit",
        },
        "kpis": {
            "delivered_orders_16wk": delivered_16wk,
            "selected_orders": all_sum["orders"],
            "post_launch_net_gmv": all_sum["net_gmv"],
            "post_launch_gross_gmv": all_sum["gross_gmv"],
            "post_launch_refunds": all_sum["refund_amount"],
            "night_orders": night_sum["orders"],
            "day_orders": day_sum["orders"],
            "night_order_share_pct": night_share,
            "night_cm_after_store": night_sum["cm_after_store"],
            "night_cm_before_store": night_sum["cm_before_store"],
            "night_cm_per_order": night_sum["cm_after_per_order"],
            "night_cm_before_per_order": night_sum["cm_before_per_order"],
            "night_positive_var_cm_pct": pos_var_pct,
            "night_fixed_store_costs": night_sum["fixed_store_costs"],
            "night_store_nights": night_sum["store_nights"],
            "night_zero_order_nights": night_sum["zero_order_nights"],
            "night_repeat_rate_pct": repeat_rate,
            "night_customers_1plus": night_cust_1plus,
            "night_customers_2plus": night_cust_2plus,
            "orders_per_store_night": night_sum["orders_per_store_night"],
            "break_even_orders_continuous": be_cont,
            "break_even_orders_rounded": be_round,
            "day_cm_after_store": day_sum["cm_after_store"],
            "day_cm_per_order": day_sum["cm_after_per_order"],
        },
        "night_waterfall": [
            {"label": "Net Revenue (Pre-Ref)", "value": night_sum["net_revenue_a"], "type": "start"},
            {"label": "Refund Adj.", "value": -night_sum["refund_deduction"], "type": "delta"},
            {"label": "Rider Costs", "value": -night_sum["rider_costs"], "type": "delta"},
            {"label": "Packaging Costs", "value": -night_sum["packaging_costs"], "type": "delta"},
            {"label": "CM Before Fixed", "value": night_sum["cm_before_store"], "type": "subtotal"},
            {"label": "Fixed Store Costs", "value": -night_sum["fixed_store_costs"], "type": "delta"},
            {"label": "CM After Fixed", "value": night_sum["cm_after_store"], "type": "total"},
        ],
        "weekly_trend": weekly,
        "city_comparison": city_comparison,
    })


def get_financials(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    band: str,
    scenario: str,
    experiment_group: str = "all",
) -> dict[str, Any]:
    if _use_aggregate():
        return aggregate_store.get_financials(start_date, end_date, cities, stores, band, scenario, experiment_group)
    is_single_arm = experiment_group in ("control", "free_delivery")
    with _connect_ro() as con:
        selected = _summarize_slice_sql(con, start_date, end_date, cities, stores, band, scenario, experiment_group)
        night = _summarize_slice_sql(con, start_date, end_date, cities, stores, "night", scenario, experiment_group)
        day = _summarize_slice_sql(con, start_date, end_date, cities, stores, "day", scenario, experiment_group)

        # Hourly breakdown inside selected scope
        rf = REFUND_FACTORS[scenario]
        w_ord, p_ord = _build_where_orders(start_date, end_date, cities, stores, band, experiment_group)
        hourly = con.execute(
            f"""
            WITH h AS (SELECT hour, rider_cost_per_order, is_night_hour FROM cost_rider_by_hour_clean),
            a AS (
                SELECT order_hour, COUNT(*) AS orders, SUM(gross_gmv) AS gross_gmv,
                       SUM(net_revenue_scenario_a) - ? * SUM(refund_amount) AS net_revenue,
                       SUM(rider_cost) AS rider_costs, SUM(packaging_cost) AS packaging_costs,
                       SUM(allocated_store_cost) AS allocated_store_costs,
                       SUM(net_revenue_scenario_a - ? * refund_amount - variable_cost - allocated_store_cost) AS cm_after_store
                FROM order_unit_economics
                WHERE {w_ord}
                GROUP BY order_hour
            )
            SELECT h.hour AS order_hour,
                   CASE WHEN h.is_night_hour THEN 'night' ELSE 'day' END AS day_night_band,
                   h.rider_cost_per_order,
                   COALESCE(a.orders, 0) AS orders,
                   COALESCE(a.gross_gmv, 0.0) AS gross_gmv,
                   COALESCE(a.net_revenue, 0.0) AS net_revenue,
                   COALESCE(a.rider_costs, 0.0) AS rider_costs,
                   COALESCE(a.packaging_costs, 0.0) AS packaging_costs,
                   COALESCE(a.allocated_store_costs, 0.0) AS allocated_store_costs,
                   COALESCE(a.cm_after_store, 0.0) AS cm_after_store,
                   CASE WHEN COALESCE(a.orders, 0) > 0 THEN a.cm_after_store / a.orders ELSE NULL END AS cm_per_order
            FROM h LEFT JOIN a ON h.hour = a.order_hour
            ORDER BY h.hour
            """,
            [rf, rf] + p_ord,
        ).df().to_dict(orient="records")

        refund_sens = con.execute("SELECT * FROM refund_sensitivity_analysis").df().to_dict(orient="records")
        be_table = con.execute("SELECT * FROM break_even_analysis").df().to_dict(orient="records")

    return sanitize_json({
        "meta": {
            "start_date": start_date, "end_date": end_date,
            "cities": cities or list(VALID_CITIES), "stores": stores or [],
            "day_night_band": band, "refund_scenario": scenario,
            "experiment_group": experiment_group,
            "fixed_cost_basis": "pro_rata_shared_store_night" if is_single_arm else "full_store_night_calendar",
            "fixed_cost_allocation_note": _PRO_RATA_NOTE if is_single_arm else None,
        },
        "selected": selected,
        "night": night,
        "day": day,
        "hourly": hourly,
        "refund_sensitivity": refund_sens,
        "break_even": be_table,
    })


def get_markets(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    scenario: str,
    experiment_group: str = "all",
) -> dict[str, Any]:
    if _use_aggregate():
        return aggregate_store.get_markets(start_date, end_date, cities, stores, scenario, experiment_group)
    is_single_arm = experiment_group in ("control", "free_delivery")
    if is_single_arm:
        rf = REFUND_FACTORS[scenario]
        w_n, p_n = _build_where_orders(start_date, end_date, cities, stores, "night", experiment_group)
        with _connect_ro() as con:
            snp_df = con.execute(
                f"""
                SELECT store_id, city, order_date AS night_date,
                       COUNT(*) AS delivered_orders,
                       FALSE AS has_zero_orders,
                       SUM(gross_gmv) AS gross_gmv,
                       SUM(gross_gmv - refund_amount) AS net_gmv,
                       SUM(refund_amount) AS refund_amount,
                       SUM(net_revenue_scenario_a) AS net_revenue_a,
                       SUM(variable_cost) AS variable_costs,
                       SUM(allocated_store_cost) AS fixed_store_cost,
                       SUM(net_revenue_scenario_a - ? * refund_amount - variable_cost) AS contribution_before_store_a,
                       SUM(net_revenue_scenario_a - ? * refund_amount - variable_cost - allocated_store_cost) AS cm_after_store,
                       NULL::BOOLEAN AS is_profitable
                FROM order_unit_economics
                WHERE {w_n}
                GROUP BY store_id, city, order_date
                ORDER BY order_date, store_id
                """,
                [rf, rf] + p_n,
            ).df()
        if snp_df.empty:
            return sanitize_json({
                "meta": {
                    "start_date": start_date, "end_date": end_date, "refund_scenario": scenario,
                    "experiment_group": experiment_group, "fixed_cost_basis": "pro_rata_shared_store_night",
                    "fixed_cost_allocation_note": _PRO_RATA_NOTE,
                },
                "cities": [], "stores": [], "heatmap": [], "store_nights": [],
            })
        city_agg = snp_df.groupby("city", as_index=False).agg(
            store_nights=("night_date", "count"),
            zero_order_nights=("has_zero_orders", "sum"),
            orders=("delivered_orders", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            refund_amount=("refund_amount", "sum"),
            cm_before_a=("contribution_before_store_a", "sum"),
            fixed_cost=("fixed_store_cost", "sum"),
            cm_after=("cm_after_store", "sum"),
        )
        city_agg["profitable_nights"] = 0
        city_agg["orders_per_store_night"] = None
        city_agg["cm_per_order"] = np.where(city_agg["orders"] > 0, city_agg["cm_after"] / city_agg["orders"], np.nan)
        city_agg["profitable_nights_pct"] = None
        city_agg["break_even_orders_continuous"] = None
        city_agg["break_even_orders_per_store_night"] = None

        store_agg = snp_df.groupby(["store_id", "city"], as_index=False).agg(
            store_nights=("night_date", "count"),
            zero_order_nights=("has_zero_orders", "sum"),
            orders=("delivered_orders", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            refund_amount=("refund_amount", "sum"),
            cm_before_a=("contribution_before_store_a", "sum"),
            fixed_cost=("fixed_store_cost", "sum"),
            cm_after=("cm_after_store", "sum"),
        )
        store_agg["profitable_nights"] = 0
        store_agg["orders_per_store_night"] = None
        store_agg["cm_per_order"] = np.where(store_agg["orders"] > 0, store_agg["cm_after"] / store_agg["orders"], np.nan)
        store_agg["profitable_nights_pct"] = None
        store_agg["break_even_orders_continuous"] = None
        store_agg["break_even_orders_per_store_night"] = None
        store_agg["break_even_avg_basket_value_inr"] = None
        store_agg = store_agg.sort_values("cm_per_order", ascending=False)
        return sanitize_json({
            "meta": {
                "start_date": start_date, "end_date": end_date, "refund_scenario": scenario,
                "experiment_group": experiment_group, "fixed_cost_basis": "pro_rata_shared_store_night",
                "fixed_cost_allocation_note": _PRO_RATA_NOTE,
            },
            "cities": city_agg.to_dict(orient="records"),
            "stores": store_agg.to_dict(orient="records"),
            "store_nights": snp_df.to_dict(orient="records"),
        })

    cm_col = {"A": "contribution_after_store_a", "B": "contribution_after_store_b", "C": "contribution_after_store_c"}[scenario]
    prof_col = {"A": "is_profitable_after_store_a", "B": "is_profitable_after_store_b", "C": "is_profitable_after_store_c"}[scenario]
    clauses = ["night_date >= ?", "night_date <= ?"]
    params: list[Any] = [start_date, end_date]
    if cities:
        clauses.append(f"city IN ({','.join(['?'] * len(cities))})")
        params.extend(cities)
    if stores:
        clauses.append(f"store_id IN ({','.join(['?'] * len(stores))})")
        params.extend(stores)
    where_sql = " AND ".join(clauses)

    with _connect_ro() as con:
        snp_df = con.execute(
            f"""
            SELECT store_id, city, night_date, delivered_orders, has_zero_orders,
                   gross_gmv, net_gmv, refund_amount, net_revenue_a, variable_costs,
                   fixed_store_cost, contribution_before_store_a,
                   {cm_col} AS cm_after_store,
                   {prof_col} AS is_profitable
            FROM store_night_profitability
            WHERE {where_sql}
            ORDER BY night_date, store_id
            """,
            params,
        ).df()
        be_df = con.execute(
            "SELECT entity_id, level_type, break_even_orders_continuous, break_even_orders_per_store_night, break_even_avg_basket_value_inr FROM break_even_analysis"
        ).df()

    if snp_df.empty:
        return sanitize_json({"cities": [], "stores": [], "heatmap": [], "store_nights": []})

    city_agg = snp_df.groupby("city", as_index=False).agg(
        store_nights=("night_date", "count"),
        zero_order_nights=("has_zero_orders", "sum"),
        orders=("delivered_orders", "sum"),
        gross_gmv=("gross_gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        refund_amount=("refund_amount", "sum"),
        cm_before_a=("contribution_before_store_a", "sum"),
        fixed_cost=("fixed_store_cost", "sum"),
        cm_after=("cm_after_store", "sum"),
        profitable_nights=("is_profitable", "sum"),
    )
    city_agg["orders_per_store_night"] = city_agg["orders"] / city_agg["store_nights"]
    city_agg["cm_per_order"] = np.where(city_agg["orders"] > 0, city_agg["cm_after"] / city_agg["orders"], np.nan)
    city_agg["profitable_nights_pct"] = city_agg["profitable_nights"] / city_agg["store_nights"] * 100.0
    be_city = be_df.loc[be_df["level_type"] == "CITY"].rename(columns={"entity_id": "city"})
    city_agg = city_agg.merge(be_city[["city", "break_even_orders_continuous", "break_even_orders_per_store_night"]], on="city", how="left")

    store_agg = snp_df.groupby(["store_id", "city"], as_index=False).agg(
        store_nights=("night_date", "count"),
        zero_order_nights=("has_zero_orders", "sum"),
        orders=("delivered_orders", "sum"),
        gross_gmv=("gross_gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        refund_amount=("refund_amount", "sum"),
        cm_before_a=("contribution_before_store_a", "sum"),
        fixed_cost=("fixed_store_cost", "sum"),
        cm_after=("cm_after_store", "sum"),
        profitable_nights=("is_profitable", "sum"),
    )
    store_agg["orders_per_store_night"] = store_agg["orders"] / store_agg["store_nights"]
    store_agg["cm_per_order"] = np.where(store_agg["orders"] > 0, store_agg["cm_after"] / store_agg["orders"], np.nan)
    store_agg["profitable_nights_pct"] = store_agg["profitable_nights"] / store_agg["store_nights"] * 100.0
    be_store = be_df.loc[be_df["level_type"] == "STORE"].rename(columns={"entity_id": "store_id"})
    store_agg = store_agg.merge(be_store[["store_id", "break_even_orders_continuous", "break_even_orders_per_store_night", "break_even_avg_basket_value_inr"]], on="store_id", how="left")
    store_agg = store_agg.sort_values("cm_per_order", ascending=False)

    return sanitize_json({
        "meta": {"start_date": start_date, "end_date": end_date, "refund_scenario": scenario},
        "cities": city_agg.to_dict(orient="records"),
        "stores": store_agg.to_dict(orient="records"),
        "store_nights": snp_df.to_dict(orient="records"),
    })


def get_operations(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    experiment_group: str = "all",
) -> dict[str, Any]:
    if _use_aggregate():
        return aggregate_store.get_operations(start_date, end_date, cities, stores, experiment_group)
    is_single_arm = experiment_group in ("control", "free_delivery")
    w_ord, p_ord = _build_where_orders(start_date, end_date, cities, stores, "all", experiment_group)
    with _connect_ro() as con:
        night_sum = _summarize_slice_sql(con, start_date, end_date, cities, stores, "night", "A", experiment_group)
        day_sum = _summarize_slice_sql(con, start_date, end_date, cities, stores, "day", "A", experiment_group)

        w_n, p_n = _build_where_orders(start_date, end_date, cities, stores, "night", experiment_group)
        freq_df = con.execute(
            f"""
            WITH cc AS (SELECT customer_id, COUNT(*) AS cnt FROM order_unit_economics WHERE {w_n} GROUP BY 1)
            SELECT CASE WHEN cnt >= 10 THEN '10+' ELSE CAST(cnt AS VARCHAR) END AS bucket,
                   CASE WHEN cnt >= 10 THEN 10 ELSE cnt END AS sort_key,
                   COUNT(*) AS customers
            FROM cc GROUP BY 1,2 ORDER BY 2
            """,
            p_n,
        ).df()
        rep_row = con.execute(
            f"""
            WITH cc AS (SELECT customer_id, COUNT(*) AS cnt FROM order_unit_economics WHERE {w_n} GROUP BY 1)
            SELECT COUNT(*), COALESCE(SUM(CASE WHEN cnt = 1 THEN 1 ELSE 0 END), 0),
                   COALESCE(SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END), 0)
            FROM cc
            """,
            p_n,
        ).fetchone()
        hourly = con.execute(
            f"""
            SELECT order_hour, day_night_band, COUNT(*) AS orders,
                   AVG(delivered_minutes) AS avg_delivered_minutes,
                   AVG(promised_minutes) AS avg_promised_minutes
            FROM order_unit_economics
            WHERE {w_ord}
            GROUP BY 1,2 ORDER BY 1
            """,
            p_ord,
        ).df().to_dict(orient="records")
        city_ops = con.execute(
            f"""
            SELECT city, day_night_band, COUNT(*) AS orders,
                   AVG(promised_minutes) AS avg_promised_minutes,
                   AVG(delivered_minutes) AS avg_delivered_minutes,
                   AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END) * 100.0 AS on_time_pct,
                   (SUM(refund_amount) / NULLIF(SUM(gross_gmv), 0)) * 100.0 AS refund_gmv_pct,
                   AVG(CASE WHEN has_refund THEN 1.0 ELSE 0.0 END) * 100.0 AS refund_incidence_pct
            FROM order_unit_economics
            WHERE {w_ord}
            GROUP BY 1,2 ORDER BY 1,2
            """,
            p_ord,
        ).df().to_dict(orient="records")

    uniq_c, onetime_c, repeat_c = int(rep_row[0]), int(rep_row[1]), int(rep_row[2])
    return sanitize_json({
        "meta": {"start_date": start_date, "end_date": end_date},
        "customer_summary": {
            "unique_night_customers": uniq_c,
            "one_time_customers": onetime_c,
            "repeat_customers": repeat_c,
            "repeat_rate_pct": (repeat_c / uniq_c * 100.0) if uniq_c > 0 else None,
        },
        "night_ops": night_sum,
        "day_ops": day_sum,
        "order_frequency": freq_df.to_dict(orient="records"),
        "hourly_demand": hourly,
        "city_ops": city_ops,
    })


def get_experiment() -> dict[str, Any]:
    """Return fixed validated 42,000-customer ITT experiment artifacts."""
    exp_sum = _load_json("experiment_summary.json")
    return sanitize_json({
        "scope_fixed": True,
        "population": exp_sum["population"],
        "random_seed": exp_sum["random_seed"],
        "bootstrap_iters": exp_sum["bootstrap_iters"],
        "alpha": exp_sum["alpha"],
        "unit_economics_per_incremental_order": exp_sum["unit_economics_per_incremental_order"],
        "cuped": exp_sum["cuped_pre_treatment_checks"],
        "city_interaction_tests": exp_sum["city_interaction_tests"],
        "hypothesis_tests": _load_csv_records("experiment_hypothesis_tests.csv"),
        "integrity_checks": _load_csv_records("experiment_integrity_checks.csv"),
        "city_analysis": _load_csv_records("experiment_city_analysis.csv"),
        "incremental_economics": _load_csv_records("experiment_incremental_economics.csv"),
    })


def get_simulator_baseline() -> dict[str, Any]:
    cost_sheet = _load_cost_sheet()
    if _use_aggregate():
        return aggregate_store.get_simulator_baseline(cost_sheet)
    with _connect_ro() as con:
        night_row = con.execute(
            """
            SELECT COUNT(*), SUM(gross_gmv), SUM(delivery_fee), SUM(discount),
                   SUM(rider_cost), SUM(packaging_cost), SUM(refund_amount)
            FROM order_unit_economics WHERE is_post_launch AND is_night
            """
        ).fetchone()
        cal_row = con.execute(
            "SELECT COUNT(*), SUM(fixed_store_night_cost_inr) FROM night_store_calendar"
        ).fetchone()
    n_ord, gmv, fees, disc, rider, pkg, ref = [float(x) for x in night_row]
    n_sn, fixed_tot = int(cal_row[0]), float(cal_row[1])
    base_in = SimulatorInputs(
        orders_per_store_night=n_ord / n_sn,
        avg_basket_gmv=gmv / n_ord,
        avg_delivery_fee=fees / n_ord,
        avg_discount_per_order=disc / n_ord,
        rider_cost_per_order=rider / n_ord,
        packaging_cost_per_order=pkg / n_ord,
        fixed_cost_per_store_night=fixed_tot / n_sn,
        operating_store_nights=n_sn,
        refund_rate_pct=(ref / gmv) * 100.0,
        refund_scenario="A",
        gross_margin_rate=float(cost_sheet["gross_margin_on_goods"]),
    )
    presets = {name: inp.__dict__ for name, inp in build_presets(base_in).items()}
    return sanitize_json({
        "baseline_inputs": base_in.__dict__,
        "baseline_result": compute_scenario(base_in),
        "presets": presets,
    })


def run_simulation(req: SimulatorRequest) -> dict[str, Any]:
    inp = SimulatorInputs(**req.model_dump())
    result = compute_scenario(inp)
    base_payload = get_simulator_baseline()
    base_res = base_payload["baseline_result"]

    o_grid = make_grid(max(req.orders_per_store_night, 30.0), step=8.0, count_each_side=3, min_val=10.0)
    b_grid = make_grid(max(req.avg_basket_gmv, 450.0), step=50.0, count_each_side=3, min_val=200.0)
    hm_df = build_sensitivity_heatmap_df(inp, o_grid, b_grid)

    return sanitize_json({
        "inputs": req.model_dump(),
        "result": result,
        "delta_vs_baseline": {
            "cm_after_store": result["cm_after_store"] - base_res["cm_after_store"],
            "cm_before_store": result["cm_before_store"] - base_res["cm_before_store"],
            "net_revenue": result["net_revenue"] - base_res["net_revenue"],
            "total_orders": result["total_orders"] - base_res["total_orders"],
        },
        "heatmap": {
            "orders_axis": [float(x) for x in hm_df.index.tolist()],
            "basket_axis": [float(c.replace("₹", "")) for c in hm_df.columns.tolist()],
            "basket_labels": hm_df.columns.tolist(),
            "values": hm_df.values.tolist(),
        },
    })


def get_business_answers() -> dict[str, Any]:
    if _use_aggregate():
        return aggregate_store.get_business_answers()
    with _connect_ro() as con:
        df = con.execute(
            "SELECT * FROM business_questions_answers ORDER BY CAST(SUBSTR(question_id, 2) AS INTEGER)"
        ).df()
    return sanitize_json({
        "scope_fixed": True,
        "count": len(df),
        "answers": df.to_dict(orient="records"),
    })


def get_data_quality() -> dict[str, Any]:
    cleaning = _load_json("cleaning_summary.json")
    dq_issues = _load_csv_records("data_quality_issues.csv")
    cleaning_audit = _load_csv_records("cleaning_audit.csv")
    manifest = cleaning["raw_sha256_manifest"]
    manifest_rows = [{"file": k, "sha256_prefix": v[:24] + "…", "verified_at_cleaning": True} for k, v in sorted(manifest.items())]

    def _read_val_status(fname: str) -> dict[str, str]:
        txt = (REPORTS_DIR / fname).read_text(encoding="utf-8")
        first_line = next((ln for ln in txt.splitlines() if "Overall Status" in ln), "Report loaded")
        return {"report": fname, "summary": first_line.replace("**", "").strip(), "all_passed": "ALL PASSED" in txt}

    validations = [
        _read_val_status("validation_results.md"),
        _read_val_status("unit_economics_validation.md"),
        _read_val_status("experiment_validation.md"),
        _read_val_status("business_questions_validation.md"),
    ]
    return sanitize_json({
        "cleaning_summary": {k: v for k, v in cleaning.items() if k != "raw_sha256_manifest"},
        "manifest": manifest_rows,
        "cleaning_audit": cleaning_audit,
        "dq_issues": dq_issues,
        "historical_validation_reports": validations,
    })


def get_metrics_catalog(metric_id: str | None = None) -> dict[str, Any]:
    if metric_id is not None:
        item = METRICS_BY_ID.get(metric_id)
        return sanitize_json({"metric": item})
    return sanitize_json({"metrics": METRICS_CATALOG})

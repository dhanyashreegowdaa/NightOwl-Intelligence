"""Read-only aggregate snapshot data engine (`DATA_MODE=aggregate`).

Serves verified, privacy-safe pre-aggregated metrics from
`nightowl_aggregate_snapshot.json` when the full DuckDB warehouse is absent or
when `DATA_MODE=aggregate` is explicitly selected.

Guarantees:
- Zero individual order, customer, or rider records loaded or returned.
- Never sums distinct customer counts across overlapping slices.
- Explicitly discloses unsupported arbitrary filter combinations instead of
  approximating or returning misleading values.
"""

from __future__ import annotations

import json
import math
import os
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.dashboard.simulator import REFUND_FACTORS, SimulatorInputs, build_presets


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"

_DEFAULT_SNAPSHOT_CANDIDATES = (
    ROOT_DIR / "data" / "processed" / "aggregate_snapshot.json",
    ROOT_DIR / "data" / "aggregate" / "nightowl_aggregate_snapshot.json",
)

AGGREGATE_DISCLOSURES: list[str] = [
    "Aggregate-snapshot mode active: serving privacy-safe pre-aggregated data only (no raw orders, customer IDs, or nightowl.duckdb hosted).",
    "Arbitrary custom date-range or multi-city distinct-customer repeat rates return unavailable (distinct counts are never summed across slices).",
    "Single-arm (control / free_delivery) store-night heatmaps are unavailable because store-night x arm cells can contain < 10 orders.",
    "Daytime or full-period store-level filtering is limited to post-launch aggregate cubes; use authorized local DuckDB mode for ad-hoc order-level slicing.",
]

_PRO_RATA_NOTE = (
    "Single-arm filter active: store-nights are shared across both experiment arms. "
    "Fixed night store costs reflect order-level pro-rata allocated_store_cost (sums exactly to INR 20,60,800 across both arms). "
    "Store-night density, break-even density, and profitable-night % are marked unavailable because they are not attributable to a single randomized customer arm."
)

_REPEAT_UNAVAILABLE_NOTE = (
    "Repeat rate is unavailable for this custom filter combination in aggregate-snapshot mode "
    "(distinct customers are never summed across overlapping groups)."
)


def resolve_snapshot_path() -> Path | None:
    env_path = os.getenv("AGGREGATE_SNAPSHOT_PATH", "").strip()
    if env_path:
        p = Path(env_path)
        return p if p.is_file() else None
    for cand in _DEFAULT_SNAPSHOT_CANDIDATES:
        if cand.is_file():
            return cand
    return None


def active_data_mode() -> str:
    """Resolve active backend data mode explicitly.

    Returns one of: 'duckdb' | 'aggregate_snapshot' | 'unavailable'.
    """
    req = os.getenv("DATA_MODE", "auto").strip().lower()
    has_db = DUCKDB_PATH.exists()
    has_snap = resolve_snapshot_path() is not None

    if req == "duckdb":
        return "duckdb" if has_db else "unavailable"
    if req in ("aggregate", "aggregate_snapshot"):
        return "aggregate_snapshot" if has_snap else "unavailable"
    # auto mode: prefer authorized local DuckDB, else privacy-safe aggregate snapshot
    if has_db:
        return "duckdb"
    if has_snap:
        return "aggregate_snapshot"
    return "unavailable"


def _sanitize(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, pd.Timestamp):
        return obj.strftime("%Y-%m-%d")
    if isinstance(obj, date):
        return obj.isoformat()
    return obj


@lru_cache(maxsize=2)
def _load_snapshot_raw(path_str: str, mtime_ns: int) -> dict[str, Any]:
    del mtime_ns
    return json.loads(Path(path_str).read_text(encoding="utf-8"))


def load_snapshot() -> dict[str, Any]:
    snap = resolve_snapshot_path()
    if snap is None:
        raise FileNotFoundError("Aggregate snapshot file not found. Run `python -m src.export_aggregate_snapshot` first.")
    st = snap.stat()
    return _load_snapshot_raw(str(snap), st.st_mtime_ns)


def _df_daily() -> pd.DataFrame:
    df = pd.DataFrame(load_snapshot()["cubes"]["daily_city_band_arm"])
    df["order_date_str"] = df["order_date"].astype(str).str.slice(0, 10)
    return df


def _df_snp() -> pd.DataFrame:
    df = pd.DataFrame(load_snapshot()["tables"]["store_night_profitability"])
    df["night_date_str"] = df["night_date"].astype(str).str.slice(0, 10)
    return df


def _df_store_post() -> pd.DataFrame:
    return pd.DataFrame(load_snapshot()["cubes"]["post_city_store_band_arm"])


def _summarize_from_agg_df(
    df: pd.DataFrame,
    cal_df: pd.DataFrame,
    scenario: str,
    experiment_group: str = "all",
) -> dict[str, Any]:
    rf = REFUND_FACTORS[scenario]
    is_single_arm = experiment_group in ("control", "free_delivery")

    if df.empty:
        orders = 0
        gross_gmv = refund_amount = discounts = delivery_fees = net_revenue_a = 0.0
        rider_costs = packaging_costs = variable_costs = pro_rata_store_costs = 0.0
        refunded_orders = on_time_orders = sla_valid_orders = 0
        sum_del = sum_prom = 0.0
        cnt_del = cnt_prom = 0
    else:
        orders = int(df["orders"].sum())
        gross_gmv = float(df["gross_gmv"].sum())
        refund_amount = float(df["refund_amount"].sum())
        discounts = float(df["discounts"].sum())
        delivery_fees = float(df["delivery_fees"].sum())
        net_revenue_a = float(df["net_revenue_a"].sum())
        rider_costs = float(df["rider_costs"].sum())
        packaging_costs = float(df["packaging_costs"].sum())
        variable_costs = float(df["variable_costs"].sum())
        pro_rata_store_costs = float(df["pro_rata_store_costs"].sum())
        refunded_orders = int(df["refunded_orders"].sum())
        on_time_orders = int(df["on_time_orders"].sum())
        sla_valid_orders = int(df["sla_valid_orders"].sum())
        sum_del = float(df["sum_delivered_minutes"].sum())
        cnt_del = int(df["count_delivered_minutes"].sum())
        sum_prom = float(df["sum_promised_minutes"].sum())
        cnt_prom = int(df["count_promised_minutes"].sum())

    store_nights = int(len(cal_df))
    zero_order_nights = 0 if is_single_arm else (int(cal_df["has_zero_orders"].sum()) if store_nights else 0)
    fixed_store_costs = pro_rata_store_costs if is_single_arm else (float(cal_df["fixed_store_cost"].sum()) if store_nights else 0.0)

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
        "avg_delivered_minutes": (sum_del / cnt_del) if cnt_del > 0 else None,
        "avg_promised_minutes": (sum_prom / cnt_prom) if cnt_prom > 0 else None,
        "fixed_cost_basis": "pro_rata_shared_store_night" if is_single_arm else "full_store_night_calendar",
    }


def _filter_daily(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    band: str = "all",
    experiment_group: str = "all",
) -> pd.DataFrame:
    df = _df_daily()
    s, e = start_date.isoformat(), end_date.isoformat()
    mask = (df["order_date_str"] >= s) & (df["order_date_str"] <= e)
    if cities:
        mask &= df["city"].isin(cities)
    if band in ("night", "day"):
        mask &= df["day_night_band"] == band
    if experiment_group in ("control", "free_delivery"):
        mask &= df["experiment_group"] == experiment_group
    return df.loc[mask]


def _filter_cal(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    band: str = "all",
) -> pd.DataFrame:
    if band == "day":
        return _df_snp().iloc[0:0]
    df = _df_snp()
    s, e = start_date.isoformat(), end_date.isoformat()
    mask = (df["night_date_str"] >= s) & (df["night_date_str"] <= e)
    if cities:
        mask &= df["city"].isin(cities)
    if stores:
        mask &= df["store_id"].isin(stores)
    return df.loc[mask]


def _lookup_repeat_rate(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    experiment_group: str = "all",
) -> tuple[int | None, int | None, int | None, float | None, str | None]:
    """Return exact precomputed repeat rate ONLY when slice matches an exact cube grain."""
    snap = load_snapshot()
    rep = snap["customer_aggregates"]["repeat_slices"]
    all_cities = sorted(snap["meta"]["cities"])
    s, e = start_date.isoformat(), end_date.isoformat()
    is_full_post = (s == "2026-09-28" and e == "2026-11-22")
    is_all_cities = (not cities) or (sorted(cities) == all_cities)

    if is_full_post and is_all_cities:
        if experiment_group == "all":
            row = rep["overall_post_launch"]
            return int(row["unique_customers"]), int(row["one_time_customers"]), int(row["repeat_customers"]), float(row["repeat_rate_pct"]), None
        matches = [r for r in rep["by_arm"] if r["experiment_group"] == experiment_group]
        if matches:
            r = matches[0]
            return int(r["unique_customers"]), int(r["one_time_customers"]), int(r["repeat_customers"]), float(r["repeat_rate_pct"]), None

    if is_full_post and cities and len(cities) == 1:
        city = cities[0]
        if experiment_group == "all":
            matches = [r for r in rep["by_city"] if r["city"] == city]
        else:
            matches = [r for r in rep["by_city_arm"] if r["city"] == city and r["experiment_group"] == experiment_group]
        if matches:
            r = matches[0]
            return int(r["unique_customers"]), int(r["one_time_customers"]), int(r["repeat_customers"]), float(r["repeat_rate_pct"]), None

    # Exact single post-launch week match
    if is_all_cities:
        wk_match = [w for w in snap["meta"]["weeks"] if w["start_date"][:10] == s and w["end_date"][:10] == e and w["launch_period"] == "post_launch"]
        if wk_match:
            wn = int(wk_match[0]["week_number"])
            if experiment_group == "all":
                matches = [r for r in rep["by_week"] if int(r["week_number"]) == wn]
            else:
                matches = [r for r in rep["by_week_arm"] if int(r["week_number"]) == wn and r["experiment_group"] == experiment_group]
            if matches:
                r = matches[0]
                return int(r["unique_customers"]), int(r["one_time_customers"]), int(r["repeat_customers"]), float(r["repeat_rate_pct"]), None

    return None, None, None, None, _REPEAT_UNAVAILABLE_NOTE


def get_filters() -> dict[str, Any]:
    meta = load_snapshot()["meta"]
    weeks = [
        {
            "week_number": int(w["week_number"]),
            "launch_period": str(w["launch_period"]),
            "start_date": str(w["start_date"])[:10],
            "end_date": str(w["end_date"])[:10],
            "label": (
                f"Wk {int(w['week_number'])} "
                f"({pd.Timestamp(w['start_date']).strftime('%d %b')}–{pd.Timestamp(w['end_date']).strftime('%d %b')}) "
                f"· {'Post' if w['launch_period'] == 'post_launch' else 'Pre'}"
            ),
        }
        for w in meta["weeks"]
    ]
    return _sanitize({
        "min_date": meta["min_date"],
        "max_date": meta["max_date"],
        "post_launch_start": meta["post_launch_start"],
        "cities": meta["cities"],
        "stores": meta["stores"],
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


def get_overview(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    scenario: str,
    experiment_group: str = "all",
) -> dict[str, Any]:
    is_single_arm = experiment_group in ("control", "free_delivery")
    snap = load_snapshot()
    all_cities = sorted(snap["meta"]["cities"])
    city_list = cities if cities else all_cities

    all_df = _filter_daily(start_date, end_date, cities, "all", experiment_group)
    night_df = _filter_daily(start_date, end_date, cities, "night", experiment_group)
    day_df = _filter_daily(start_date, end_date, cities, "day", experiment_group)

    cal_all = _filter_cal(start_date, end_date, cities, None, "all")
    cal_night = _filter_cal(start_date, end_date, cities, None, "night")
    cal_empty = cal_all.iloc[0:0]

    all_sum = _summarize_from_agg_df(all_df, cal_all, scenario, experiment_group)
    night_sum = _summarize_from_agg_df(night_df, cal_night, scenario, experiment_group)
    day_sum = _summarize_from_agg_df(day_df, cal_empty, scenario, experiment_group)

    full_df = _df_daily()
    fmask = full_df["city"].isin(city_list)
    if is_single_arm:
        fmask &= full_df["experiment_group"] == experiment_group
    full_filtered = full_df.loc[fmask]
    delivered_16wk = int(full_filtered["orders"].sum())

    uniq_c, _, rep_c, repeat_rate, rep_note = _lookup_repeat_rate(start_date, end_date, cities, experiment_group)

    wk_grp = (
        full_filtered.groupby(["week_number", "launch_period", "day_night_band"], as_index=False)
        .agg(
            orders=("orders", "sum"),
            week_start=("order_date_str", "min"),
            week_end=("order_date_str", "max"),
        )
        .sort_values(["week_number", "day_night_band"])
    )

    city_comparison = []
    for city in sorted(city_list):
        cn = _summarize_from_agg_df(
            _filter_daily(start_date, end_date, [city], "night", experiment_group),
            _filter_cal(start_date, end_date, [city], None, "night"),
            scenario,
            experiment_group,
        )
        ca = _summarize_from_agg_df(
            _filter_daily(start_date, end_date, [city], "all", experiment_group),
            _filter_cal(start_date, end_date, [city], None, "all"),
            scenario,
            experiment_group,
        )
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

    be_cont = None
    be_round = None
    if (not is_single_arm) and night_sum["store_nights"] > 0 and night_sum["cm_before_per_order"] is not None and night_sum["cm_before_per_order"] > 0:
        fixed_per_sn = night_sum["fixed_store_costs"] / night_sum["store_nights"]
        be_cont = fixed_per_sn / night_sum["cm_before_per_order"]
        be_round = int(math.ceil(be_cont))

    night_share = (night_sum["orders"] / all_sum["orders"] * 100.0) if all_sum["orders"] > 0 else None
    pos_col = {"A": "pos_var_orders_a", "B": "pos_var_orders_b", "C": "pos_var_orders_c"}[scenario]
    pos_var_pct = (
        float(night_df[pos_col].sum()) / float(night_df["orders"].sum()) * 100.0
        if (not night_df.empty and night_df["orders"].sum() > 0)
        else None
    )

    notes = []
    if is_single_arm:
        notes.append(_PRO_RATA_NOTE)
    if rep_note:
        notes.append(rep_note)

    return _sanitize({
        "meta": {
            "start_date": start_date,
            "end_date": end_date,
            "cities": city_list,
            "refund_scenario": scenario,
            "experiment_group": experiment_group,
            "data_mode": "aggregate_snapshot",
            "fixed_cost_basis": "pro_rata_shared_store_night" if is_single_arm else "full_store_night_calendar",
            "fixed_cost_allocation_note": " ".join(notes) if notes else None,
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
            "night_customers_1plus": uniq_c,
            "night_customers_2plus": rep_c,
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
        "weekly_trend": wk_grp.to_dict(orient="records"),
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
    snap = load_snapshot()
    is_single_arm = experiment_group in ("control", "free_delivery")
    all_cities = sorted(snap["meta"]["cities"])
    s, e = start_date.isoformat(), end_date.isoformat()
    rf = REFUND_FACTORS[scenario]

    notes: list[str] = []
    if is_single_arm:
        notes.append(_PRO_RATA_NOTE)

    if stores:
        # Use post-launch store cube only when scope matches post-launch window
        sdf = _df_store_post()
        mask = sdf["store_id"].isin(stores)
        if cities:
            mask &= sdf["city"].isin(cities)
        if is_single_arm:
            mask &= sdf["experiment_group"] == experiment_group
        sel_df = sdf.loc[mask & (sdf["day_night_band"] == band)] if band in ("night", "day") else sdf.loc[mask]
        night_df = sdf.loc[mask & (sdf["day_night_band"] == "night")]
        day_df = sdf.loc[mask & (sdf["day_night_band"] == "day")]
        if not (s == "2026-09-28" and e == "2026-11-22"):
            notes.append("Store-level filter in aggregate-snapshot mode uses the full post-launch window (2026-09-28 to 2026-11-22 IST) to protect small daily store cells.")
    else:
        sel_df = _filter_daily(start_date, end_date, cities, band, experiment_group)
        night_df = _filter_daily(start_date, end_date, cities, "night", experiment_group)
        day_df = _filter_daily(start_date, end_date, cities, "day", experiment_group)

    cal_sel = _filter_cal(start_date, end_date, cities, stores, band)
    cal_night = _filter_cal(start_date, end_date, cities, stores, "night")
    cal_empty = cal_sel.iloc[0:0]

    selected = _summarize_from_agg_df(sel_df, cal_sel, scenario, experiment_group)
    night = _summarize_from_agg_df(night_df, cal_night, scenario, experiment_group)
    day = _summarize_from_agg_df(day_df, cal_empty, scenario, experiment_group)

    # Hourly breakdown from privacy-safe post_city_hour_arm or week_hour_arm
    rider_df = pd.DataFrame(snap["meta"]["cost_rider_by_hour"])
    wk_match = [w for w in snap["meta"]["weeks"] if w["start_date"][:10] == s and w["end_date"][:10] == e]
    if wk_match and not cities and not stores:
        hdf = pd.DataFrame(snap["cubes"]["week_hour_arm"])
        hmask = hdf["week_number"] == int(wk_match[0]["week_number"])
        if band in ("night", "day"):
            hmask &= hdf["day_night_band"] == band
        if is_single_arm:
            hmask &= hdf["experiment_group"] == experiment_group
        hsub = hdf.loc[hmask]
    else:
        hdf = pd.DataFrame(snap["cubes"]["post_city_hour_arm"])
        hmask = pd.Series(True, index=hdf.index)
        if cities:
            hmask &= hdf["city"].isin(cities)
        if band in ("night", "day"):
            hmask &= hdf["day_night_band"] == band
        if is_single_arm:
            hmask &= hdf["experiment_group"] == experiment_group
        hsub = hdf.loc[hmask]
        if not (s == "2026-09-28" and e == "2026-11-22"):
            notes.append("Hourly breakdown in aggregate-snapshot mode displays post-launch city x hour totals (to prevent <10-order daily hourly cells).")

    if hsub.empty:
        hagg = pd.DataFrame(columns=["order_hour", "orders", "gross_gmv", "net_revenue", "rider_costs", "packaging_costs", "allocated_store_costs", "cm_after_store"])
    else:
        hagg = hsub.groupby("order_hour", as_index=False).agg(
            orders=("orders", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            net_revenue_a=("net_revenue_a", "sum"),
            refund_amount=("refund_amount", "sum"),
            rider_costs=("rider_costs", "sum"),
            packaging_costs=("packaging_costs", "sum"),
            variable_costs=("variable_costs", "sum"),
            allocated_store_costs=("pro_rata_store_costs", "sum"),
        )
        hagg["net_revenue"] = hagg["net_revenue_a"] - rf * hagg["refund_amount"]
        hagg["cm_after_store"] = hagg["net_revenue"] - hagg["variable_costs"] - hagg["allocated_store_costs"]

    hm = rider_df.merge(hagg, left_on="hour", right_on="order_hour", how="left").sort_values("hour")
    hourly = [
        {
            "order_hour": int(r["hour"]),
            "day_night_band": "night" if bool(r["is_night_hour"]) else "day",
            "rider_cost_per_order": float(r["rider_cost_per_order"]),
            "orders": int(r["orders"]) if pd.notna(r["orders"]) else 0,
            "gross_gmv": float(r["gross_gmv"]) if pd.notna(r["gross_gmv"]) else 0.0,
            "net_revenue": float(r["net_revenue"]) if pd.notna(r["net_revenue"]) else 0.0,
            "rider_costs": float(r["rider_costs"]) if pd.notna(r["rider_costs"]) else 0.0,
            "packaging_costs": float(r["packaging_costs"]) if pd.notna(r["packaging_costs"]) else 0.0,
            "allocated_store_costs": float(r["allocated_store_costs"]) if pd.notna(r["allocated_store_costs"]) else 0.0,
            "cm_after_store": float(r["cm_after_store"]) if pd.notna(r["cm_after_store"]) else 0.0,
            "cm_per_order": (float(r["cm_after_store"]) / float(r["orders"])) if (pd.notna(r["orders"]) and float(r["orders"]) > 0) else None,
        }
        for _, r in hm.iterrows()
    ]

    return _sanitize({
        "meta": {
            "start_date": start_date, "end_date": end_date,
            "cities": cities or all_cities, "stores": stores or [],
            "day_night_band": band, "refund_scenario": scenario,
            "experiment_group": experiment_group,
            "data_mode": "aggregate_snapshot",
            "fixed_cost_basis": "pro_rata_shared_store_night" if is_single_arm else "full_store_night_calendar",
            "fixed_cost_allocation_note": " ".join(notes) if notes else None,
        },
        "selected": selected,
        "night": night,
        "day": day,
        "hourly": hourly,
        "refund_sensitivity": snap["tables"]["refund_sensitivity_analysis"],
        "break_even": snap["tables"]["break_even_analysis"],
    })


def get_markets(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    scenario: str,
    experiment_group: str = "all",
) -> dict[str, Any]:
    snap = load_snapshot()
    is_single_arm = experiment_group in ("control", "free_delivery")
    if is_single_arm:
        # Store-night x arm cells can have as few as 1 order -> deliberately excluded from aggregate snapshot.
        sdf = _df_store_post()
        mask = (sdf["day_night_band"] == "night") & (sdf["experiment_group"] == experiment_group)
        if cities:
            mask &= sdf["city"].isin(cities)
        if stores:
            mask &= sdf["store_id"].isin(stores)
        sub = sdf.loc[mask].copy()
        rf = REFUND_FACTORS[scenario]
        if sub.empty:
            return _sanitize({
                "meta": {
                    "start_date": start_date, "end_date": end_date, "refund_scenario": scenario,
                    "experiment_group": experiment_group, "data_mode": "aggregate_snapshot",
                    "fixed_cost_basis": "pro_rata_shared_store_night",
                    "fixed_cost_allocation_note": _PRO_RATA_NOTE + " Store-night daily heatmap is unavailable for single-arm views in aggregate-snapshot mode (cells can contain < 10 orders).",
                },
                "cities": [], "stores": [], "store_nights": [],
            })
        sub["net_gmv"] = sub["gross_gmv"] - sub["refund_amount"]
        sub["cm_before_a"] = sub["net_revenue_a"] - rf * sub["refund_amount"] - sub["variable_costs"]
        sub["cm_after"] = sub["cm_before_a"] - sub["pro_rata_store_costs"]
        city_agg = sub.groupby("city", as_index=False).agg(
            orders=("orders", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            refund_amount=("refund_amount", "sum"),
            cm_before_a=("cm_before_a", "sum"),
            fixed_cost=("pro_rata_store_costs", "sum"),
            cm_after=("cm_after", "sum"),
        )
        city_agg["store_nights"] = 0
        city_agg["zero_order_nights"] = 0
        city_agg["profitable_nights"] = 0
        city_agg["orders_per_store_night"] = None
        city_agg["cm_per_order"] = np.where(city_agg["orders"] > 0, city_agg["cm_after"] / city_agg["orders"], np.nan)
        city_agg["profitable_nights_pct"] = None
        city_agg["break_even_orders_continuous"] = None
        city_agg["break_even_orders_per_store_night"] = None

        store_agg = sub.groupby(["store_id", "city"], as_index=False).agg(
            orders=("orders", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            refund_amount=("refund_amount", "sum"),
            cm_before_a=("cm_before_a", "sum"),
            fixed_cost=("pro_rata_store_costs", "sum"),
            cm_after=("cm_after", "sum"),
        )
        store_agg["store_nights"] = 0
        store_agg["zero_order_nights"] = 0
        store_agg["profitable_nights"] = 0
        store_agg["orders_per_store_night"] = None
        store_agg["cm_per_order"] = np.where(store_agg["orders"] > 0, store_agg["cm_after"] / store_agg["orders"], np.nan)
        store_agg["profitable_nights_pct"] = None
        store_agg["break_even_orders_continuous"] = None
        store_agg["break_even_orders_per_store_night"] = None
        store_agg["break_even_avg_basket_value_inr"] = None
        store_agg = store_agg.sort_values("cm_per_order", ascending=False)
        return _sanitize({
            "meta": {
                "start_date": start_date, "end_date": end_date, "refund_scenario": scenario,
                "experiment_group": experiment_group, "data_mode": "aggregate_snapshot",
                "fixed_cost_basis": "pro_rata_shared_store_night",
                "fixed_cost_allocation_note": (
                    _PRO_RATA_NOTE
                    + " Aggregate-snapshot mode: totals cover the full post-launch window (2026-09-28 to 2026-11-22 IST); "
                    "daily store-night heatmap cells are omitted for single-arm views because individual cells can contain < 10 orders."
                ),
            },
            "cities": city_agg.to_dict(orient="records"),
            "stores": store_agg.to_dict(orient="records"),
            "store_nights": [],
        })

    cm_col = {"A": "contribution_after_store_a", "B": "contribution_after_store_b", "C": "contribution_after_store_c"}[scenario]
    prof_col = {"A": "is_profitable_after_store_a", "B": "is_profitable_after_store_b", "C": "is_profitable_after_store_c"}[scenario]
    snp_df = _filter_cal(start_date, end_date, cities, stores, "night").copy()
    if snp_df.empty:
        return _sanitize({"meta": {"data_mode": "aggregate_snapshot"}, "cities": [], "stores": [], "store_nights": []})

    snp_df["cm_after_store"] = snp_df[cm_col]
    snp_df["is_profitable"] = snp_df[prof_col]
    be_df = pd.DataFrame(snap["tables"]["break_even_analysis"])[
        ["entity_id", "level_type", "break_even_orders_continuous", "break_even_orders_per_store_night", "break_even_avg_basket_value_inr"]
    ]

    city_agg = snp_df.groupby("city", as_index=False).agg(
        store_nights=("night_date_str", "count"),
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
        store_nights=("night_date_str", "count"),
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

    keep_cols = [
        "store_id", "city", "night_date", "delivered_orders", "has_zero_orders",
        "gross_gmv", "net_gmv", "refund_amount", "net_revenue_a", "variable_costs",
        "fixed_store_cost", "contribution_before_store_a", "cm_after_store", "is_profitable",
    ]
    return _sanitize({
        "meta": {"start_date": start_date, "end_date": end_date, "refund_scenario": scenario, "data_mode": "aggregate_snapshot"},
        "cities": city_agg.to_dict(orient="records"),
        "stores": store_agg.to_dict(orient="records"),
        "store_nights": snp_df[keep_cols].sort_values(["night_date", "store_id"]).to_dict(orient="records"),
    })


def get_operations(
    start_date: date,
    end_date: date,
    cities: list[str] | None,
    stores: list[str] | None,
    experiment_group: str = "all",
) -> dict[str, Any]:
    snap = load_snapshot()
    is_single_arm = experiment_group in ("control", "free_delivery")
    night_df = _filter_daily(start_date, end_date, cities, "night", experiment_group)
    day_df = _filter_daily(start_date, end_date, cities, "day", experiment_group)
    all_df = _filter_daily(start_date, end_date, cities, "all", experiment_group)

    cal_night = _filter_cal(start_date, end_date, cities, stores, "night")
    cal_empty = cal_night.iloc[0:0]
    night_sum = _summarize_from_agg_df(night_df, cal_night, "A", experiment_group)
    day_sum = _summarize_from_agg_df(day_df, cal_empty, "A", experiment_group)

    uniq_c, onetime_c, repeat_c, repeat_rate, rep_note = _lookup_repeat_rate(start_date, end_date, cities, experiment_group)

    freq_cfg = snap["customer_aggregates"]["order_frequency"]
    if experiment_group == "all":
        freq_rows = freq_cfg["all"]
    else:
        freq_rows = [
            {"bucket": r["bucket"], "sort_key": r["sort_key"], "customers": r["customers"]}
            for r in freq_cfg["by_arm"]
            if r["experiment_group"] == experiment_group
        ]

    # Hourly demand from privacy-safe post_city_hour_arm
    hdf = pd.DataFrame(snap["cubes"]["post_city_hour_arm"])
    hmask = pd.Series(True, index=hdf.index)
    if cities:
        hmask &= hdf["city"].isin(cities)
    if is_single_arm:
        hmask &= hdf["experiment_group"] == experiment_group
    hsub = hdf.loc[hmask]
    if hsub.empty:
        hourly = []
    else:
        hagg = hsub.groupby(["order_hour", "day_night_band"], as_index=False).agg(
            orders=("orders", "sum"),
            sum_del=("sum_delivered_minutes", "sum"),
            cnt_del=("count_delivered_minutes", "sum"),
            sum_prom=("sum_promised_minutes", "sum"),
            cnt_prom=("count_promised_minutes", "sum"),
        ).sort_values("order_hour")
        hagg["avg_delivered_minutes"] = np.where(hagg["cnt_del"] > 0, hagg["sum_del"] / hagg["cnt_del"], np.nan)
        hagg["avg_promised_minutes"] = np.where(hagg["cnt_prom"] > 0, hagg["sum_prom"] / hagg["cnt_prom"], np.nan)
        hourly = hagg[["order_hour", "day_night_band", "orders", "avg_delivered_minutes", "avg_promised_minutes"]].to_dict(orient="records")

    if all_df.empty:
        city_ops = []
    else:
        cagg = all_df.groupby(["city", "day_night_band"], as_index=False).agg(
            orders=("orders", "sum"),
            sum_prom=("sum_promised_minutes", "sum"),
            cnt_prom=("count_promised_minutes", "sum"),
            sum_del=("sum_delivered_minutes", "sum"),
            cnt_del=("count_delivered_minutes", "sum"),
            on_time=("on_time_orders", "sum"),
            sla_valid=("sla_valid_orders", "sum"),
            refund_amt=("refund_amount", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            refunded_orders=("refunded_orders", "sum"),
        ).sort_values(["city", "day_night_band"])
        cagg["avg_promised_minutes"] = np.where(cagg["cnt_prom"] > 0, cagg["sum_prom"] / cagg["cnt_prom"], np.nan)
        cagg["avg_delivered_minutes"] = np.where(cagg["cnt_del"] > 0, cagg["sum_del"] / cagg["cnt_del"], np.nan)
        cagg["on_time_pct"] = np.where(cagg["sla_valid"] > 0, cagg["on_time"] / cagg["sla_valid"] * 100.0, np.nan)
        cagg["refund_gmv_pct"] = np.where(cagg["gross_gmv"] > 0, cagg["refund_amt"] / cagg["gross_gmv"] * 100.0, np.nan)
        cagg["refund_incidence_pct"] = np.where(cagg["orders"] > 0, cagg["refunded_orders"] / cagg["orders"] * 100.0, np.nan)
        city_ops = cagg[["city", "day_night_band", "orders", "avg_promised_minutes", "avg_delivered_minutes", "on_time_pct", "refund_gmv_pct", "refund_incidence_pct"]].to_dict(orient="records")

    notes = []
    if rep_note:
        notes.append(rep_note)
    if stores:
        notes.append("Store-level operations breakdown is not available in aggregate-snapshot mode.")

    return _sanitize({
        "meta": {
            "start_date": start_date,
            "end_date": end_date,
            "data_mode": "aggregate_snapshot",
            "note": " ".join(notes) if notes else None,
        },
        "customer_summary": {
            "unique_night_customers": uniq_c,
            "one_time_customers": onetime_c,
            "repeat_customers": repeat_c,
            "repeat_rate_pct": repeat_rate,
        },
        "night_ops": night_sum,
        "day_ops": day_sum,
        "order_frequency": freq_rows,
        "hourly_demand": hourly,
        "city_ops": city_ops,
    })


def get_simulator_baseline(cost_sheet: dict[str, Any]) -> dict[str, Any]:
    from src.dashboard.simulator import compute_scenario

    b = load_snapshot()["simulator_baseline"]
    n_ord = float(b["orders"])
    n_sn = int(b["store_nights"])
    gmv = float(b["gross_gmv"])
    base_in = SimulatorInputs(
        orders_per_store_night=n_ord / n_sn,
        avg_basket_gmv=gmv / n_ord,
        avg_delivery_fee=float(b["delivery_fees"]) / n_ord,
        avg_discount_per_order=float(b["discounts"]) / n_ord,
        rider_cost_per_order=float(b["rider_costs"]) / n_ord,
        packaging_cost_per_order=float(b["packaging_costs"]) / n_ord,
        fixed_cost_per_store_night=float(b["fixed_total"]) / n_sn,
        operating_store_nights=n_sn,
        refund_rate_pct=(float(b["refund_amount"]) / gmv) * 100.0,
        refund_scenario="A",
        gross_margin_rate=float(cost_sheet["gross_margin_on_goods"]),
    )
    presets = {name: inp.__dict__ for name, inp in build_presets(base_in).items()}
    return _sanitize({
        "baseline_inputs": base_in.__dict__,
        "baseline_result": compute_scenario(base_in),
        "presets": presets,
    })


def get_business_answers() -> dict[str, Any]:
    rows = load_snapshot()["tables"]["business_questions_answers"]
    return _sanitize({
        "scope_fixed": True,
        "count": len(rows),
        "data_mode": "aggregate_snapshot",
        "answers": rows,
    })


# ── Forecasting aggregate helpers ──────────────────────────────────────────────

def get_forecast_overview_meta() -> dict[str, Any]:
    fc = load_snapshot()["forecast"]
    sd = pd.DataFrame(fc["store_demand"])
    cities = sorted(sd["city"].unique().tolist())
    stores = sd[["store_id", "city"]].drop_duplicates().sort_values(["city", "store_id"]).to_dict(orient="records")
    return {"available_cities": cities, "available_stores": stores}


def get_forecast_demand(horizon: int, city: str | None, store_id: str | None, valid_cities: tuple[str, ...]) -> dict[str, Any]:
    snap = load_snapshot()
    fc = snap["forecast"]
    snp = _df_snp()
    sd = pd.DataFrame(fc["store_demand"])
    cd = pd.DataFrame(fc["city_demand"])
    fo = pd.DataFrame(fc["financial_outlook"])

    if store_id:
        matches = sd.loc[sd["store_id"] == store_id]
        if matches.empty:
            raise KeyError(f"Unknown night-enabled store_id: {store_id}")
        resolved_city = str(matches["city"].iloc[0])
        level, entity_id, store_count = "store", store_id, 1
        hist_df = snp.loc[snp["store_id"] == store_id].sort_values("night_date_str").assign(orders=lambda d: d["delivered_orders"].astype(float), store_count=1)
        fc_df = matches.loc[matches["horizon_days"] == horizon].sort_values("night_date")
        be_df = fo.loc[(fo["level"] == "store") & (fo["entity_id"] == store_id) & (fo["horizon_days"] == horizon) & (fo["refund_scenario"] == "A")]
        interval_note = "Empirical validation-set residual quantiles (store-level, 10/90 & 2.5/97.5; lower bounds clipped at 0). Approximate / exploratory due to 56-night sample."
    elif city:
        if city not in valid_cities:
            raise KeyError(f"Unknown city: {city}")
        resolved_city, level, entity_id = city, "city", city
        hist_df = snp.loc[snp["city"] == city].groupby("night_date_str", as_index=False).agg(orders=("delivered_orders", "sum"), store_count=("store_id", "count")).sort_values("night_date_str")
        fc_df = cd.loc[(cd["level"] == "city") & (cd["city"] == city) & (cd["horizon_days"] == horizon)].sort_values("night_date").copy()
        fc_df["step"] = range(1, len(fc_df) + 1)
        store_count = int(fc_df["store_count"].iloc[0]) if not fc_df.empty else 4
        be_df = fo.loc[(fo["level"] == "city") & (fo["entity_id"] == city) & (fo["horizon_days"] == horizon) & (fo["refund_scenario"] == "A")]
        interval_note = "Aggregate city validation residuals (NOT summed store interval endpoints). Approximate / exploratory due to 56-night sample."
    else:
        resolved_city, level, entity_id = "All 4 Markets", "overall", "ALL_NIGHT_STORES"
        hist_df = snp.groupby("night_date_str", as_index=False).agg(orders=("delivered_orders", "sum"), store_count=("store_id", "count")).sort_values("night_date_str")
        fc_df = cd.loc[(cd["level"] == "overall") & (cd["horizon_days"] == horizon)].sort_values("night_date").copy()
        fc_df["step"] = range(1, len(fc_df) + 1)
        store_count = int(fc_df["store_count"].iloc[0]) if not fc_df.empty else 16
        be_df = fo.loc[(fo["level"] == "overall") & (fo["entity_id"] == "ALL_NIGHT_STORES") & (fo["horizon_days"] == horizon) & (fo["refund_scenario"] == "A")]
        interval_note = "Aggregate portfolio validation residuals (NOT summed store interval endpoints). Approximate / exploratory due to 56-night sample."

    be_cont = float(be_df["be_orders_continuous"].iloc[0]) if (not be_df.empty and pd.notna(be_df["be_orders_continuous"].iloc[0])) else None
    be_round = int(be_df["be_orders_rounded"].iloc[0]) if (not be_df.empty and pd.notna(be_df["be_orders_rounded"].iloc[0])) else None
    be_total_per_night = (be_cont * store_count) if be_cont is not None else None

    return _sanitize({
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
        "historical": [
            {
                "night_date": str(r["night_date_str"]),
                "orders": round(float(r["orders"]), 2),
                "density_per_store_night": round(float(r["orders"]) / max(1, int(r["store_count"])), 2),
            }
            for _, r in hist_df.iterrows()
        ],
        "forecast": [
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
        ],
    })


def get_forecast_models_rows() -> list[dict[str, Any]]:
    return list(load_snapshot()["forecast"]["model_comparison"])


def get_forecast_backtesting(chosen_model: str, split: str, horizon: int, city: str | None) -> dict[str, Any]:
    fc = load_snapshot()["forecast"]
    key = f"{chosen_model}|{split}|{horizon}"
    if key not in fc["backtest_metrics_overall"]:
        raise KeyError(f"Unknown model or backtest slice: {chosen_model}")

    metrics = fc["backtest_metrics_city"].get(f"{key}|{city}") if city else fc["backtest_metrics_overall"][key]
    if metrics is None:
        metrics = {"n": 0, "mae": None, "rmse": None, "wape_pct": None, "bias": None}

    bdf = pd.DataFrame(fc["backtest_series_city"])
    mask = (bdf["model_name"] == chosen_model) & (bdf["split"] == split) & (bdf["horizon_days"] == horizon)
    if city:
        mask &= bdf["city"] == city
    sub = bdf.loc[mask]
    if sub.empty:
        daily_series = []
    else:
        win = sub.groupby(["origin_date", "night_date"], as_index=False).agg(y_true_sum=("y_true_sum", "sum"), y_pred_sum=("y_pred_sum", "sum"))
        ser = win.groupby("night_date", as_index=False).agg(y_true=("y_true_sum", "mean"), y_pred=("y_pred_sum", "mean"), eval_windows=("origin_date", "count")).sort_values("night_date")
        daily_series = [
            {
                "night_date": str(r["night_date"]),
                "y_true": round(float(r["y_true"]), 2),
                "y_pred": round(float(r["y_pred"]), 2),
                "residual": round(float(r["y_true"]) - float(r["y_pred"]), 2),
                "eval_windows": int(r["eval_windows"]),
            }
            for _, r in ser.iterrows()
        ]

    return _sanitize({
        "model_name": chosen_model,
        "split": split,
        "horizon_days": horizon,
        "city": city or "All 4 Markets",
        "metrics": metrics,
        "daily_series": daily_series,
        "city_breakdown": fc["backtest_city_breakdowns"].get(key, []),
    })


def get_forecast_financial_outlook(horizon: int, scenario: str, city: str | None) -> dict[str, Any]:
    fo = pd.DataFrame(load_snapshot()["forecast"]["financial_outlook"])
    overall_rows = fo.loc[(fo["level"] == "overall") & (fo["horizon_days"] == horizon) & (fo["refund_scenario"] == scenario)].to_dict(orient="records")
    city_rows = fo.loc[(fo["level"] == "city") & (fo["horizon_days"] == horizon) & (fo["refund_scenario"] == scenario)].sort_values("city").to_dict(orient="records")
    smask = (fo["level"] == "store") & (fo["horizon_days"] == horizon) & (fo["refund_scenario"] == scenario)
    if city:
        smask &= fo["city"] == city
    store_rows = fo.loc[smask].sort_values(["city", "entity_id"]).to_dict(orient="records")
    target_level = "city" if city else "overall"
    target_entity = city if city else "ALL_NIGHT_STORES"
    scen_rows = fo.loc[(fo["level"] == target_level) & (fo["entity_id"] == target_entity) & (fo["horizon_days"] == horizon)].sort_values("refund_scenario").to_dict(orient="records")
    return _sanitize({
        "horizon_days": horizon,
        "refund_scenario": scenario,
        "city_filter": city or "All 4 Markets",
        "overall": overall_rows[0] if overall_rows else None,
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


def get_forecast_export_rows(horizon: int) -> list[dict[str, Any]]:
    sd = pd.DataFrame(load_snapshot()["forecast"]["store_demand"])
    cols = ["store_id", "city", "night_date", "step", "origin_date", "horizon_days", "model_name", "y_pred", "lo_80", "hi_80", "lo_95", "hi_95"]
    return _sanitize(sd.loc[sd["horizon_days"] == horizon, cols].sort_values(["city", "store_id", "night_date"]).to_dict(orient="records"))


def get_optimizer_frames() -> tuple[pd.DataFrame, pd.DataFrame | None]:
    snap = load_snapshot()
    panel_cols = [
        "store_id", "city", "night_date", "delivered_orders", "gross_gmv", "discounts",
        "delivery_fees", "refund_amount", "rider_costs", "packaging_costs", "fixed_store_cost",
        "contribution_before_store_a", "contribution_after_store_a",
        "contribution_after_store_b", "contribution_after_store_c",
    ]
    panel = pd.DataFrame(snap["tables"]["store_night_profitability"])[panel_cols].sort_values(["city", "store_id", "night_date"])
    fc_cols = [
        "level", "entity_id", "city", "horizon_days", "refund_scenario",
        "operating_store_nights", "forecast_density_per_sn", "forecast_lo80_density",
        "forecast_hi80_density", "forecast_orders_total", "cm_after_fixed_inr", "risk_classification",
    ]
    fo = pd.DataFrame(snap["forecast"]["financial_outlook"])
    fc_fin = fo.loc[fo["refund_scenario"] == "A", fc_cols].copy() if not fo.empty else None
    return panel, fc_fin

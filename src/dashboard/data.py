"""Read-only cached DuckDB data access layer & calendar-aware filter engine.

Guarantees:
- Never modifies nightowl.duckdb or data/raw/.
- Filters fixed night store costs strictly via night_store_calendar (preserving zero-order nights).
- Applies refund scenarios (A/B/C) consistently across numerators & denominators.
- Keeps Official 12 Business Answers and Experiment 42k ITT cohort intact.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import streamlit as st

from src.dashboard.simulator import REFUND_FACTORS, SimulatorInputs


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"
REPORTS_DIR = ROOT_DIR / "reports"
RAW_DIR = ROOT_DIR / "data" / "raw"

SCENARIO_LABELS: dict[str, str] = {
    "A": "Scenario A — Official pre-refund formula (cost_sheet.json)",
    "B": "Scenario B — Margin reversal sensitivity (−22% of refund GMV)",
    "C": "Scenario C — Full refund-loss stress test (−100% of refund GMV)",
}


@dataclass(frozen=True)
class DashboardFilters:
    """Global analytical filters (shared cleanly across pages)."""

    start_date: date
    end_date: date
    cities: tuple[str, ...]
    stores: tuple[str, ...]
    day_night_band: str = "all"   # 'all' | 'night' | 'day'
    refund_scenario: str = "A"    # 'A' | 'B' | 'C'


def _connect_ro() -> duckdb.DuckDBPyConnection:
    if not DUCKDB_PATH.exists():
        raise FileNotFoundError(
            f"DuckDB warehouse not found at {DUCKDB_PATH}. Run Phase 2–5 pipelines first."
        )
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    con.execute("SET TimeZone = 'Asia/Kolkata';")
    return con


@st.cache_data(ttl=300, show_spinner=False)
def load_filter_options() -> dict[str, Any]:
    """Load available dates, cities, stores, and default post-launch range."""
    with _connect_ro() as con:
        min_dt, max_dt = con.execute(
            "SELECT MIN(order_date), MAX(order_date) FROM orders_delivered_clean"
        ).fetchone()
        stores_df = con.execute(
            "SELECT store_id, city, night_enabled FROM stores_clean ORDER BY city, store_id"
        ).df()
    return {
        "min_date": pd.to_datetime(min_dt).date(),
        "max_date": pd.to_datetime(max_dt).date(),
        "post_launch_start": date(2026, 9, 28),
        "cities": sorted(stores_df["city"].unique().tolist()),
        "stores_df": stores_df,
    }


@st.cache_data(ttl=300, show_spinner=False)
def load_json_report(filename: str) -> dict[str, Any]:
    """Load a validated JSON report from reports/."""
    path = REPORTS_DIR / filename
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(ttl=300, show_spinner=False)
def load_csv_report(filename: str) -> pd.DataFrame:
    """Load a validated CSV report from reports/."""
    return pd.read_csv(REPORTS_DIR / filename)


@st.cache_data(ttl=300, show_spinner=False)
def load_md_report(filename: str) -> str:
    """Load a Markdown validation/audit report from reports/."""
    return (REPORTS_DIR / filename).read_text(encoding="utf-8")


@st.cache_data(ttl=300, show_spinner=False)
def load_business_questions_table() -> pd.DataFrame:
    """Load official 12 answers from DuckDB business_questions_answers table."""
    with _connect_ro() as con:
        return con.execute("SELECT * FROM business_questions_answers ORDER BY CAST(SUBSTR(question_id, 2) AS INTEGER)").df()


@st.cache_data(ttl=300, show_spinner=False)
def load_cost_sheet() -> dict[str, Any]:
    """Load official parameters from data/raw/cost_sheet.json (read-only)."""
    return json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))


@st.cache_data(ttl=300, show_spinner=False)
def load_order_unit_economics() -> pd.DataFrame:
    """Load full cleaned order_unit_economics table once for fast cached slicing."""
    with _connect_ro() as con:
        return con.execute(
            """
            SELECT
                order_id, customer_id, store_id, city, night_enabled_store,
                order_date, order_hour, week_number, is_night, day_night_band,
                is_post_launch, launch_period, experiment_group,
                promised_minutes, delivered_minutes, is_on_time,
                has_refund, gross_gmv, refund_amount, net_gmv, discount, delivery_fee,
                net_revenue_scenario_a, rider_cost, packaging_cost, variable_cost,
                allocated_store_cost, contribution_before_store_a
            FROM order_unit_economics
            """
        ).df()


@st.cache_data(ttl=300, show_spinner=False)
def load_store_night_calendar() -> pd.DataFrame:
    """Load complete 896-row night_store_calendar (preserves zero-order store-nights)."""
    with _connect_ro() as con:
        return con.execute("SELECT * FROM night_store_calendar ORDER BY night_date, store_id").df()


@st.cache_data(ttl=300, show_spinner=False)
def load_store_night_profitability() -> pd.DataFrame:
    """Load precomputed 896-row store_night_profitability table."""
    with _connect_ro() as con:
        return con.execute("SELECT * FROM store_night_profitability ORDER BY night_date, store_id").df()


@st.cache_data(ttl=300, show_spinner=False)
def load_experiment_user_metrics() -> pd.DataFrame:
    """Load full 42,000-row customer-level ITT table."""
    with _connect_ro() as con:
        return con.execute("SELECT * FROM experiment_user_metrics").df()


@st.cache_data(ttl=300, show_spinner=False)
def load_data_quality_overview() -> dict[str, Any]:
    """Load raw-to-clean lineage & validation metrics from DuckDB + JSON."""
    cleaning = load_json_report("cleaning_summary.json")
    profile = load_json_report("profile_summary.json")
    with _connect_ro() as con:
        excl_counts = con.execute(
            "SELECT exclusion_reason, COUNT(*) AS rows FROM orders_excluded_audit GROUP BY 1 ORDER BY 2 DESC"
        ).df()
    return {
        "cleaning": cleaning,
        "profile": profile,
        "exclusion_counts": excl_counts,
    }


def filter_orders_df(df: pd.DataFrame, filters: DashboardFilters) -> pd.DataFrame:
    """Filter order_unit_economics consistently using DashboardFilters."""
    od = pd.to_datetime(df["order_date"]).dt.date
    mask = (od >= filters.start_date) & (od <= filters.end_date)
    if filters.cities:
        mask &= df["city"].isin(filters.cities)
    if filters.stores:
        mask &= df["store_id"].isin(filters.stores)
    if filters.day_night_band in ("night", "day"):
        mask &= df["day_night_band"] == filters.day_night_band
    return df.loc[mask].copy()


def filter_calendar_df(cal_df: pd.DataFrame, filters: DashboardFilters) -> pd.DataFrame:
    """Filter night_store_calendar independently so zero-order store-nights are never dropped."""
    if filters.day_night_band == "day":
        return cal_df.iloc[0:0].copy()
    nd = pd.to_datetime(cal_df["night_date"]).dt.date
    mask = (nd >= filters.start_date) & (nd <= filters.end_date)
    if filters.cities:
        mask &= cal_df["city"].isin(filters.cities)
    if filters.stores:
        mask &= cal_df["store_id"].isin(filters.stores)
    return cal_df.loc[mask].copy()


def summarize_slice(
    orders_df: pd.DataFrame,
    cal_df: pd.DataFrame,
    refund_scenario: str = "A",
) -> dict[str, Any]:
    """Compute consistent, exact aggregate metrics for any filtered slice & refund scenario."""
    rf = REFUND_FACTORS.get(refund_scenario, 0.0)
    n_orders = int(len(orders_df))
    fixed_cost = float(cal_df["fixed_store_night_cost_inr"].sum())
    store_nights = int(len(cal_df))
    zero_order_nights = int(cal_df["has_zero_orders"].sum()) if store_nights else 0

    gross_gmv = float(orders_df["gross_gmv"].sum())
    refund_amount = float(orders_df["refund_amount"].sum())
    net_gmv = gross_gmv - refund_amount
    discounts = float(orders_df["discount"].sum())
    delivery_fees = float(orders_df["delivery_fee"].sum())
    net_rev_a = float(orders_df["net_revenue_scenario_a"].sum())
    net_rev = net_rev_a - rf * refund_amount

    rider_costs = float(orders_df["rider_cost"].sum())
    packaging_costs = float(orders_df["packaging_cost"].sum())
    variable_costs = rider_costs + packaging_costs

    cm_before = net_rev - variable_costs
    cm_after = cm_before - fixed_cost

    aov = (gross_gmv / n_orders) if n_orders > 0 else None
    cm_before_per_order = (cm_before / n_orders) if n_orders > 0 else None
    cm_after_per_order = (cm_after / n_orders) if n_orders > 0 else None
    cm_pct_net_rev = (cm_after / net_rev * 100.0) if net_rev != 0.0 else None
    refund_rate_pct = (refund_amount / gross_gmv * 100.0) if gross_gmv > 0.0 else None
    refund_incidence_pct = (float(orders_df["has_refund"].sum()) / n_orders * 100.0) if n_orders > 0 else None

    valid_sla = orders_df.loc[orders_df["delivered_minutes"].notna() & orders_df["promised_minutes"].notna()]
    on_time_pct = (
        float((valid_sla["delivered_minutes"] <= valid_sla["promised_minutes"]).mean() * 100.0)
        if len(valid_sla) > 0
        else None
    )
    avg_minutes = float(valid_sla["delivered_minutes"].mean()) if len(valid_sla) > 0 else None
    avg_promised = float(valid_sla["promised_minutes"].mean()) if len(valid_sla) > 0 else None

    return {
        "orders": n_orders,
        "store_nights": store_nights,
        "zero_order_nights": zero_order_nights,
        "gross_gmv": gross_gmv,
        "refund_amount": refund_amount,
        "net_gmv": net_gmv,
        "discounts": discounts,
        "delivery_fees": delivery_fees,
        "net_revenue_a": net_rev_a,
        "net_revenue": net_rev,
        "refund_deduction": rf * refund_amount,
        "rider_costs": rider_costs,
        "packaging_costs": packaging_costs,
        "variable_costs": variable_costs,
        "fixed_store_costs": fixed_cost,
        "cm_before_store": cm_before,
        "cm_after_store": cm_after,
        "aov_gross_gmv": aov,
        "cm_before_per_order": cm_before_per_order,
        "cm_after_per_order": cm_after_per_order,
        "cm_pct_net_rev": cm_pct_net_rev,
        "refund_rate_pct": refund_rate_pct,
        "refund_incidence_pct": refund_incidence_pct,
        "on_time_pct": on_time_pct,
        "avg_delivered_minutes": avg_minutes,
        "avg_promised_minutes": avg_promised,
    }


def load_simulator_baseline_inputs() -> SimulatorInputs:
    """Build baseline SimulatorInputs directly from validated Phase 3 night totals."""
    ue = load_order_unit_economics()
    cal = load_store_night_calendar()
    cost_sheet = load_cost_sheet()

    night = ue.loc[ue["is_post_launch"] & ue["is_night"]]
    n_ord = len(night)
    n_sn = len(cal)
    return SimulatorInputs(
        orders_per_store_night=n_ord / n_sn,
        avg_basket_gmv=float(night["gross_gmv"].sum()) / n_ord,
        avg_delivery_fee=float(night["delivery_fee"].sum()) / n_ord,
        avg_discount_per_order=float(night["discount"].sum()) / n_ord,
        rider_cost_per_order=float(night["rider_cost"].sum()) / n_ord,
        packaging_cost_per_order=float(night["packaging_cost"].sum()) / n_ord,
        fixed_cost_per_store_night=float(cal["fixed_store_night_cost_inr"].sum()) / n_sn,
        operating_store_nights=n_sn,
        refund_rate_pct=(float(night["refund_amount"].sum()) / float(night["gross_gmv"].sum())) * 100.0,
        refund_scenario="A",
        gross_margin_rate=float(cost_sheet["gross_margin_on_goods"]),
    )


def render_sidebar_filters(
    show_band: bool = True,
    show_scenario: bool = True,
    show_store: bool = True,
    default_post_launch: bool = True,
    note: str | None = None,
) -> DashboardFilters:
    """Render shared midnight sidebar controls and return DashboardFilters."""
    opts = load_filter_options()
    stores_df: pd.DataFrame = opts["stores_df"]

    with st.sidebar:
        st.markdown("### 🦉 NightOwl Intelligence")
        st.caption("Night Delivery Profitability & Decision Intelligence")
        st.divider()

        start_default = opts["post_launch_start"] if default_post_launch else opts["min_date"]
        dr = st.date_input(
            "Date range (IST)",
            value=(start_default, opts["max_date"]),
            min_value=opts["min_date"],
            max_value=opts["max_date"],
        )
        if isinstance(dr, tuple) and len(dr) == 2:
            s_dt, e_dt = dr
        else:
            s_dt, e_dt = start_default, opts["max_date"]

        sel_cities = st.multiselect(
            "Cities",
            options=opts["cities"],
            default=opts["cities"],
        )
        if not sel_cities:
            sel_cities = opts["cities"]

        if show_store:
            avail_stores = stores_df.loc[stores_df["city"].isin(sel_cities), "store_id"].tolist()
            sel_stores = st.multiselect(
                "Stores (optional subset)",
                options=avail_stores,
                default=[],
                help="Leave empty to include all stores in selected cities.",
            )
        else:
            sel_stores = []

        if show_band:
            band = st.radio(
                "Day / Night band",
                options=["all", "night", "day"],
                format_func=lambda x: {"all": "All hours", "night": "Night (00:00–03:59 IST)", "day": "Day (04:00–23:59 IST)"}[x],
                index=0,
            )
        else:
            band = "all"

        if show_scenario:
            scen = st.selectbox(
                "Refund scenario",
                options=["A", "B", "C"],
                format_func=lambda k: SCENARIO_LABELS[k],
                index=0,
            )
        else:
            scen = "A"

        if note:
            st.info(note)

        st.divider()
        st.caption("Read-only DuckDB · Raw SHA-256 verified · CM ≠ company net profit")

    return DashboardFilters(
        start_date=s_dt,
        end_date=e_dt,
        cities=tuple(sel_cities),
        stores=tuple(sel_stores),
        day_night_band=band,
        refund_scenario=scen,
    )

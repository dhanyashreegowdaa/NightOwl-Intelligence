"""Unit and integration tests for Phase 3 unit economics & break-even calculations."""

from __future__ import annotations

import math
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from src.unit_economics import build_static_sensitivity_scenarios, compute_break_even_orders


ROOT_DIR = Path(__file__).resolve().parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"


@pytest.fixture(scope="module")
def db_con() -> duckdb.DuckDBPyConnection:
    assert DUCKDB_PATH.exists(), "Run Phase 2 and Phase 3 pipelines first."
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    con.execute("SET TimeZone = 'Asia/Kolkata';")
    yield con
    con.close()


# --- Synthetic unit tests ---

def test_break_even_positive_zero_and_negative_contribution() -> None:
    assert compute_break_even_orders(2300.0, 50.0) == 46
    assert compute_break_even_orders(2300.0, 49.0) == math.ceil(2300.0 / 49.0)  # 47
    assert compute_break_even_orders(2300.0, 0.0) is None
    assert compute_break_even_orders(2300.0, -12.5) is None


def test_static_sensitivity_scenarios_arithmetic_and_flags() -> None:
    rows = build_static_sensitivity_scenarios(
        total_night_orders=100,
        total_store_nights=10,
        total_gross_gmv=50000.0,
        total_discounts=5000.0,
        total_delivery_fees=1500.0,
        total_variable_costs=6500.0,  # 58 + 7 = 65/order
        total_fixed_store_cost=23000.0,
        gross_margin_rate=0.22,
    )
    assert all(r["is_static_non_causal"] is True for r in rows)
    base = next(r for r in rows if r["lever"] == "BASELINE")
    # 0.22 * (50000 - 5000) + 1500 = 9900 + 1500 = 11400
    assert base["net_revenue_inr"] == 11400.0
    assert base["cm_before_store_inr"] == 4900.0
    assert base["cm_after_store_inr"] == -18100.0
    assert base["is_profitable"] is False

    vol30 = next(r for r in rows if r["scenario"] == "Volume +30%")
    assert vol30["assumed_orders"] == 130.0
    assert vol30["cm_before_store_inr"] == pytest.approx(4900.0 * 1.3, rel=1e-6)


def test_zero_order_store_night_preservation_in_sql_logic() -> None:
    con = duckdb.connect(":memory:")
    con.execute("""
        CREATE TABLE cal (store_id VARCHAR, night_date DATE, fixed_cost DOUBLE);
        INSERT INTO cal VALUES ('S1', DATE '2026-09-28', 2300.0), ('S1', DATE '2026-09-29', 2300.0);
        CREATE TABLE ord (store_id VARCHAR, night_date DATE, rev DOUBLE, var_cost DOUBLE);
        INSERT INTO ord VALUES ('S1', DATE '2026-09-28', 200.0, 65.0);
    """)
    total_cm = con.execute("""
        SELECT SUM(COALESCE(o.rev - o.var_cost, 0.0) - c.fixed_cost)
        FROM cal c LEFT JOIN (SELECT store_id, night_date, SUM(rev) AS rev, SUM(var_cost) AS var_cost FROM ord GROUP BY 1,2) o
        ON c.store_id = o.store_id AND c.night_date = o.night_date
    """).fetchone()[0]
    con.close()
    assert total_cm == pytest.approx((200.0 - 65.0) - 4600.0)


# --- Live DuckDB warehouse tests ---

def test_official_revenue_rider_and_packaging_formulas(db_con: duckdb.DuckDBPyConnection) -> None:
    bad = db_con.execute("""
        SELECT COUNT(*) FROM order_unit_economics o
        JOIN cost_rider_by_hour_clean h ON o.order_hour = h.hour
        WHERE ABS(o.net_revenue_scenario_a - (0.22 * (o.gross_gmv - o.discount) + o.delivery_fee)) > 1e-6
           OR ABS(o.rider_cost - h.rider_cost_per_order) > 1e-9
           OR ABS(o.packaging_cost - 7.0) > 1e-9
    """).fetchone()[0]
    assert bad == 0


def test_fixed_cost_isolation_and_exact_reconciliation(db_con: duckdb.DuckDBPyConnection) -> None:
    leaked = db_con.execute(
        "SELECT COUNT(*) FROM order_unit_economics WHERE (NOT is_post_launch OR NOT is_night) AND allocated_store_cost <> 0.0"
    ).fetchone()[0]
    assert leaked == 0

    expected = 896 * 2300.0
    for q in [
        "SELECT SUM(fixed_store_night_cost_inr) FROM night_store_calendar",
        "SELECT SUM(allocated_store_cost) FROM order_unit_economics",
        "SELECT SUM(fixed_store_cost) FROM store_night_profitability",
        "SELECT SUM(allocated_store_costs) FROM city_profitability",
        "SELECT SUM(allocated_store_costs) FROM hourly_profitability",
        "SELECT SUM(allocated_store_costs) FROM weekly_profitability",
    ]:
        val = float(db_con.execute(q).fetchone()[0])
        assert val == pytest.approx(expected, abs=1e-4), f"Failed fixed cost sum for {q}"


def test_zero_row_multiplication_and_refund_reconciliation(db_con: duckdb.DuckDBPyConnection) -> None:
    ue_cnt, ue_uniq = db_con.execute("SELECT COUNT(*), COUNT(DISTINCT order_id) FROM order_unit_economics").fetchone()
    rec_cnt = db_con.execute("SELECT COUNT(*) FROM orders_reconciled").fetchone()[0]
    assert ue_cnt == ue_uniq == rec_cnt == 316981

    ue_ref = float(db_con.execute("SELECT SUM(refund_amount) FROM order_unit_economics").fetchone()[0])
    tx_ref = float(db_con.execute("SELECT SUM(refund_amount) FROM refund_transactions").fetchone()[0])
    assert ue_ref == pytest.approx(tx_ref, abs=0.01)


def test_day_night_and_launch_boundaries(db_con: duckdb.DuckDBPyConnection) -> None:
    bad = db_con.execute("""
        SELECT COUNT(*) FROM order_unit_economics
        WHERE is_night <> (order_hour IN (0, 1, 2, 3))
           OR is_post_launch <> (created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30')
    """).fetchone()[0]
    assert bad == 0


def test_weighted_average_and_aggregate_reconciliation(db_con: duckdb.DuckDBPyConnection) -> None:
    ord_cm = float(db_con.execute("SELECT SUM(contribution_after_store_a) FROM order_unit_economics WHERE is_post_launch").fetchone()[0])
    city_cm = float(db_con.execute("SELECT SUM(total_cm_after_store_a) FROM city_profitability").fetchone()[0])
    hr_cm = float(db_con.execute("SELECT SUM(total_cm_after_store_a) FROM hourly_profitability").fetchone()[0])
    wk_cm = float(db_con.execute("SELECT SUM(total_cm_after_store_a) FROM weekly_profitability WHERE launch_period = 'post_launch'").fetchone()[0])
    assert city_cm == pytest.approx(ord_cm, abs=0.01)
    assert hr_cm == pytest.approx(ord_cm, abs=0.01)
    assert wk_cm == pytest.approx(ord_cm, abs=0.01)

    # Confirm break_even OVERALL matches exact weighted average, not unweighted store average
    overall_cm = float(db_con.execute("SELECT avg_cm_before_store_per_order_a FROM break_even_analysis WHERE level_type = 'OVERALL'").fetchone()[0])
    direct_cm = float(db_con.execute("SELECT SUM(contribution_before_store_a) / COUNT(*) FROM order_unit_economics WHERE is_post_launch AND is_night").fetchone()[0])
    assert overall_cm == pytest.approx(direct_cm, abs=1e-6)


def test_contribution_scenarios_and_break_even_status(db_con: duckdb.DuckDBPyConnection) -> None:
    bad_sc = db_con.execute("""
        SELECT COUNT(*) FROM order_unit_economics
        WHERE ABS(contribution_after_store_b - (contribution_after_store_a - 0.22 * refund_amount)) > 1e-6
           OR ABS(contribution_after_store_c - (contribution_after_store_a - refund_amount)) > 1e-6
    """).fetchone()[0]
    assert bad_sc == 0

    be_df = db_con.execute("SELECT avg_cm_before_store_per_order_a, break_even_orders_per_store_night, break_even_status FROM break_even_analysis").df()
    for _, row in be_df.iterrows():
        if row["avg_cm_before_store_per_order_a"] <= 0:
            assert pd.isna(row["break_even_orders_per_store_night"])
            assert row["break_even_status"] == "UNATTAINABLE_NON_POSITIVE_CONTRIBUTION"
        else:
            assert row["break_even_status"] == "ATTAINABLE"
            assert int(row["break_even_orders_per_store_night"]) >= 1

"""Unit and integration tests for Phase 5 official 12 business questions."""

from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import pandas as pd
import pytest


ROOT_DIR = Path(__file__).resolve().parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"
SQL_BQ_DIR = ROOT_DIR / "sql" / "business_questions"
REPORTS_DIR = ROOT_DIR / "reports"


@pytest.fixture(scope="module")
def db_con() -> duckdb.DuckDBPyConnection:
    assert DUCKDB_PATH.exists(), "Run Phases 2-5 first."
    prev = Path.cwd()
    os.chdir(ROOT_DIR)
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    con.execute("SET TimeZone = 'Asia/Kolkata';")
    yield con
    con.close()
    os.chdir(prev)


def test_all_12_sql_files_exist_and_execute(db_con: duckdb.DuckDBPyConnection) -> None:
    sql_files = sorted(SQL_BQ_DIR.glob("q*.sql"))
    assert len(sql_files) == 12
    for sf in sql_files:
        df = db_con.execute(sf.read_text(encoding="utf-8")).df()
        assert len(df) >= 1, f"{sf.name} returned zero rows"


def test_q01_to_q05_answers_and_boundaries(db_con: duckdb.DuckDBPyConnection) -> None:
    q1 = db_con.execute((SQL_BQ_DIR / "q01_total_delivered_orders.sql").read_text(encoding="utf-8")).df().iloc[0]
    assert int(q1["total_delivered_orders"]) == int(q1["unique_delivered_order_ids"]) == 316981

    q2 = db_con.execute((SQL_BQ_DIR / "q02_net_gmv_by_city.sql").read_text(encoding="utf-8")).df()
    assert len(q2) == 4
    assert list(q2["net_gmv"]) == sorted(list(q2["net_gmv"]), reverse=True)

    q3 = db_con.execute((SQL_BQ_DIR / "q03_night_order_share.sql").read_text(encoding="utf-8")).df().iloc[0]
    assert int(q3["night_orders"]) + int(q3["day_orders"]) == int(q3["total_post_launch_orders"])
    assert 0.0 < float(q3["night_order_share_pct"]) < 100.0

    q4 = db_con.execute((SQL_BQ_DIR / "q04_average_order_value.sql").read_text(encoding="utf-8")).df()
    assert set(q4["day_night_band"]) == {"night", "day"}
    for _, row in q4.iterrows():
        assert float(row["order_weighted_aov_gmv"]) == pytest.approx(float(row["total_gross_gmv"]) / int(row["delivered_orders"]))

    q5 = db_con.execute((SQL_BQ_DIR / "q05_on_time_delivery.sql").read_text(encoding="utf-8")).df()
    assert int(q5["missing_promised_minutes_orders"].sum()) == 0
    assert int(q5["missing_delivered_minutes_orders"].sum()) == 0
    assert (q5["on_time_pct"].between(0.0, 100.0)).all()


def test_q06_to_q12_answers_and_reconciliation(db_con: duckdb.DuckDBPyConnection) -> None:
    q6 = db_con.execute((SQL_BQ_DIR / "q06_contribution_margin.sql").read_text(encoding="utf-8")).df()
    n6 = q6.loc[q6["day_night_band"] == "night"].iloc[0]
    d6 = q6.loc[q6["day_night_band"] == "day"].iloc[0]
    assert int(n6["store_nights"]) == 896
    assert float(n6["allocated_store_costs"]) == pytest.approx(896 * 2300.0)
    assert float(d6["allocated_store_costs"]) == 0.0
    assert float(n6["cm_per_order_a"]) < 0.0
    assert float(d6["cm_per_order_a"]) > 0.0

    q7 = db_con.execute((SQL_BQ_DIR / "q07_worst_city.sql").read_text(encoding="utf-8")).df()
    assert len(q7) == 4
    assert list(q7["cm_per_order_a"]) == sorted(list(q7["cm_per_order_a"]))

    q8 = db_con.execute((SQL_BQ_DIR / "q08_night_repeat_rate.sql").read_text(encoding="utf-8")).df().iloc[0]
    assert int(q8["repeat_night_customers_2plus"]) + int(q8["one_time_night_customers"]) == int(q8["night_customers_1plus"])
    assert 0.0 <= float(q8["night_repeat_rate_pct"]) <= 100.0

    q9 = db_con.execute((SQL_BQ_DIR / "q09_refund_rate.sql").read_text(encoding="utf-8")).df()
    assert set(q9["day_night_band"]) == {"night", "day"}
    assert (q9["refund_rate_gmv_pct"].between(0.0, 100.0)).all()

    q10 = db_con.execute((SQL_BQ_DIR / "q10_duplicates_removed.sql").read_text(encoding="utf-8")).df().iloc[0]
    assert int(q10["exact_duplicate_rows_removed"]) + int(q10["semantic_duplicate_rows_removed"]) == int(q10["total_duplicate_order_rows_removed"])
    assert int(q10["total_duplicate_order_rows_removed"]) == 3702

    q11 = db_con.execute((SQL_BQ_DIR / "q11_raw_utc_rows.sql").read_text(encoding="utf-8")).df().iloc[0]
    assert int(q11["raw_utc_timestamp_rows"]) == int(q11["raw_legacy_pos_rows"]) == 102224
    assert int(q11["utc_non_legacy_pos_mismatch_rows"]) == 0
    assert int(q11["non_utc_legacy_pos_mismatch_rows"]) == 0
    assert int(q11["raw_utc_timestamp_rows"]) + int(q11["raw_ist_naive_rows"]) == int(q11["total_raw_rows"])

    q12 = db_con.execute((SQL_BQ_DIR / "q12_experiment_lift.sql").read_text(encoding="utf-8")).df().iloc[0]
    assert int(q12["control_assigned_users"]) == 20902
    assert int(q12["free_delivery_assigned_users"]) == 21098
    assert float(q12["relative_lift_pct"]) == pytest.approx(
        (float(q12["free_delivery_night_orders_per_user"]) - float(q12["control_night_orders_per_user"]))
        / float(q12["control_night_orders_per_user"]) * 100.0,
        rel=1e-9,
    )


def test_synthetic_edge_cases_sql_patterns() -> None:
    con = duckdb.connect(":memory:")
    # Zero denominator returns NULL safely; exact 00:00 vs 04:00 & launch boundary; 1 vs 2 night orders
    con.execute("""
        CREATE TABLE orders (order_id VARCHAR, customer_id VARCHAR, ts TIMESTAMPTZ, gross_gmv DOUBLE, refund_amt DOUBLE);
        INSERT INTO orders VALUES
            ('A', 'C1', TIMESTAMPTZ '2026-09-27 23:59:59+05:30', 100.0, 0.0),  -- pre-launch
            ('B', 'C1', TIMESTAMPTZ '2026-09-28 00:00:00+05:30', 200.0, 50.0), -- launch night #1
            ('C', 'C1', TIMESTAMPTZ '2026-09-28 03:59:59+05:30', 300.0, 0.0),  -- launch night #2 (repeat!)
            ('D', 'C2', TIMESTAMPTZ '2026-09-28 04:00:00+05:30', 400.0, 0.0),  -- launch day (NOT night!)
            ('E', 'C3', TIMESTAMPTZ '2026-09-29 01:00:00+05:30', 500.0, 0.0);  -- 1 night order only
    """)
    post_night_cnt, repeat_pct, safe_zero_div = con.execute("""
        WITH tagged AS (
            SELECT *,
                (ts >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30') AS is_post,
                (EXTRACT(HOUR FROM (ts AT TIME ZONE 'Asia/Kolkata')) IN (0,1,2,3)) AS is_night
            FROM orders
        ),
        cust AS (
            SELECT customer_id, COUNT(*) AS n
            FROM tagged WHERE is_post AND is_night GROUP BY 1
        )
        SELECT
            (SELECT COUNT(*) FROM tagged WHERE is_post AND is_night),
            (SELECT SUM(CASE WHEN n >= 2 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0) FROM cust),
            (10.0 / NULLIF(0, 0))
    """).fetchone()
    con.close()
    assert post_night_cnt == 3
    assert repeat_pct == pytest.approx(50.0)  # C1 has 2, C3 has 1 -> 1/2 = 50%
    assert safe_zero_div is None


def test_generated_answer_table_artifacts() -> None:
    summary = json.loads((REPORTS_DIR / "business_questions_summary.json").read_text(encoding="utf-8"))
    assert summary["question_count"] == 12
    assert all(a["validation_status"] == "PASS" for a in summary["answers"])
    md_text = (REPORTS_DIR / "business_questions_answer_table.md").read_text(encoding="utf-8")
    assert "```sql" in md_text
    assert md_text.count("```sql") == 12

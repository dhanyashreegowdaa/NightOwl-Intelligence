"""Integration tests validating real Phase 2 processed Parquet & DuckDB outputs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd
import pytest


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"
DUCKDB_PATH = PROCESSED_DIR / "nightowl.duckdb"


@pytest.fixture(scope="module")
def db_con() -> duckdb.DuckDBPyConnection:
    assert DUCKDB_PATH.exists(), f"Missing {DUCKDB_PATH}; run src/clean_data.py first."
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    con.execute("SET TimeZone = 'Asia/Kolkata';")
    yield con
    con.close()


def test_raw_files_unchanged() -> None:
    summary = json.loads((REPORTS_DIR / "cleaning_summary.json").read_text(encoding="utf-8"))
    for fname, expected_hash in summary["raw_sha256_manifest"].items():
        actual = hashlib.sha256((RAW_DIR / fname).read_bytes()).hexdigest()
        assert actual == expected_hash, f"Raw file modified: {fname}"


def test_exact_duplicate_and_test_removal(db_con: duckdb.DuckDBPyConnection) -> None:
    exact_cnt = db_con.execute(
        "SELECT COUNT(*) FROM orders_excluded_audit WHERE exclusion_reason = 'exact_duplicate_all_15_columns'"
    ).fetchone()[0]
    sem_cnt = db_con.execute(
        "SELECT COUNT(*) FROM orders_excluded_audit WHERE exclusion_reason = 'semantic_duplicate_city_or_tz_variant'"
    ).fetchone()[0]
    test_cnt = db_con.execute(
        "SELECT COUNT(*) FROM orders_excluded_audit WHERE exclusion_reason = 'is_test_true_qa_order'"
    ).fetchone()[0]
    deliv_bad = db_con.execute(
        "SELECT COUNT(*) FROM orders_delivered_clean WHERE customer_id = 'C_TEST_QA' OR status <> 'DELIVERED'"
    ).fetchone()[0]
    assert exact_cnt == 1133
    assert sem_cnt == 2569
    assert test_cnt == 900
    assert deliv_bad == 0


def test_unique_delivered_order_ids_and_one_row_per_order(db_con: duckdb.DuckDBPyConnection) -> None:
    d_cnt, d_uniq = db_con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT order_id) FROM orders_delivered_clean"
    ).fetchone()
    r_cnt, r_uniq = db_con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT order_id) FROM orders_reconciled"
    ).fetchone()
    assert d_cnt == d_uniq == r_cnt == r_uniq == 316981


def test_city_standardization(db_con: duckdb.DuckDBPyConnection) -> None:
    bad = db_con.execute(
        """
        SELECT COUNT(*) FROM orders_delivered_clean
        WHERE city NOT IN ('Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad')
        """
    ).fetchone()[0]
    assert bad == 0


def test_ist_conversion_boundaries_and_window(db_con: duckdb.DuckDBPyConnection) -> None:
    mismatch = db_con.execute(
        """
        SELECT COUNT(*) FROM orders_delivered_clean
        WHERE EXTRACT(HOUR FROM (created_at_ist AT TIME ZONE 'Asia/Kolkata')) <> order_hour
           OR CAST(created_at_ist AT TIME ZONE 'Asia/Kolkata' AS DATE) <> order_date
           OR (is_night <> (order_hour IN (0, 1, 2, 3)))
           OR (is_post_launch <> (created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'))
           OR created_at_ist < TIMESTAMPTZ '2026-08-03 00:00:00+05:30'
           OR created_at_ist >= TIMESTAMPTZ '2026-11-23 00:00:00+05:30'
        """
    ).fetchone()[0]
    assert mismatch == 0


def test_refund_reconciliation_and_monetary_totals(db_con: duckdb.DuckDBPyConnection) -> None:
    orphans, exceeds, bad_amt = db_con.execute(
        """
        SELECT
            SUM(CASE WHEN is_orphan_refund THEN 1 ELSE 0 END),
            SUM(CASE WHEN exceeds_parent_gmv THEN 1 ELSE 0 END),
            SUM(CASE WHEN refund_amount <= 0 THEN 1 ELSE 0 END)
        FROM refund_transactions
        """
    ).fetchone()
    assert orphans == 0
    assert exceeds == 0
    assert bad_amt == 0

    tx_cnt, tx_sum = db_con.execute(
        "SELECT COUNT(*), ROUND(SUM(refund_amount), 2) FROM refund_transactions"
    ).fetchone()
    rec_cnt, rec_sum, rec_gross, rec_net = db_con.execute(
        """
        SELECT SUM(refund_count), ROUND(SUM(refund_amount), 2),
               ROUND(SUM(gross_gmv), 2), ROUND(SUM(net_gmv), 2)
        FROM orders_reconciled
        """
    ).fetchone()
    assert tx_cnt == rec_cnt == 10005
    assert abs(float(tx_sum) - float(rec_sum)) < 0.01
    assert abs((float(rec_gross) - float(rec_sum)) - float(rec_net)) < 0.05


def test_foreign_keys_and_no_join_multiplication(db_con: duckdb.DuckDBPyConnection) -> None:
    deliv_cnt = db_con.execute("SELECT COUNT(*) FROM orders_reconciled").fetchone()[0]
    joined_cnt = db_con.execute(
        """
        SELECT COUNT(*)
        FROM orders_reconciled o
        JOIN customers_clean c ON o.customer_id = c.customer_id
        JOIN stores_clean s ON o.store_id = s.store_id
        JOIN riders_clean r ON o.rider_id = r.rider_id
        JOIN experiment_assignments_clean e ON o.customer_id = e.customer_id
        JOIN cost_rider_by_hour_clean h ON o.order_hour = h.hour
        """
    ).fetchone()[0]
    assert joined_cnt == deliv_cnt


def test_experiment_assignment_uniqueness_and_zero_order_users(db_con: duckdb.DuckDBPyConnection) -> None:
    cnt, uniq, zero_users = db_con.execute(
        """
        SELECT COUNT(*), COUNT(DISTINCT customer_id),
               SUM(CASE WHEN NOT has_any_delivered_order THEN 1 ELSE 0 END)
        FROM experiment_assignments_clean
        """
    ).fetchone()
    assert cnt == uniq == 42000
    assert zero_users > 0


def test_store_night_calendar_and_rider_cost_coverage(db_con: duckdb.DuckDBPyConnection) -> None:
    cal_cnt, cal_cost = db_con.execute(
        "SELECT COUNT(*), ROUND(SUM(fixed_store_night_cost_inr), 2) FROM night_store_calendar"
    ).fetchone()
    assert cal_cnt == 896
    assert abs(float(cal_cost) - (896 * 2300.0)) < 0.01

    rc_cnt, rc_min, rc_max = db_con.execute(
        "SELECT COUNT(*), MIN(hour), MAX(hour) FROM cost_rider_by_hour_clean"
    ).fetchone()
    assert (rc_cnt, rc_min, rc_max) == (24, 0, 23)


def test_raw_to_cleaned_row_reconciliation(db_con: duckdb.DuckDBPyConnection) -> None:
    raw_len = len(pd.read_csv(RAW_DIR / "orders.csv", dtype=str, keep_default_na=False))
    deliv_len = db_con.execute("SELECT COUNT(*) FROM orders_delivered_clean").fetchone()[0]
    ref_len = db_con.execute("SELECT COUNT(*) FROM refund_transactions").fetchone()[0]
    excl_len = db_con.execute("SELECT COUNT(*) FROM orders_excluded_audit").fetchone()[0]
    assert (deliv_len + ref_len + excl_len) == raw_len

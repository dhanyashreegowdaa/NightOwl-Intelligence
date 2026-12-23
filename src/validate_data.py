"""Independent Phase 2 validation script for NightOwl Intelligence.

Validates processed Parquet files, data/processed/nightowl.duckdb, raw file
integrity, foreign keys, DuckDB timezone consistency, monetary reconciliation,
experiment denominator preservation, and store-night calendar completeness.

Writes reports/validation_results.md and exits non-zero if any check fails.

Usage (from repository root, inside .venv):
    python src/validate_data.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"
DUCKDB_PATH = PROCESSED_DIR / "nightowl.duckdb"

EXPECTED_TABLES = [
    "orders_delivered_clean",
    "refund_transactions",
    "orders_reconciled",
    "customers_clean",
    "stores_clean",
    "riders_clean",
    "experiment_assignments_clean",
    "cost_rider_by_hour_clean",
    "night_store_calendar",
    "orders_excluded_audit",
]


def check_result(
    results: list[dict[str, Any]],
    check_id: str,
    description: str,
    passed: bool,
    actual: Any,
    expected: Any,
) -> None:
    """Append one structured validation result."""
    results.append(
        {
            "check_id": check_id,
            "description": description,
            "status": "PASS" if passed else "FAIL",
            "actual": str(actual),
            "expected": str(expected),
        }
    )


def run_validations() -> tuple[list[dict[str, Any]], bool]:
    """Execute all Phase 2 integrity and reconciliation checks."""
    results: list[dict[str, Any]] = []

    if not DUCKDB_PATH.exists():
        raise FileNotFoundError(f"DuckDB database not found: {DUCKDB_PATH}")

    summary = json.loads((REPORTS_DIR / "cleaning_summary.json").read_text(encoding="utf-8"))
    raw_manifest = summary["raw_sha256_manifest"]

    # 1. Raw file integrity (9/9 SHA-256)
    import hashlib

    mismatches = []
    for fname, exp_hash in sorted(raw_manifest.items()):
        actual_hash = hashlib.sha256((RAW_DIR / fname).read_bytes()).hexdigest()
        if actual_hash != exp_hash:
            mismatches.append(fname)
    check_result(
        results,
        "VAL-01",
        "All 9 original files in data/raw/ remain unchanged (SHA-256)",
        len(mismatches) == 0,
        f"{len(raw_manifest) - len(mismatches)}/{len(raw_manifest)} matched",
        "9/9 matched",
    )

    # 2. All 10 Parquet files exist and match DuckDB table row counts
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        con.execute("SET TimeZone = 'Asia/Kolkata';")
        db_tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
        missing_tables = [t for t in EXPECTED_TABLES if t not in db_tables]
        check_result(
            results,
            "VAL-02",
            "All 10 expected tables exist in DuckDB",
            len(missing_tables) == 0,
            f"missing={missing_tables}",
            "missing=[]",
        )

        parquet_mismatches = []
        for tbl in EXPECTED_TABLES:
            p_path = PROCESSED_DIR / f"{tbl}.parquet"
            if not p_path.exists():
                parquet_mismatches.append(f"{tbl}:missing_parquet")
                continue
            p_cnt = len(pd.read_parquet(p_path))
            d_cnt = int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
            if p_cnt != d_cnt:
                parquet_mismatches.append(f"{tbl}:parquet={p_cnt},db={d_cnt}")
        check_result(
            results,
            "VAL-03",
            "Parquet row counts match DuckDB table row counts (all 10 tables)",
            len(parquet_mismatches) == 0,
            f"mismatches={parquet_mismatches}",
            "mismatches=[]",
        )

        # 3. Unique delivered order IDs & 1:1 reconciled order table
        deliv_cnt, deliv_uniq = con.execute(
            "SELECT COUNT(*), COUNT(DISTINCT order_id) FROM orders_delivered_clean"
        ).fetchone()
        rec_cnt, rec_uniq = con.execute(
            "SELECT COUNT(*), COUNT(DISTINCT order_id) FROM orders_reconciled"
        ).fetchone()
        check_result(
            results,
            "VAL-04",
            "orders_delivered_clean has unique order_ids and matches orders_reconciled 1:1",
            (deliv_cnt == deliv_uniq == rec_cnt == rec_uniq),
            f"deliv={deliv_cnt}/{deliv_uniq}, rec={rec_cnt}/{rec_uniq}",
            "all four counts equal",
        )

        # 4. Raw-to-cleaned row reconciliation
        raw_orders_cnt = len(pd.read_csv(RAW_DIR / "orders.csv", dtype=str, keep_default_na=False))
        excl_cnt = int(con.execute("SELECT COUNT(*) FROM orders_excluded_audit").fetchone()[0])
        ref_cnt = int(con.execute("SELECT COUNT(*) FROM refund_transactions").fetchone()[0])
        check_result(
            results,
            "VAL-05",
            "Exact raw-to-cleaned row reconciliation (delivered + refunds + excluded == raw)",
            (deliv_cnt + ref_cnt + excl_cnt) == raw_orders_cnt,
            f"{deliv_cnt} + {ref_cnt} + {excl_cnt} = {deliv_cnt + ref_cnt + excl_cnt}",
            raw_orders_cnt,
        )

        # 5. Zero test orders or non-DELIVERED rows in delivered table
        bad_status_or_test = int(
            con.execute(
                """
                SELECT COUNT(*) FROM orders_delivered_clean
                WHERE status <> 'DELIVERED' OR customer_id = 'C_TEST_QA' OR gross_gmv <= 0
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-06",
            "No test orders (C_TEST_QA), non-DELIVERED rows, or non-positive GMV in delivered table",
            bad_status_or_test == 0,
            bad_status_or_test,
            0,
        )

        # 6. City standardization strictly canonical across all clean tables
        non_canon_cities = int(
            con.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM orders_delivered_clean WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')) +
                    (SELECT COUNT(*) FROM customers_clean WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')) +
                    (SELECT COUNT(*) FROM stores_clean WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')) +
                    (SELECT COUNT(*) FROM riders_clean WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad'))
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-07",
            "All cleaned tables contain strictly canonical city names",
            non_canon_cities == 0,
            non_canon_cities,
            0,
        )

        # 7. Timezone conversion accuracy (DuckDB IST hour matches stored order_hour & no double shift)
        tz_mismatch = int(
            con.execute(
                """
                SELECT COUNT(*) FROM orders_delivered_clean
                WHERE EXTRACT(HOUR FROM (created_at_ist AT TIME ZONE 'Asia/Kolkata')) <> order_hour
                   OR CAST(created_at_ist AT TIME ZONE 'Asia/Kolkata' AS DATE) <> order_date
                   OR (is_night <> (order_hour IN (0, 1, 2, 3)))
                   OR (is_post_launch <> (created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'))
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-08",
            "IST timestamp, order_date, order_hour, is_night, and is_post_launch agree in DuckDB",
            tz_mismatch == 0,
            tz_mismatch,
            0,
        )

        # 8. Observation window boundaries [2026-08-03 00:00 IST, 2026-11-23 00:00 IST)
        out_of_win = int(
            con.execute(
                """
                SELECT COUNT(*) FROM orders_delivered_clean
                WHERE created_at_ist < TIMESTAMPTZ '2026-08-03 00:00:00+05:30'
                   OR created_at_ist >= TIMESTAMPTZ '2026-11-23 00:00:00+05:30'
                   OR week_number < 1 OR week_number > 16
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-09",
            "All delivered orders fall within 16-week window [2026-08-03, 2026-11-23) IST",
            out_of_win == 0,
            out_of_win,
            0,
        )

        # 9. Foreign-key integrity (customers, stores, riders, experiment, rider costs)
        fk_orphans = int(
            con.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM orders_delivered_clean o LEFT JOIN customers_clean c ON o.customer_id = c.customer_id WHERE c.customer_id IS NULL) +
                    (SELECT COUNT(*) FROM orders_delivered_clean o LEFT JOIN stores_clean s ON o.store_id = s.store_id WHERE s.store_id IS NULL) +
                    (SELECT COUNT(*) FROM orders_delivered_clean o LEFT JOIN riders_clean r ON o.rider_id = r.rider_id WHERE r.rider_id IS NULL) +
                    (SELECT COUNT(*) FROM orders_delivered_clean o LEFT JOIN experiment_assignments_clean e ON o.customer_id = e.customer_id WHERE e.customer_id IS NULL) +
                    (SELECT COUNT(*) FROM orders_delivered_clean o LEFT JOIN cost_rider_by_hour_clean h ON o.order_hour = h.hour WHERE h.hour IS NULL)
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-10",
            "Zero orphan foreign keys across customers, stores, riders, experiment, and hourly costs",
            fk_orphans == 0,
            fk_orphans,
            0,
        )

        # 10. Order city matches store city & rider city
        city_dim_mismatch = int(
            con.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM orders_delivered_clean o JOIN stores_clean s ON o.store_id = s.store_id WHERE o.city <> s.city) +
                    (SELECT COUNT(*) FROM orders_delivered_clean o JOIN riders_clean r ON o.rider_id = r.rider_id WHERE o.city <> r.city)
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-11",
            "Delivered order city matches both store city and rider city",
            city_dim_mismatch == 0,
            city_dim_mismatch,
            0,
        )

        # 11. Refund integrity & monetary reconciliation
        ref_issues = int(
            con.execute(
                """
                SELECT COUNT(*) FROM refund_transactions
                WHERE is_orphan_refund OR exceeds_parent_gmv OR refund_amount <= 0
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-12",
            "Zero orphan, negative-amount, or parent-exceeding refunds in refund_transactions",
            ref_issues == 0,
            ref_issues,
            0,
        )

        tx_ref_sum, tx_cnt = con.execute(
            "SELECT ROUND(SUM(refund_amount), 2), COUNT(*) FROM refund_transactions"
        ).fetchone()
        rec_ref_sum, rec_ref_cnt, rec_gross, rec_net = con.execute(
            """
            SELECT
                ROUND(SUM(refund_amount), 2),
                SUM(refund_count),
                ROUND(SUM(gross_gmv), 2),
                ROUND(SUM(net_gmv), 2)
            FROM orders_reconciled
            """
        ).fetchone()
        money_ok = (
            abs(float(tx_ref_sum) - float(rec_ref_sum)) < 0.01
            and int(tx_cnt) == int(rec_ref_cnt)
            and abs((float(rec_gross) - float(rec_ref_sum)) - float(rec_net)) < 0.05
        )
        check_result(
            results,
            "VAL-13",
            "Monetary reconciliation: SUM(refund_transactions) == SUM(orders_reconciled.refund_amount) & gross - refund == net",
            money_ok,
            f"tx={tx_ref_sum} ({tx_cnt}), rec_ref={rec_ref_sum} ({rec_ref_cnt}), gross-net={round(float(rec_gross)-float(rec_net),2)}",
            "exact match within rounding tolerance (<0.05 INR)",
        )

        # 12. Official pre-refund net revenue formula check
        rev_bad = int(
            con.execute(
                """
                SELECT COUNT(*) FROM orders_delivered_clean
                WHERE ABS(official_net_revenue_pre_refund - (0.22 * (gross_gmv - discount) + delivery_fee)) > 1e-4
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-14",
            "Official net revenue formula 0.22*(GMV - discount) + delivery_fee verified row-by-row",
            rev_bad == 0,
            rev_bad,
            0,
        )

        # 13. Experiment assignment uniqueness & zero-order user preservation
        exp_cnt, exp_uniq, exp_zero = con.execute(
            """
            SELECT
                COUNT(*),
                COUNT(DISTINCT customer_id),
                SUM(CASE WHEN NOT has_any_delivered_order THEN 1 ELSE 0 END)
            FROM experiment_assignments_clean
            """
        ).fetchone()
        cust_cnt = int(con.execute("SELECT COUNT(*) FROM customers_clean").fetchone()[0])
        check_result(
            results,
            "VAL-15",
            "Experiment assignments 1:1 with all customers, preserving zero-order assigned users",
            exp_cnt == exp_uniq == cust_cnt and exp_zero > 0,
            f"exp={exp_cnt}/{exp_uniq}, cust={cust_cnt}, zero_order_users={exp_zero}",
            f"exp==cust=={cust_cnt}, zero_order_users>0",
        )

        # 14. Complete store-night calendar (16 enabled stores x 56 nights = 896)
        cal_cnt, cal_uniq, cal_cost, cal_orders = con.execute(
            """
            SELECT
                COUNT(*),
                COUNT(DISTINCT (store_id || '|' || CAST(night_date AS VARCHAR))),
                ROUND(SUM(fixed_store_night_cost_inr), 2),
                SUM(delivered_night_order_count)
            FROM night_store_calendar
            """
        ).fetchone()
        actual_post_night_orders = int(
            con.execute(
                "SELECT COUNT(*) FROM orders_delivered_clean WHERE is_post_launch AND is_night"
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-16",
            "Store-night calendar complete (896 store-nights, INR 2,060,800 fixed cost, exact order total match)",
            (cal_cnt == 896 and cal_uniq == 896 and abs(float(cal_cost) - 896 * 2300.0) < 0.01 and int(cal_orders) == actual_post_night_orders),
            f"rows={cal_cnt}, uniq={cal_uniq}, cost={cal_cost}, cal_orders={cal_orders}, actual={actual_post_night_orders}",
            "rows=896, uniq=896, cost=2060800.0, orders match",
        )

        # 15. Hourly rider cost coverage (0..23 complete)
        rc_cnt, rc_uniq, rc_min, rc_max = con.execute(
            "SELECT COUNT(*), COUNT(DISTINCT hour), MIN(hour), MAX(hour) FROM cost_rider_by_hour_clean"
        ).fetchone()
        check_result(
            results,
            "VAL-17",
            "Hourly rider cost lookup covers every hour 0-23 with no duplicates",
            (rc_cnt == 24 and rc_uniq == 24 and rc_min == 0 and rc_max == 23),
            f"cnt={rc_cnt}, uniq={rc_uniq}, min={rc_min}, max={rc_max}",
            "cnt=24, uniq=24, min=0, max=23",
        )

        # 16. Zero missing or invalid SLA delivery times on delivered orders
        bad_sla = int(
            con.execute(
                """
                SELECT COUNT(*) FROM orders_delivered_clean
                WHERE delivered_minutes IS NULL OR delivered_minutes <= 0 OR promised_minutes <= 0
                """
            ).fetchone()[0]
        )
        check_result(
            results,
            "VAL-18",
            "Zero missing or non-positive delivered_minutes / promised_minutes on delivered orders",
            bad_sla == 0,
            bad_sla,
            0,
        )

        # 17. Join fan-out safety check (delivered JOIN stores JOIN riders JOIN exp JOIN hourly_cost)
        joined_cnt = int(
            con.execute(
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
        )
        check_result(
            results,
            "VAL-19",
            "Full analytical join produces zero row multiplication (exact cardinality match)",
            joined_cnt == deliv_cnt,
            joined_cnt,
            deliv_cnt,
        )
    finally:
        con.close()

    all_passed = all(r["status"] == "PASS" for r in results)

    # Write validation_results.md
    passed_cnt = sum(1 for r in results if r["status"] == "PASS")
    failed_cnt = len(results) - passed_cnt
    lines = [
        "# Validation Results — NightOwl Intelligence (Phase 2)",
        "",
        f"**Overall Status:** {'ALL PASSED' if all_passed else 'FAILURES DETECTED'} "
        f"({passed_cnt}/{len(results)} checks passed, {failed_cnt} failed)  ",
        "**Executed Script:** [`src/validate_data.py`](../src/validate_data.py)  ",
        "**Database:** `data/processed/nightowl.duckdb`",
        "",
        "| Check ID | Status | Validation Check | Actual | Expected |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in results:
        lines.append(
            f"| {r['check_id']} | **{r['status']}** | {r['description']} | `{r['actual']}` | `{r['expected']}` |"
        )
    lines.append("")
    (REPORTS_DIR / "validation_results.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"=== Phase 2 Validation: {passed_cnt}/{len(results)} PASSED, {failed_cnt} FAILED ===")
    for r in results:
        if r["status"] == "FAIL":
            print(f"  [FAIL] {r['check_id']}: {r['description']} (actual={r['actual']}, expected={r['expected']})")
    print(f"Saved: {REPORTS_DIR / 'validation_results.md'}")
    return results, all_passed


if __name__ == "__main__":
    _, ok = run_validations()
    sys.exit(0 if ok else 1)

"""Phase 3 Unit Economics & Profitability Pipeline for NightOwl Intelligence.

Executes reusable DuckDB SQL scripts (sql/03, sql/04, sql/05) against the existing
cleaned warehouse (data/processed/nightowl.duckdb), without rebuilding Phase 2
cleaning or modifying data/raw/.

Also generates static (non-causal) break-even sensitivity scenarios and exports
all analytical Parquet tables, CSV reports, and reports/unit_economics_summary.json.

Usage (from repository root, inside .venv):
    python src/unit_economics.py
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
SQL_DIR = ROOT_DIR / "sql"
REPORTS_DIR = ROOT_DIR / "reports"
DUCKDB_PATH = PROCESSED_DIR / "nightowl.duckdb"

ANALYTICS_TABLES = [
    "order_unit_economics",
    "store_night_profitability",
    "city_profitability",
    "hourly_profitability",
    "weekly_profitability",
    "experiment_group_profitability",
    "refund_sensitivity_analysis",
    "break_even_analysis",
]

CSV_EXPORTS = [
    "city_profitability",
    "hourly_profitability",
    "weekly_profitability",
    "store_night_profitability",
    "refund_sensitivity_analysis",
    "break_even_analysis",
]


def compute_break_even_orders(fixed_cost: float, cm_before_store_per_order: float) -> int | None:
    """Return ceiling(fixed_cost / cm_before_store_per_order), or None if unattainable."""
    if cm_before_store_per_order <= 0.0:
        return None
    return int(math.ceil(fixed_cost / cm_before_store_per_order))


def build_static_sensitivity_scenarios(
    total_night_orders: int,
    total_store_nights: int,
    total_gross_gmv: float,
    total_discounts: float,
    total_delivery_fees: float,
    total_variable_costs: float,
    total_fixed_store_cost: float,
    gross_margin_rate: float,
) -> list[dict[str, Any]]:
    """Compute STATIC (non-causal) what-if profitability scenarios for night orders.

    Assumes demand/elasticity, discount %, and variable cost/order remain constant.
    Never interpret delivery-fee or basket scenarios as causal forecasts.
    """
    base_avg_gmv = total_gross_gmv / total_night_orders
    base_avg_disc = total_discounts / total_night_orders
    base_avg_fee = total_delivery_fees / total_night_orders
    base_avg_var = total_variable_costs / total_night_orders

    rows: list[dict[str, Any]] = []

    def _append(lever: str, label: str, orders: float, avg_gmv: float, avg_fee: float) -> None:
        net_rev = orders * (gross_margin_rate * (avg_gmv - base_avg_disc) + avg_fee)
        var_cost = orders * base_avg_var
        cm_pre = net_rev - var_cost
        cm_post = cm_pre - total_fixed_store_cost
        rows.append(
            {
                "lever": lever,
                "scenario": label,
                "is_static_non_causal": True,
                "assumed_orders": round(orders, 2),
                "assumed_orders_per_store_night": round(orders / total_store_nights, 4),
                "assumed_avg_gmv": round(avg_gmv, 4),
                "assumed_avg_delivery_fee": round(avg_fee, 4),
                "net_revenue_inr": round(net_rev, 2),
                "variable_cost_inr": round(var_cost, 2),
                "fixed_store_cost_inr": round(total_fixed_store_cost, 2),
                "cm_before_store_inr": round(cm_pre, 2),
                "cm_after_store_inr": round(cm_post, 2),
                "cm_per_order_after_store_inr": round(cm_post / orders, 4),
                "cm_pct_net_rev": round(cm_post / net_rev * 100.0, 4) if net_rev else None,
                "is_profitable": bool(cm_post > 0.0),
            }
        )

    _append("BASELINE", "Actual post-launch night (Scenario A)", float(total_night_orders), base_avg_gmv, base_avg_fee)

    # Order volume +10%, +20%, +30%
    for pct in (10, 20, 30):
        _append("VOLUME", f"Volume +{pct}%", total_night_orders * (1.0 + pct / 100.0), base_avg_gmv, base_avg_fee)

    # Delivery fee INR 0, 10, 15, 20, 25 (static demand assumption!)
    for fee in (0.0, 10.0, 15.0, 20.0, 25.0):
        _append("DELIVERY_FEE", f"Flat fee INR {fee:.0f}", float(total_night_orders), base_avg_gmv, fee)

    # Average basket value +5%, +10%, +15%
    for pct in (5, 10, 15):
        _append("BASKET_VALUE", f"Basket GMV +{pct}%", float(total_night_orders), base_avg_gmv * (1.0 + pct / 100.0), base_avg_fee)

    return rows


def resolve_phase1_phase2_discrepancies(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Reproduce and explain exact Phase 1 vs Phase 2 UTC and non-canonical city diffs."""
    raw = pd.read_csv(RAW_DIR / "orders.csv", dtype=str, keep_default_na=False)
    canon = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}

    oid_dup_mask = raw.duplicated(subset=["order_id"], keep="first")
    p1_mask = (~oid_dup_mask) & (raw["is_test"] != "True") & (raw["status"] == "DELIVERED")
    p1 = raw.loc[p1_mask, ["order_id", "created_at", "city", "source_system"]].copy()
    p1["p1_utc"] = p1["created_at"].str.endswith("Z")
    p1["p1_city"] = p1["city"]

    p2 = con.execute(
        "SELECT order_id, is_utc_raw AS p2_utc, city_raw AS p2_city FROM orders_delivered_clean"
    ).df()
    cmp = p1.merge(p2, on="order_id", how="inner")

    p1_nc = ~cmp["p1_city"].isin(canon)
    p2_nc = ~cmp["p2_city"].isin(canon)

    zero_orders = con.execute(
        """
        WITH any_non_test AS (
            SELECT customer_id FROM orders_delivered_clean
            UNION
            SELECT customer_id FROM orders_excluded_audit
            WHERE exclusion_reason = 'status_cancelled_excluded_from_delivered_kpis'
        ),
        pl AS (
            SELECT customer_id, COUNT(*) AS pl_cnt
            FROM orders_delivered_clean WHERE is_post_launch
            GROUP BY 1
        )
        SELECT
            e.experiment_group,
            COUNT(*) AS assigned_users,
            SUM(CASE WHEN a.customer_id IS NULL THEN 1 ELSE 0 END) AS zero_any_non_test_full,
            SUM(CASE WHEN e.delivered_order_count = 0 THEN 1 ELSE 0 END) AS zero_delivered_full,
            SUM(CASE WHEN COALESCE(pl.pl_cnt, 0) = 0 THEN 1 ELSE 0 END) AS zero_delivered_post_launch_any,
            SUM(CASE WHEN e.post_launch_night_delivered_orders = 0 THEN 1 ELSE 0 END) AS zero_delivered_post_launch_night
        FROM experiment_assignments_clean e
        LEFT JOIN any_non_test a ON e.customer_id = a.customer_id
        LEFT JOIN pl ON e.customer_id = pl.customer_id
        GROUP BY 1
        ORDER BY 1
        """
    ).df()

    return {
        "matched_delivered_order_ids": int(len(cmp)),
        "p1_utc_count": int(cmp["p1_utc"].sum()),
        "p2_utc_count": int(cmp["p2_utc"].sum()),
        "utc_diff_p1_minus_p2": int(cmp["p1_utc"].sum() - cmp["p2_utc"].sum()),
        "p1_utc_to_p2_app_ist": int((cmp["p1_utc"] & (~cmp["p2_utc"])).sum()),
        "p1_app_ist_to_p2_utc": int(((~cmp["p1_utc"]) & cmp["p2_utc"]).sum()),
        "p1_non_canon_city_count": int(p1_nc.sum()),
        "p2_non_canon_city_count": int(p2_nc.sum()),
        "city_diff_p1_minus_p2": int(p1_nc.sum() - p2_nc.sum()),
        "p1_non_canon_to_p2_canon": int((p1_nc & (~p2_nc)).sum()),
        "p1_canon_to_p2_non_canon": int(((~p1_nc) & p2_nc).sum()),
        "zero_order_customers_by_group": zero_orders.to_dict(orient="records"),
    }


def run_unit_economics_pipeline() -> dict[str, Any]:
    """Build all Phase 3 DuckDB tables, Parquet files, CSVs, and summary JSON."""
    if not DUCKDB_PATH.exists():
        raise FileNotFoundError(f"DuckDB database missing: {DUCKDB_PATH}. Run Phase 2 first.")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    raw_hashes_before = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(RAW_DIR.iterdir())
        if p.is_file()
    }

    con = duckdb.connect(str(DUCKDB_PATH))
    try:
        con.execute("SET TimeZone = 'Asia/Kolkata';")

        # Load official cost sheet dynamically so SQL contains zero magic cost constants
        params_df = pd.DataFrame(
            [
                {
                    "gross_margin_on_goods": float(cost_sheet["gross_margin_on_goods"]),
                    "packaging_cost_per_order": float(cost_sheet["packaging_cost_per_order"]),
                    "night_store_cost_per_store_per_night_inr": float(
                        cost_sheet["night_store_cost_per_store_per_night_inr"]
                    ),
                }
            ]
        )
        con.register("_params_df", params_df)
        con.execute("CREATE OR REPLACE TABLE cost_sheet_params AS SELECT * FROM _params_df;")
        con.unregister("_params_df")

        # Execute reusable DuckDB SQL scripts in order
        for sql_file in [
            "03_unit_economics.sql",
            "04_profitability_breakdowns.sql",
            "05_break_even_analysis.sql",
        ]:
            sql_text = (SQL_DIR / sql_file).read_text(encoding="utf-8")
            con.execute(sql_text)

        # Export analytical tables to Parquet
        parquet_paths: dict[str, str] = {}
        for tbl in ANALYTICS_TABLES:
            out_pq = PROCESSED_DIR / f"{tbl}.parquet"
            out_pq_sql = str(out_pq.resolve()).replace("\\", "/")
            con.execute(f"COPY {tbl} TO '{out_pq_sql}' (FORMAT PARQUET);")
            parquet_paths[tbl] = str(out_pq.relative_to(ROOT_DIR))

        # Export required CSV reports
        for tbl in CSV_EXPORTS:
            df_out = con.execute(f"SELECT * FROM {tbl}").df()
            df_out.to_csv(REPORTS_DIR / f"{tbl}.csv", index=False, encoding="utf-8")

        # Compute core post-launch Day vs Night rollup for summary
        day_vs_night_df = con.execute(
            """
            WITH fixed AS (
                SELECT SUM(fixed_store_night_cost_inr) AS fixed_cost, COUNT(*) AS store_nights
                FROM night_store_calendar
            ),
            agg AS (
                SELECT
                    day_night_band,
                    COUNT(*) AS delivered_orders,
                    SUM(gross_gmv) AS gross_gmv,
                    SUM(net_gmv) AS net_gmv,
                    SUM(discount) AS discounts,
                    SUM(delivery_fee) AS delivery_fees,
                    SUM(refund_amount) AS refund_amount,
                    SUM(net_revenue_scenario_a) AS net_revenue_a,
                    SUM(net_revenue_scenario_b) AS net_revenue_b,
                    SUM(net_revenue_scenario_c) AS net_revenue_c,
                    SUM(rider_cost) AS rider_costs,
                    SUM(packaging_cost) AS packaging_costs,
                    SUM(variable_cost) AS variable_costs,
                    SUM(contribution_before_store_a) AS cm_before_store_a,
                    SUM(contribution_before_store_b) AS cm_before_store_b,
                    SUM(contribution_before_store_c) AS cm_before_store_c,
                    SUM(CASE WHEN is_profitable_before_store_a THEN 1 ELSE 0 END) AS profitable_orders_before_store_a,
                    SUM(CASE WHEN is_profitable_after_store_a THEN 1 ELSE 0 END) AS profitable_orders_after_store_a,
                    SUM(CASE WHEN is_profitable_after_store_b THEN 1 ELSE 0 END) AS profitable_orders_after_store_b,
                    SUM(CASE WHEN is_profitable_after_store_c THEN 1 ELSE 0 END) AS profitable_orders_after_store_c
                FROM order_unit_economics
                WHERE is_post_launch
                GROUP BY day_night_band
            )
            SELECT
                a.*,
                CASE WHEN a.day_night_band = 'night' THEN f.fixed_cost ELSE 0.0 END AS allocated_store_costs,
                CASE WHEN a.day_night_band = 'night' THEN f.store_nights ELSE 0 END AS store_nights,
                (a.cm_before_store_a - CASE WHEN a.day_night_band = 'night' THEN f.fixed_cost ELSE 0.0 END) AS cm_after_store_a,
                (a.cm_before_store_b - CASE WHEN a.day_night_band = 'night' THEN f.fixed_cost ELSE 0.0 END) AS cm_after_store_b,
                (a.cm_before_store_c - CASE WHEN a.day_night_band = 'night' THEN f.fixed_cost ELSE 0.0 END) AS cm_after_store_c
            FROM agg a CROSS JOIN fixed f
            ORDER BY a.day_night_band
            """
        ).df()

        day_vs_night_records = []
        for rec in day_vs_night_df.to_dict(orient="records"):
            n = rec["delivered_orders"]
            rec["aov_gross_gmv"] = rec["gross_gmv"] / n
            rec["cm_per_order_before_store_a"] = rec["cm_before_store_a"] / n
            rec["cm_per_order_after_store_a"] = rec["cm_after_store_a"] / n
            rec["cm_pct_net_rev_a"] = rec["cm_after_store_a"] / rec["net_revenue_a"] * 100.0
            rec["cm_per_order_after_store_b"] = rec["cm_after_store_b"] / n
            rec["cm_pct_net_rev_b"] = rec["cm_after_store_b"] / rec["net_revenue_b"] * 100.0
            rec["cm_per_order_after_store_c"] = rec["cm_after_store_c"] / n
            rec["cm_pct_net_rev_c"] = rec["cm_after_store_c"] / rec["net_revenue_c"] * 100.0
            rec["profitable_orders_before_store_pct_a"] = rec["profitable_orders_before_store_a"] / n * 100.0
            rec["profitable_orders_after_store_pct_a"] = rec["profitable_orders_after_store_a"] / n * 100.0
            day_vs_night_records.append(rec)

        night_row = next(r for r in day_vs_night_records if r["day_night_band"] == "night")

        # Static what-if sensitivity scenarios (explicitly non-causal)
        static_scenarios = build_static_sensitivity_scenarios(
            total_night_orders=int(night_row["delivered_orders"]),
            total_store_nights=int(night_row["store_nights"]),
            total_gross_gmv=float(night_row["gross_gmv"]),
            total_discounts=float(night_row["discounts"]),
            total_delivery_fees=float(night_row["delivery_fees"]),
            total_variable_costs=float(night_row["variable_costs"]),
            total_fixed_store_cost=float(night_row["allocated_store_costs"]),
            gross_margin_rate=float(cost_sheet["gross_margin_on_goods"]),
        )
        con.register("_static_df", pd.DataFrame(static_scenarios))
        con.execute("CREATE OR REPLACE TABLE static_sensitivity_scenarios AS SELECT * FROM _static_df;")
        con.unregister("_static_df")

        # Store-night profitability counts
        sn_counts = con.execute(
            """
            SELECT
                COUNT(*) AS total_store_nights,
                SUM(CASE WHEN has_zero_orders THEN 1 ELSE 0 END) AS zero_order_store_nights,
                SUM(CASE WHEN is_profitable_after_store_a THEN 1 ELSE 0 END) AS profitable_store_nights_a,
                SUM(CASE WHEN is_profitable_after_store_b THEN 1 ELSE 0 END) AS profitable_store_nights_b,
                SUM(CASE WHEN is_profitable_after_store_c THEN 1 ELSE 0 END) AS profitable_store_nights_c
            FROM store_night_profitability
            """
        ).df().to_dict(orient="records")[0]

        # Break-even table records & city/store best/worst
        be_df = con.execute("SELECT * FROM break_even_analysis").df()
        city_night_df = con.execute(
            "SELECT * FROM city_profitability WHERE day_night_band = 'night' ORDER BY cm_per_order_after_store_a DESC"
        ).df()
        store_summary_df = con.execute(
            """
            SELECT
                store_id, city, COUNT(*) AS store_nights, SUM(delivered_orders) AS total_orders,
                SUM(gross_gmv) AS gross_gmv, SUM(net_gmv) AS net_gmv, SUM(refund_amount) AS refund_amount,
                SUM(net_revenue_a) AS net_revenue_a, SUM(variable_costs) AS variable_costs,
                SUM(fixed_store_cost) AS fixed_store_cost,
                SUM(contribution_before_store_a) AS cm_before_store_a,
                SUM(contribution_after_store_a) AS cm_after_store_a,
                SUM(contribution_after_store_a) / NULLIF(SUM(delivered_orders), 0) AS cm_per_order_after_store_a,
                SUM(contribution_after_store_b) / NULLIF(SUM(delivered_orders), 0) AS cm_per_order_after_store_b,
                SUM(contribution_after_store_c) / NULLIF(SUM(delivered_orders), 0) AS cm_per_order_after_store_c,
                SUM(CASE WHEN is_profitable_after_store_a THEN 1 ELSE 0 END) AS profitable_nights_a
            FROM store_night_profitability
            GROUP BY store_id, city
            ORDER BY cm_per_order_after_store_a DESC
            """
        ).df()

        # Discrepancy resolution
        discrepancies = resolve_phase1_phase2_discrepancies(con)

        # Table row counts
        table_counts = {
            tbl: int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
            for tbl in ANALYTICS_TABLES
        }

        summary = {
            "pipeline_status": "SUCCESS",
            "cost_sheet": cost_sheet,
            "primary_scenario_note": (
                "Scenario A follows the explicit formula in data/raw/cost_sheet.json "
                "(0.22 * (GMV - discount) + delivery_fee) before refund adjustments. "
                "Scenarios B (-22% of refund GMV) and C (-100% of refund GMV) are sensitivity tests."
            ),
            "table_row_counts": table_counts,
            "parquet_files": parquet_paths,
            "post_launch_day_vs_night": day_vs_night_records,
            "store_night_counts": sn_counts,
            "city_night_ranked": city_night_df.to_dict(orient="records"),
            "store_night_ranked_by_store": store_summary_df.to_dict(orient="records"),
            "experiment_group_descriptive": con.execute("SELECT * FROM experiment_group_profitability").df().to_dict(orient="records"),
            "refund_sensitivity": con.execute("SELECT * FROM refund_sensitivity_analysis").df().to_dict(orient="records"),
            "break_even": be_df.to_dict(orient="records"),
            "static_sensitivity_scenarios": static_scenarios,
            "discrepancy_resolution": discrepancies,
        }
    finally:
        con.close()

    # Check raw file integrity unchanged
    raw_hashes_after = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(RAW_DIR.iterdir())
        if p.is_file()
    }
    summary["raw_files_unchanged"] = raw_hashes_before == raw_hashes_after
    if not summary["raw_files_unchanged"]:
        raise RuntimeError("RAW DATA INTEGRITY VIOLATION!")

    (REPORTS_DIR / "unit_economics_summary.json").write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8"
    )

    print("=== NightOwl Intelligence — Phase 3 Unit Economics Complete ===")
    print(f"  order_unit_economics rows : {table_counts['order_unit_economics']:,}")
    print(f"  store_night_profitability : {table_counts['store_night_profitability']:,} rows")
    for r in day_vs_night_records:
        print(
            f"  Post-launch {r['day_night_band']:5s} | orders={int(r['delivered_orders']):>7,} | "
            f"CM/order pre-store=INR {r['cm_per_order_before_store_a']:>7.2f} | "
            f"post-store A={r['cm_per_order_after_store_a']:>7.2f} | "
            f"B={r['cm_per_order_after_store_b']:>7.2f} | "
            f"C={r['cm_per_order_after_store_c']:>7.2f}"
        )
    print(f"  Raw files unchanged (9/9) : {summary['raw_files_unchanged']}")
    return summary


if __name__ == "__main__":
    run_unit_economics_pipeline()

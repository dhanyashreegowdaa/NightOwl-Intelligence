"""Independent Phase 3 validation script for unit economics & profitability tables.

Verifies formulas, rider cost joins, packaging charges, fixed cost isolation,
refund sensitivity reconciliation, break-even calculations, zero row multiplication,
and raw file integrity. Writes reports/unit_economics_validation.md.

Usage (from repository root, inside .venv):
    python src/validate_unit_economics.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import duckdb


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"
DUCKDB_PATH = PROCESSED_DIR / "nightowl.duckdb"


def add_check(
    checks: list[dict[str, Any]],
    cid: str,
    desc: str,
    passed: bool,
    actual: Any,
    expected: Any,
) -> None:
    checks.append(
        {
            "check_id": cid,
            "status": "PASS" if passed else "FAIL",
            "description": desc,
            "actual": str(actual),
            "expected": str(expected),
        }
    )


def run_validations() -> tuple[list[dict[str, Any]], bool]:
    checks: list[dict[str, Any]] = []
    cleaning_summary = json.loads((REPORTS_DIR / "cleaning_summary.json").read_text(encoding="utf-8"))
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    gm = float(cost_sheet["gross_margin_on_goods"])
    pkg = float(cost_sheet["packaging_cost_per_order"])
    store_fixed = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    # 1. Raw files unchanged
    bad_raw = [
        k for k, h in cleaning_summary["raw_sha256_manifest"].items()
        if hashlib.sha256((RAW_DIR / k).read_bytes()).hexdigest() != h
    ]
    add_check(checks, "UE-01", "All 9 raw files in data/raw/ remain unchanged (SHA-256)", len(bad_raw) == 0, f"changed={bad_raw}", "changed=[]")

    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        con.execute("SET TimeZone = 'Asia/Kolkata';")

        # 2. Zero row multiplication & unique PK in order_unit_economics
        ue_cnt, ue_uniq = con.execute("SELECT COUNT(*), COUNT(DISTINCT order_id) FROM order_unit_economics").fetchone()
        rec_cnt = con.execute("SELECT COUNT(*) FROM orders_reconciled").fetchone()[0]
        add_check(checks, "UE-02", "order_unit_economics has 1 row per delivered order (zero join multiplication)", ue_cnt == ue_uniq == rec_cnt, f"{ue_cnt}/{ue_uniq} vs rec={rec_cnt}", rec_cnt)

        # 3. Official net revenue formula (Scenario A)
        bad_rev = con.execute(
            f"SELECT COUNT(*) FROM order_unit_economics WHERE ABS(net_revenue_scenario_a - ({gm} * (gross_gmv - discount) + delivery_fee)) > 1e-6"
        ).fetchone()[0]
        add_check(checks, "UE-03", "Scenario A net revenue formula verified row-by-row", bad_rev == 0, bad_rev, 0)

        # 4. Hourly rider cost lookup match
        bad_rider = con.execute(
            """
            SELECT COUNT(*) FROM order_unit_economics o
            JOIN cost_rider_by_hour_clean h ON o.order_hour = h.hour
            WHERE ABS(o.rider_cost - h.rider_cost_per_order) > 1e-9
            """
        ).fetchone()[0]
        add_check(checks, "UE-04", "Rider cost matches hourly lookup table on every delivered order", bad_rider == 0, bad_rider, 0)

        # 5. Packaging cost charged exactly once per order
        bad_pkg = con.execute(
            f"SELECT COUNT(*) FROM order_unit_economics WHERE ABS(packaging_cost - {pkg}) > 1e-9"
        ).fetchone()[0]
        add_check(checks, "UE-05", f"Packaging cost = INR {pkg:.2f} charged exactly once per order", bad_pkg == 0, bad_pkg, 0)

        # 6. Night fixed cost isolation: 0 on day & pre-launch orders
        bad_alloc = con.execute(
            "SELECT COUNT(*) FROM order_unit_economics WHERE (NOT is_post_launch OR NOT is_night) AND ABS(allocated_store_cost) > 1e-9"
        ).fetchone()[0]
        add_check(checks, "UE-06", "Zero fixed night store cost allocated to day or pre-launch orders", bad_alloc == 0, bad_alloc, 0)

        # 7. Exact reconciliation of total fixed night store cost across all tables
        expected_fixed = 896 * store_fixed
        s_cal = con.execute("SELECT SUM(fixed_store_night_cost_inr) FROM night_store_calendar").fetchone()[0]
        s_ord = con.execute("SELECT SUM(allocated_store_cost) FROM order_unit_economics").fetchone()[0]
        s_snp = con.execute("SELECT SUM(fixed_store_cost) FROM store_night_profitability").fetchone()[0]
        s_city = con.execute("SELECT SUM(allocated_store_costs) FROM city_profitability").fetchone()[0]
        s_hr = con.execute("SELECT SUM(allocated_store_costs) FROM hourly_profitability").fetchone()[0]
        s_wk = con.execute("SELECT SUM(allocated_store_costs) FROM weekly_profitability").fetchone()[0]
        all_fixed_ok = all(abs(float(x) - expected_fixed) < 1e-4 for x in (s_cal, s_ord, s_snp, s_city, s_hr, s_wk))
        add_check(
            checks, "UE-07",
            "Total fixed night store cost reconciles exactly across calendar, orders, store-nights, city, hour, and week tables",
            all_fixed_ok,
            f"cal={s_cal:.2f}, ord={s_ord:.2f}, snp={s_snp:.2f}, city={s_city:.2f}, hr={s_hr:.2f}, wk={s_wk:.2f}",
            f"{expected_fixed:.2f}",
        )

        # 8. Store-night count completeness (896)
        snp_cnt, snp_uniq = con.execute(
            "SELECT COUNT(*), COUNT(DISTINCT store_id || '|' || CAST(night_date AS VARCHAR)) FROM store_night_profitability"
        ).fetchone()
        add_check(checks, "UE-08", "store_night_profitability contains all 896 unique store-nights", snp_cnt == snp_uniq == 896, f"{snp_cnt}/{snp_uniq}", "896/896")

        # 9. Contribution margin equations (Scenarios A, B, C)
        bad_cm = con.execute(
            f"""
            SELECT COUNT(*) FROM order_unit_economics
            WHERE ABS(contribution_before_store_a - (net_revenue_scenario_a - rider_cost - packaging_cost)) > 1e-6
               OR ABS(contribution_after_store_a - (contribution_before_store_a - allocated_store_cost)) > 1e-6
               OR ABS(contribution_after_store_b - (contribution_after_store_a - {gm} * refund_amount)) > 1e-6
               OR ABS(contribution_after_store_c - (contribution_after_store_a - refund_amount)) > 1e-6
            """
        ).fetchone()[0]
        add_check(checks, "UE-09", "Contribution margin equations (Scenarios A, B, C) hold row-by-row", bad_cm == 0, bad_cm, 0)

        # 10. Refund reconciliation across order_unit_economics and refund_transactions
        ref_ue = con.execute("SELECT ROUND(SUM(refund_amount), 2) FROM order_unit_economics").fetchone()[0]
        ref_tx = con.execute("SELECT ROUND(SUM(refund_amount), 2) FROM refund_transactions").fetchone()[0]
        add_check(checks, "UE-10", "Linked refund total matches refund_transactions (zero double-counting)", abs(float(ref_ue) - float(ref_tx)) < 0.01, f"ue={ref_ue}, tx={ref_tx}", "exact match")

        # 11. Aggregate post-launch reconciliation: city == hourly == weekly == orders
        tot_ord_a = float(con.execute("SELECT SUM(contribution_after_store_a) FROM order_unit_economics WHERE is_post_launch").fetchone()[0])
        tot_city_a = float(con.execute("SELECT SUM(total_cm_after_store_a) FROM city_profitability").fetchone()[0])
        tot_hr_a = float(con.execute("SELECT SUM(total_cm_after_store_a) FROM hourly_profitability").fetchone()[0])
        tot_wk_a = float(con.execute("SELECT SUM(total_cm_after_store_a) FROM weekly_profitability WHERE launch_period = 'post_launch'").fetchone()[0])
        tot_exp_a = float(con.execute("SELECT SUM(total_cm_after_store_a) FROM experiment_group_profitability").fetchone()[0])
        agg_ok = all(abs(x - tot_ord_a) < 1e-2 for x in (tot_city_a, tot_hr_a, tot_wk_a, tot_exp_a))
        add_check(
            checks, "UE-11",
            "Post-launch Scenario A total contribution margin reconciles across order, city, hour, week, and experiment tables",
            agg_ok,
            f"ord={tot_ord_a:.2f}, city={tot_city_a:.2f}, hr={tot_hr_a:.2f}, wk={tot_wk_a:.2f}, exp={tot_exp_a:.2f}",
            f"{tot_ord_a:.2f}",
        )

        # 12. Weighted average check on break_even_analysis OVERALL row
        be_overall = con.execute("SELECT total_night_orders, fixed_cost_per_store_night, avg_orders_per_store_night, avg_cm_before_store_per_order_a, break_even_orders_per_store_night FROM break_even_analysis WHERE level_type = 'OVERALL'").fetchone()
        direct_night = con.execute(
            "SELECT COUNT(*), SUM(contribution_before_store_a) / COUNT(*) FROM order_unit_economics WHERE is_post_launch AND is_night"
        ).fetchone()
        be_ok = (int(be_overall[0]) == int(direct_night[0])) and (abs(float(be_overall[3]) - float(direct_night[1])) < 1e-6)
        add_check(checks, "UE-12", "Break-even OVERALL row uses exact order-weighted unit metrics", be_ok, f"orders={be_overall[0]}, cm_pre={be_overall[3]:.6f}", f"orders={direct_night[0]}, cm_pre={direct_night[1]:.6f}")

        # 13. Pre-launch vs post-launch partition sum == all orders
        pre_cnt, post_cnt = con.execute(
            "SELECT SUM(CASE WHEN NOT is_post_launch THEN 1 ELSE 0 END), SUM(CASE WHEN is_post_launch THEN 1 ELSE 0 END) FROM order_unit_economics"
        ).fetchone()
        add_check(checks, "UE-13", "Pre-launch + post-launch delivered orders partition equals total (no drops/overlap)", (pre_cnt + post_cnt) == ue_cnt, f"{pre_cnt} + {post_cnt} = {pre_cnt + post_cnt}", ue_cnt)

        # 14. Full 24 hours covered in hourly_profitability
        hr_cnt, hr_uniq = con.execute("SELECT COUNT(*), COUNT(DISTINCT order_hour) FROM hourly_profitability").fetchone()
        add_check(checks, "UE-14", "hourly_profitability covers all 24 IST hours (0-23)", hr_cnt == hr_uniq == 24, f"{hr_cnt}/{hr_uniq}", "24/24")

        # 15. Night boundary exactness (00:00..03:59 only)
        bad_night = con.execute(
            "SELECT COUNT(*) FROM order_unit_economics WHERE is_night <> (order_hour IN (0, 1, 2, 3))"
        ).fetchone()[0]
        add_check(checks, "UE-15", "Night classification strictly covers IST hours 00:00 inclusive to 04:00 exclusive", bad_night == 0, bad_night, 0)
    finally:
        con.close()

    all_passed = all(c["status"] == "PASS" for c in checks)
    passed_cnt = sum(1 for c in checks if c["status"] == "PASS")
    failed_cnt = len(checks) - passed_cnt

    lines = [
        "# Unit Economics Validation Results — NightOwl Intelligence (Phase 3)",
        "",
        f"**Overall Status:** {'ALL PASSED' if all_passed else 'FAILURES DETECTED'} "
        f"({passed_cnt}/{len(checks)} checks passed, {failed_cnt} failed)  ",
        "**Executed Script:** [`src/validate_unit_economics.py`](../src/validate_unit_economics.py)  ",
        "**Database:** `data/processed/nightowl.duckdb`",
        "",
        "| Check ID | Status | Validation Check | Actual | Expected |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in checks:
        lines.append(
            f"| {c['check_id']} | **{c['status']}** | {c['description']} | `{c['actual']}` | `{c['expected']}` |"
        )
    lines.append("")
    (REPORTS_DIR / "unit_economics_validation.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"=== Phase 3 Validation: {passed_cnt}/{len(checks)} PASSED, {failed_cnt} FAILED ===")
    for c in checks:
        if c["status"] == "FAIL":
            print(f"  [FAIL] {c['check_id']}: {c['description']} (actual={c['actual']}, expected={c['expected']})")
    print(f"Saved: {REPORTS_DIR / 'unit_economics_validation.md'}")
    return checks, all_passed


if __name__ == "__main__":
    _, ok = run_validations()
    sys.exit(0 if ok else 1)

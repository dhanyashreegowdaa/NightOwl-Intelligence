"""Independent Phase 4 validation script for A/B experiment tables and results.

Verifies ITT row count, zero-order preservation, denominators, compliance,
no join multiplication, Phase 3 reconciliation, bootstrap reproducibility,
Holm adjustment, and raw file integrity. Writes reports/experiment_validation.md.

Usage (from repository root, inside .venv):
    python src/validate_experiment.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from src.experiment_analysis import BOOTSTRAP_ITERS, RANDOM_SEED, bootstrap_diff_ci, holm_adjust


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"
DUCKDB_PATH = PROCESSED_DIR / "nightowl.duckdb"


def add_check(checks: list[dict[str, Any]], cid: str, desc: str, passed: bool, actual: Any, expected: Any) -> None:
    checks.append({
        "check_id": cid,
        "status": "PASS" if passed else "FAIL",
        "description": desc,
        "actual": str(actual),
        "expected": str(expected),
    })


def run_validations() -> tuple[list[dict[str, Any]], bool]:
    checks: list[dict[str, Any]] = []
    cleaning_summary = json.loads((REPORTS_DIR / "cleaning_summary.json").read_text(encoding="utf-8"))
    exp_summary = json.loads((REPORTS_DIR / "experiment_summary.json").read_text(encoding="utf-8"))

    # 1. Raw files unchanged
    bad_raw = [
        k for k, h in cleaning_summary["raw_sha256_manifest"].items()
        if hashlib.sha256((RAW_DIR / k).read_bytes()).hexdigest() != h
    ]
    add_check(checks, "EXP-01", "All 9 raw files in data/raw/ remain unchanged (SHA-256)", len(bad_raw) == 0, f"changed={bad_raw}", "changed=[]")

    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        con.execute("SET TimeZone = 'Asia/Kolkata';")

        # 2. Exactly 1 row per assigned customer (42,000)
        u_cnt, u_uniq = con.execute("SELECT COUNT(*), COUNT(DISTINCT customer_id) FROM experiment_user_metrics").fetchone()
        a_cnt = con.execute("SELECT COUNT(*) FROM experiment_assignments_clean").fetchone()[0]
        add_check(checks, "EXP-02", "experiment_user_metrics has exactly 1 row per assigned customer", u_cnt == u_uniq == a_cnt == 42000, f"{u_cnt}/{u_uniq} vs assigned={a_cnt}", "42000/42000")

        # 3. Exact Parquet match
        pq_cnt = len(pd.read_parquet(PROCESSED_DIR / "experiment_user_metrics.parquet"))
        add_check(checks, "EXP-03", "experiment_user_metrics Parquet row count matches DuckDB", pq_cnt == u_cnt, pq_cnt, u_cnt)

        # 4. Denominators & zero-order night counts
        grp = con.execute("""
            SELECT experiment_group, COUNT(*),
                   SUM(CASE WHEN is_zero_delivered_post_launch_night THEN 1 ELSE 0 END),
                   SUM(CASE WHEN is_zero_delivered_full THEN 1 ELSE 0 END)
            FROM experiment_user_metrics GROUP BY 1 ORDER BY 1
        """).fetchall()
        ctrl_ok = grp[0][0] == "control" and grp[0][1] == 20902 and grp[0][2] == 16476 and grp[0][3] == 876
        trt_ok = grp[1][0] == "free_delivery" and grp[1][1] == 21098 and grp[1][2] == 16556 and grp[1][3] == 790
        add_check(checks, "EXP-04", "Exact group denominators and zero-order user counts verified", ctrl_ok and trt_ok, str(grp), "ctrl=(20902,16476,876), free=(21098,16556,790)")

        # 5. Valid treatment labels only & zero nulls on additive fields
        bad_lbl = con.execute("SELECT COUNT(*) FROM experiment_user_metrics WHERE experiment_group NOT IN ('control','free_delivery')").fetchone()[0]
        null_add = con.execute("SELECT COUNT(*) FROM experiment_user_metrics WHERE post_night_orders IS NULL OR post_night_cm_before_store_a IS NULL OR night_converted IS NULL").fetchone()[0]
        add_check(checks, "EXP-05", "Valid treatment labels only and zero NULLs in additive ITT fields", bad_lbl == 0 and null_add == 0, f"bad_lbl={bad_lbl}, null_add={null_add}", "0, 0")

        # 6. Conditional averages remain NULL for non-ordering night users
        bad_null_cond = con.execute("""
            SELECT COUNT(*) FROM experiment_user_metrics
            WHERE post_night_orders = 0
              AND (night_aov_gross_gmv IS NOT NULL OR night_avg_delivered_minutes IS NOT NULL OR night_on_time_rate IS NOT NULL)
        """).fetchone()[0]
        add_check(checks, "EXP-06", "Conditional metrics (AOV, duration, SLA) remain NULL for zero-order night users", bad_null_cond == 0, bad_null_cond, 0)

        # 7. Exact treatment compliance at night (0 cross-contamination)
        bad_comp = con.execute("SELECT COUNT(*) FROM experiment_user_metrics WHERE is_night_fee_compliant IS FALSE OR post_night_distinct_fees > 1").fetchone()[0]
        add_check(checks, "EXP-07", "100% night delivery-fee compliance and zero multi-fee contamination", bad_comp == 0, bad_comp, 0)

        # 8. Reconciliation against Phase 3 order_unit_economics
        p3_n, p3_gmv, p3_pre, p3_post, p3_ref = con.execute("""
            SELECT COUNT(*), SUM(gross_gmv), SUM(contribution_before_store_a), SUM(contribution_after_store_a), SUM(refund_amount)
            FROM order_unit_economics WHERE is_post_launch AND is_night
        """).fetchone()
        u_n, u_gmv, u_pre, u_post, u_ref = con.execute("""
            SELECT SUM(post_night_orders), SUM(post_night_gmv), SUM(post_night_cm_before_store_a), SUM(post_night_cm_after_store_a), SUM(post_night_refund_amount)
            FROM experiment_user_metrics
        """).fetchone()
        rec_ok = (
            int(p3_n) == int(u_n)
            and abs(float(p3_gmv) - float(u_gmv)) < 0.01
            and abs(float(p3_pre) - float(u_pre)) < 0.01
            and abs(float(p3_post) - float(u_post)) < 0.01
            and abs(float(p3_ref) - float(u_ref)) < 0.01
        )
        add_check(checks, "EXP-08", "Customer-level ITT sums reconcile identically with Phase 3 order_unit_economics", rec_ok, f"n={u_n}/{p3_n}, cm_pre={u_pre:.2f}/{p3_pre:.2f}, cm_post={u_post:.2f}/{p3_post:.2f}", "exact match")

        # 9. Pre-launch + Post-launch total order reconciliation
        tot_ue = con.execute("SELECT COUNT(*) FROM order_unit_economics").fetchone()[0]
        tot_em = con.execute("SELECT SUM(pre_launch_orders + post_day_orders + post_night_orders) FROM experiment_user_metrics").fetchone()[0]
        add_check(checks, "EXP-09", "Pre-launch + post-day + post-night orders sum equals total delivered orders", int(tot_em) == int(tot_ue), tot_em, tot_ue)

        # 10. City summary sums match overall ITT
        cs_n = con.execute("SELECT SUM(assigned_users) FROM experiment_city_summary").fetchone()[0]
        cs_ord = con.execute("SELECT SUM(total_night_orders) FROM experiment_city_summary").fetchone()[0]
        add_check(checks, "EXP-10", "experiment_city_summary sums match total assigned users and night orders", int(cs_n) == 42000 and int(cs_ord) == int(p3_n), f"users={cs_n}, orders={cs_ord}", f"users=42000, orders={p3_n}")

        # 11. Bootstrap reproducibility check on primary demand outcome
        udf = con.execute("SELECT experiment_group, post_night_orders FROM experiment_user_metrics").df()
        c_arr = udf.loc[udf["experiment_group"] == "control", "post_night_orders"].to_numpy()
        t_arr = udf.loc[udf["experiment_group"] == "free_delivery", "post_night_orders"].to_numpy()
        lo1, hi1 = bootstrap_diff_ci(c_arr, t_arr, n_iter=BOOTSTRAP_ITERS, seed=RANDOM_SEED + 1)
        prim = next(r for r in exp_summary["hypothesis_tests"] if r["metric"] == "post_night_orders")
        boot_ok = abs(lo1 - prim["boot_ci_95_low"]) < 1e-12 and abs(hi1 - prim["boot_ci_95_high"]) < 1e-12
        add_check(checks, "EXP-11", "Customer-level 10,000-iteration bootstrap CI is bit-for-bit reproducible", boot_ok, f"({lo1:.6f}, {hi1:.6f})", f"({prim['boot_ci_95_low']:.6f}, {prim['boot_ci_95_high']:.6f})")

        # 12. Holm adjustment monotonicity (adj_p >= raw_p and in [0,1])
        sec = [r for r in exp_summary["hypothesis_tests"] if r["family"] == "SECONDARY_ITT"]
        holm_ok = all(r["adj_p_value_holm"] is not None and r["raw_p_value"] - 1e-12 <= r["adj_p_value_holm"] <= 1.0 for r in sec)
        add_check(checks, "EXP-12", "Holm-Bonferroni adjusted p-values satisfy raw_p <= adj_p <= 1.0", holm_ok, f"checked={len(sec)} secondary tests", "all valid")

        # 13. Non-positive baseline relative lift safety
        neg_lifts_bad = [
            r["metric"] for r in exp_summary["hypothesis_tests"]
            if r["control_mean"] <= 0.0 and r["rel_lift_pct"] is not None
        ]
        add_check(checks, "EXP-13", "No misleading relative % lift reported on zero or negative baselines", len(neg_lifts_bad) == 0, f"bad={neg_lifts_bad}", "bad=[]")

        # 14. Required report CSVs exist
        req_csvs = [
            "experiment_integrity_checks.csv",
            "experiment_hypothesis_tests.csv",
            "experiment_city_analysis.csv",
            "experiment_incremental_economics.csv",
        ]
        missing_csvs = [f for f in req_csvs if not (REPORTS_DIR / f).exists()]
        add_check(checks, "EXP-14", "All required Phase 4 report CSVs exist", len(missing_csvs) == 0, f"missing={missing_csvs}", "missing=[]")
    finally:
        con.close()

    all_passed = all(c["status"] == "PASS" for c in checks)
    passed_cnt = sum(1 for c in checks if c["status"] == "PASS")
    failed_cnt = len(checks) - passed_cnt

    lines = [
        "# Experiment Validation Results — NightOwl Intelligence (Phase 4)",
        "",
        f"**Overall Status:** {'ALL PASSED' if all_passed else 'FAILURES DETECTED'} "
        f"({passed_cnt}/{len(checks)} checks passed, {failed_cnt} failed)  ",
        "**Executed Script:** [`src/validate_experiment.py`](../src/validate_experiment.py)  ",
        "**Database:** `data/processed/nightowl.duckdb`",
        "",
        "| Check ID | Status | Validation Check | Actual | Expected |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in checks:
        lines.append(f"| {c['check_id']} | **{c['status']}** | {c['description']} | `{c['actual']}` | `{c['expected']}` |")
    lines.append("")
    (REPORTS_DIR / "experiment_validation.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"=== Phase 4 Validation: {passed_cnt}/{len(checks)} PASSED, {failed_cnt} FAILED ===")
    for c in checks:
        if c["status"] == "FAIL":
            print(f"  [FAIL] {c['check_id']}: {c['description']} (actual={c['actual']}, expected={c['expected']})")
    print(f"Saved: {REPORTS_DIR / 'experiment_validation.md'}")
    return checks, all_passed


if __name__ == "__main__":
    _, ok = run_validations()
    sys.exit(0 if ok else 1)

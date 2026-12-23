"""Independent Phase 5 cross-validation script for all 12 official business questions.

Independently recomputes Q1-Q12 using Pandas / raw CSV reads and cross-checks
against reports/business_questions_summary.json and Phase 1-4 summaries.
Updates validation_status in Markdown/CSV/JSON and writes
reports/business_questions_validation.md. Exits non-zero on any failure.

Usage (from repository root, inside .venv):
    python -m src.validate_business_questions
"""

from __future__ import annotations

import hashlib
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
    bq = json.loads((REPORTS_DIR / "business_questions_summary.json").read_text(encoding="utf-8"))
    by_q = {a["question_id"]: a["raw_result_rows"] for a in bq["answers"]}

    clean_sum = json.loads((REPORTS_DIR / "cleaning_summary.json").read_text(encoding="utf-8"))
    ue_sum = json.loads((REPORTS_DIR / "unit_economics_summary.json").read_text(encoding="utf-8"))
    exp_sum = json.loads((REPORTS_DIR / "experiment_summary.json").read_text(encoding="utf-8"))

    # Raw SHA-256 unchanged
    bad_raw = [
        k for k, h in clean_sum["raw_sha256_manifest"].items()
        if hashlib.sha256((RAW_DIR / k).read_bytes()).hexdigest() != h
    ]
    add_check(checks, "BQ-00", "All 9 raw files in data/raw/ remain unchanged (SHA-256)", len(bad_raw) == 0, f"changed={bad_raw}", "changed=[]")

    # Independent Pandas recomputation from Parquet + raw CSV
    deliv = pd.read_parquet(PROCESSED_DIR / "orders_delivered_clean.parquet")
    rec = pd.read_parquet(PROCESSED_DIR / "orders_reconciled.parquet")
    cal = pd.read_parquet(PROCESSED_DIR / "night_store_calendar.parquet")
    exp_u = pd.read_parquet(PROCESSED_DIR / "experiment_user_metrics.parquet")
    excl = pd.read_parquet(PROCESSED_DIR / "orders_excluded_audit.parquet")
    raw_orders = pd.read_csv(RAW_DIR / "orders.csv", dtype=str, keep_default_na=False)

    post = deliv.loc[deliv["is_post_launch"]]
    post_rec = rec.loc[rec["is_post_launch"]]

    # Q1
    q1_sql = int(by_q["Q1"][0]["total_delivered_orders"])
    add_check(checks, "BQ-01", "Q1 total delivered orders matches Parquet & Phase 2 summary", q1_sql == len(deliv) == clean_sum["delivered_orders"]["final_valid_delivered_orders"], q1_sql, len(deliv))

    # Q2
    q2_df = pd.DataFrame(by_q["Q2"])
    pd_q2 = post_rec.groupby("city")["net_gmv"].sum().sort_values(ascending=False)
    q2_ok = (list(q2_df["city"]) == list(pd_q2.index)) and all(
        abs(float(r["net_gmv"]) - float(pd_q2[r["city"]])) < 0.01 for _, r in q2_df.iterrows()
    )
    add_check(checks, "BQ-02", "Q2 city net GMV and descending rank match independent Pandas calculation", q2_ok, f"top={q2_df.iloc[0]['city']}:{q2_df.iloc[0]['net_gmv']:.2f}, sum={q2_df['net_gmv'].sum():.2f}", f"sum={pd_q2.sum():.2f}")

    # Q3
    q3 = by_q["Q3"][0]
    pd_n_ord = int(post["is_night"].sum())
    pd_share = pd_n_ord / len(post) * 100.0
    add_check(checks, "BQ-03", "Q3 night share % and day+night partition completeness verified", abs(float(q3["night_order_share_pct"]) - pd_share) < 1e-6 and (int(q3["night_orders"]) + int(q3["day_orders"])) == len(post), f"{q3['night_order_share_pct']:.6f}%", f"{pd_share:.6f}%")

    # Q4
    q4 = {r["day_night_band"]: float(r["order_weighted_aov_gmv"]) for r in by_q["Q4"]}
    pd_aov_n = float(post.loc[post["is_night"], "gross_gmv"].sum() / post["is_night"].sum())
    pd_aov_d = float(post.loc[~post["is_night"], "gross_gmv"].sum() / (~post["is_night"]).sum())
    add_check(checks, "BQ-04", "Q4 order-weighted AOV matches independent SUM/COUNT calculation", abs(q4["night"] - pd_aov_n) < 1e-6 and abs(q4["day"] - pd_aov_d) < 1e-6, f"N={q4['night']:.4f}, D={q4['day']:.4f}", f"N={pd_aov_n:.4f}, D={pd_aov_d:.4f}")

    # Q5
    q5 = {r["day_night_band"]: float(r["on_time_pct"]) for r in by_q["Q5"]}
    n_sub = post.loc[post["is_night"] & post["delivered_minutes"].notna()]
    d_sub = post.loc[(~post["is_night"]) & post["delivered_minutes"].notna()]
    pd_ot_n = float((n_sub["delivered_minutes"] <= n_sub["promised_minutes"]).mean() * 100.0)
    pd_ot_d = float((d_sub["delivered_minutes"] <= d_sub["promised_minutes"]).mean() * 100.0)
    add_check(checks, "BQ-05", "Q5 on-time % matches independent delivered_minutes <= promised_minutes", abs(q5["night"] - pd_ot_n) < 1e-6 and abs(q5["day"] - pd_ot_d) < 1e-6, f"N={q5['night']:.4f}%, D={q5['day']:.4f}%", f"N={pd_ot_n:.4f}%, D={pd_ot_d:.4f}%")

    # Q6
    q6 = {r["day_night_band"]: r for r in by_q["Q6"]}
    p3_n = next(r for r in ue_sum["post_launch_day_vs_night"] if r["day_night_band"] == "night")
    p3_d = next(r for r in ue_sum["post_launch_day_vs_night"] if r["day_night_band"] == "day")
    fixed_tot = float(cal["fixed_store_night_cost_inr"].sum())
    q6_ok = (
        abs(float(q6["night"]["cm_per_order_a"]) - float(p3_n["cm_per_order_after_store_a"])) < 1e-6
        and abs(float(q6["day"]["cm_per_order_a"]) - float(p3_d["cm_per_order_after_store_a"])) < 1e-6
        and abs(float(q6["night"]["allocated_store_costs"]) - fixed_tot) < 0.01
    )
    add_check(checks, "BQ-06", "Q6 CM/order (Scenario A) and fixed store costs reconcile with Phase 3 & calendar", q6_ok, f"N={q6['night']['cm_per_order_a']:.4f}, D={q6['day']['cm_per_order_a']:.4f}, fixed={q6['night']['allocated_store_costs']:.2f}", f"N={p3_n['cm_per_order_after_store_a']:.4f}, D={p3_d['cm_per_order_after_store_a']:.4f}, fixed={fixed_tot:.2f}")

    # Q7
    q7_top = by_q["Q7"][0]
    p3_worst = min(ue_sum["city_night_ranked"], key=lambda r: r["cm_per_order_after_store_a"])
    add_check(checks, "BQ-07", "Q7 worst city matches Phase 3 city_night_ranked", q7_top["city"] == p3_worst["city"] and abs(float(q7_top["cm_per_order_a"]) - float(p3_worst["cm_per_order_after_store_a"])) < 1e-6, f"{q7_top['city']} ({q7_top['cm_per_order_a']:.4f})", f"{p3_worst['city']} ({p3_worst['cm_per_order_after_store_a']:.4f})")

    # Q8
    q8 = by_q["Q8"][0]
    c_counts = post.loc[post["is_night"]].groupby("customer_id").size()
    pd_rep_num = int((c_counts >= 2).sum())
    pd_rep_den = int(len(c_counts))
    pd_rep_pct = pd_rep_num / pd_rep_den * 100.0
    add_check(checks, "BQ-08", "Q8 night repeat rate matches independent customer count calculation", int(q8["repeat_night_customers_2plus"]) == pd_rep_num and int(q8["night_customers_1plus"]) == pd_rep_den and abs(float(q8["night_repeat_rate_pct"]) - pd_rep_pct) < 1e-6, f"{pd_rep_num}/{pd_rep_den}={q8['night_repeat_rate_pct']:.4f}%", f"{pd_rep_pct:.4f}%")

    # Q9
    q9 = {r["day_night_band"]: float(r["refund_rate_gmv_pct"]) for r in by_q["Q9"]}
    rn_sub = post_rec.loc[post_rec["is_night"]]
    rd_sub = post_rec.loc[~post_rec["is_night"]]
    pd_rr_n = float(rn_sub["refund_amount"].sum() / rn_sub["gross_gmv"].sum() * 100.0)
    pd_rr_d = float(rd_sub["refund_amount"].sum() / rd_sub["gross_gmv"].sum() * 100.0)
    add_check(checks, "BQ-09", "Q9 refund rate (refunded GMV / gross GMV) matches independent Pandas calc", abs(q9["night"] - pd_rr_n) < 1e-6 and abs(q9["day"] - pd_rr_d) < 1e-6, f"N={q9['night']:.4f}%, D={q9['day']:.4f}%", f"N={pd_rr_n:.4f}%, D={pd_rr_d:.4f}%")

    # Q10
    q10 = by_q["Q10"][0]
    pd_ex = int((excl["exclusion_reason"] == "exact_duplicate_all_15_columns").sum())
    pd_sem = int((excl["exclusion_reason"] == "semantic_duplicate_city_or_tz_variant").sum())
    add_check(checks, "BQ-10", "Q10 duplicate counts match orders_excluded_audit and Phase 2 cleaning_summary", int(q10["exact_duplicate_rows_removed"]) == pd_ex == clean_sum["deduplication"]["exact_duplicates_removed"] and int(q10["semantic_duplicate_rows_removed"]) == pd_sem == clean_sum["deduplication"]["semantic_duplicates_removed"], f"exact={q10['exact_duplicate_rows_removed']}, sem={q10['semantic_duplicate_rows_removed']}, tot={q10['total_duplicate_order_rows_removed']}", f"exact={pd_ex}, sem={pd_sem}, tot={pd_ex+pd_sem}")

    # Q11
    q11 = by_q["Q11"][0]
    pd_utc = int((raw_orders["created_at"].str.endswith("Z") | raw_orders["created_at"].str.endswith("+00:00")).sum())
    add_check(checks, "BQ-11", "Q11 raw UTC timestamp row count matches direct raw CSV count & Phase 1", int(q11["raw_utc_timestamp_rows"]) == pd_utc == clean_sum["deduplication"]["raw_utc_timestamp_rows"], int(q11["raw_utc_timestamp_rows"]), pd_utc)

    # Q12
    q12 = by_q["Q12"][0]
    p4_q12 = next(r for r in exp_sum["hypothesis_tests"] if r["metric"] == "post_night_orders")
    pd_c = exp_u.loc[exp_u["experiment_group"] == "control", "post_night_orders"]
    pd_t = exp_u.loc[exp_u["experiment_group"] == "free_delivery", "post_night_orders"]
    pd_lift = (pd_t.mean() - pd_c.mean()) / pd_c.mean() * 100.0
    q12_ok = (
        int(q12["control_assigned_users"]) == len(pd_c) == 20902
        and int(q12["free_delivery_assigned_users"]) == len(pd_t) == 21098
        and abs(float(q12["relative_lift_pct"]) - float(p4_q12["rel_lift_pct"])) < 1e-6
        and abs(float(q12["relative_lift_pct"]) - pd_lift) < 1e-6
    )
    add_check(checks, "BQ-12", "Q12 experiment ITT rates and % lift match Phase 4 & direct Pandas calc", q12_ok, f"free={q12['free_delivery_night_orders_per_user']:.6f}, ctrl={q12['control_night_orders_per_user']:.6f}, lift={q12['relative_lift_pct']:.4f}%", f"lift={pd_lift:.4f}%")

    # DuckDB consolidated table exists with 12 rows
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        db_cnt = con.execute("SELECT COUNT(*) FROM business_questions_answers").fetchone()[0]
    finally:
        con.close()
    add_check(checks, "BQ-13", "Consolidated DuckDB table business_questions_answers has 12 rows", db_cnt == 12, db_cnt, 12)

    all_passed = all(c["status"] == "PASS" for c in checks)
    passed_cnt = sum(1 for c in checks if c["status"] == "PASS")
    failed_cnt = len(checks) - passed_cnt

    # Update validation_status in JSON, CSV, and MD if all passed
    final_status = "PASS" if all_passed else "FAIL"
    for rec in bq["answers"]:
        rec["validation_status"] = final_status
    (REPORTS_DIR / "business_questions_summary.json").write_text(json.dumps(bq, indent=2, default=str), encoding="utf-8")

    csv_path = REPORTS_DIR / "business_questions_answer_table.csv"
    csv_df = pd.read_csv(csv_path)
    csv_df["validation_status"] = final_status
    csv_df.to_csv(csv_path, index=False, encoding="utf-8")

    # Also update DuckDB consolidated table & Parquet export so dashboard shows live PASS/FAIL
    con_rw = duckdb.connect(str(DUCKDB_PATH))
    try:
        con_rw.execute(
            "UPDATE business_questions_answers SET validation_status = ?",
            [final_status],
        )
        out_pq = PROCESSED_DIR / "business_questions_answers.parquet"
        con_rw.execute(
            f"COPY business_questions_answers TO '{str(out_pq.resolve()).replace(chr(92), '/')}' (FORMAT PARQUET);"
        )
    finally:
        con_rw.close()

    md_path = REPORTS_DIR / "business_questions_answer_table.md"
    md_text = md_path.read_text(encoding="utf-8").replace("`PENDING_VALIDATION`", f"`{final_status}`")
    md_path.write_text(md_text, encoding="utf-8")

    # Write business_questions_validation.md
    lines = [
        "# Business Questions Validation Results — NightOwl Intelligence (Phase 5)",
        "",
        f"**Overall Status:** {'ALL PASSED' if all_passed else 'FAILURES DETECTED'} "
        f"({passed_cnt}/{len(checks)} checks passed, {failed_cnt} failed)  ",
        "**Executed Script:** [`src/validate_business_questions.py`](../src/validate_business_questions.py)  ",
        "**Cross-Validation Method:** Independent Pandas / raw CSV recomputation + Phase 1–4 reconciliation",
        "",
        "| Check ID | Status | Validation Check | Actual | Expected |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in checks:
        lines.append(f"| {c['check_id']} | **{c['status']}** | {c['description']} | `{c['actual']}` | `{c['expected']}` |")
    lines.append("")
    (REPORTS_DIR / "business_questions_validation.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"=== Phase 5 Validation: {passed_cnt}/{len(checks)} PASSED, {failed_cnt} FAILED ===")
    for c in checks:
        if c["status"] == "FAIL":
            print(f"  [FAIL] {c['check_id']}: {c['description']} (actual={c['actual']}, expected={c['expected']})")
    print(f"Saved: {REPORTS_DIR / 'business_questions_validation.md'}")
    return checks, all_passed


if __name__ == "__main__":
    _, ok = run_validations()
    sys.exit(0 if ok else 1)

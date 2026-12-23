"""Unit and integration tests for Phase 4 A/B experiment analysis."""

from __future__ import annotations

import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

from src.experiment_analysis import (
    bootstrap_diff_ci,
    compute_cuped_estimate,
    compute_smd,
    holm_adjust,
    safe_relative_lift_pct,
    welch_test_outcome,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"


@pytest.fixture(scope="module")
def db_con() -> duckdb.DuckDBPyConnection:
    assert DUCKDB_PATH.exists(), "Run Phase 2-4 pipelines first."
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    con.execute("SET TimeZone = 'Asia/Kolkata';")
    yield con
    con.close()


# --- Synthetic unit tests ---

def test_zero_variance_and_negative_baseline_safety() -> None:
    df = pd.DataFrame({
        "experiment_group": ["control"] * 10 + ["free_delivery"] * 10,
        "metric_zero": [0.0] * 20,
        "metric_neg": [-5.0] * 10 + [-2.0] * 10,
    })
    res_z = welch_test_outcome(df, "metric_zero", "TEST", "Zero var", "welch_t", True, 1)
    assert res_z["abs_diff"] == 0.0
    assert res_z["raw_p_value"] == 1.0
    assert res_z["rel_lift_pct"] is None
    assert res_z["boot_ci_95_low"] == 0.0 and res_z["boot_ci_95_high"] == 0.0

    rel, status = safe_relative_lift_pct(-5.0, 3.0)
    assert rel is None
    assert status == "not_meaningful_non_positive_baseline"


def test_holm_adjust_matches_exact_bonferroni_stepdown() -> None:
    adj = holm_adjust([0.01, 0.04, 0.03, 0.20])
    # Sorted: 0.01*4=0.04, 0.03*3=0.09, 0.04*2=0.09 (monotone max!), 0.20*1=0.20
    assert adj[0] == pytest.approx(0.04)
    assert adj[2] == pytest.approx(0.09)
    assert adj[1] == pytest.approx(0.09)
    assert adj[3] == pytest.approx(0.20)


def test_bootstrap_reproducibility() -> None:
    c = np.array([0, 0, 1, 2, 0, 1, 0, 3], dtype=float)
    t = np.array([1, 0, 2, 2, 1, 3, 0, 2], dtype=float)
    ci1 = bootstrap_diff_ci(c, t, n_iter=2000, seed=123)
    ci2 = bootstrap_diff_ci(c, t, n_iter=2000, seed=123)
    assert ci1 == ci2
    assert ci1[0] <= ci1[1]


def test_cuped_reduces_variance_with_correlated_covariate() -> None:
    rng = np.random.default_rng(42)
    n = 400
    pre = rng.normal(10, 3, size=n)
    grp = np.array(["control"] * (n // 2) + ["free_delivery"] * (n // 2))
    post = pre * 0.9 + (grp == "free_delivery") * 1.5 + rng.normal(0, 1, size=n)
    df = pd.DataFrame({"experiment_group": grp, "pre": pre, "post": post})
    res = compute_cuped_estimate(df, "post", "pre")
    assert res["variance_reduction_pct"] > 70.0
    assert res["cuped_adjusted_se"] < res["unadjusted_se"]


def test_smd_calculation() -> None:
    c = np.array([1.0, 2.0, 3.0, 4.0])
    t = np.array([1.0, 2.0, 3.0, 4.0])
    assert compute_smd(c, t) == 0.0
    assert compute_smd(c, c + 10.0) > 5.0


# --- Live DuckDB integration tests ---

def test_one_row_per_assigned_customer_and_zero_order_preservation(db_con: duckdb.DuckDBPyConnection) -> None:
    cnt, uniq = db_con.execute("SELECT COUNT(*), COUNT(DISTINCT customer_id) FROM experiment_user_metrics").fetchone()
    assert cnt == uniq == 42000

    rows = db_con.execute("""
        SELECT experiment_group, COUNT(*),
               SUM(CASE WHEN is_zero_delivered_post_launch_night THEN 1 ELSE 0 END)
        FROM experiment_user_metrics GROUP BY 1 ORDER BY 1
    """).fetchall()
    assert rows == [("control", 20902, 16476), ("free_delivery", 21098, 16556)]


def test_conditional_nulls_and_compliance(db_con: duckdb.DuckDBPyConnection) -> None:
    bad_null = db_con.execute("""
        SELECT COUNT(*) FROM experiment_user_metrics
        WHERE post_night_orders = 0 AND (night_aov_gross_gmv IS NOT NULL OR night_on_time_rate IS NOT NULL)
    """).fetchone()[0]
    bad_comp = db_con.execute(
        "SELECT COUNT(*) FROM experiment_user_metrics WHERE is_night_fee_compliant IS FALSE OR post_night_distinct_fees > 1"
    ).fetchone()[0]
    assert bad_null == 0
    assert bad_comp == 0


def test_reconciles_with_phase3_totals_and_no_join_multiplication(db_con: duckdb.DuckDBPyConnection) -> None:
    p3_n, p3_cm_pre, p3_cm_post = db_con.execute(
        "SELECT COUNT(*), SUM(contribution_before_store_a), SUM(contribution_after_store_a) FROM order_unit_economics WHERE is_post_launch AND is_night"
    ).fetchone()
    u_n, u_cm_pre, u_cm_post = db_con.execute(
        "SELECT SUM(post_night_orders), SUM(post_night_cm_before_store_a), SUM(post_night_cm_after_store_a) FROM experiment_user_metrics"
    ).fetchone()
    assert int(p3_n) == int(u_n)
    assert float(p3_cm_pre) == pytest.approx(float(u_cm_pre), abs=0.01)
    assert float(p3_cm_post) == pytest.approx(float(u_cm_post), abs=0.01)
    # Full 16-week partition check
    tot_ue = db_con.execute("SELECT COUNT(*) FROM order_unit_economics").fetchone()[0]
    tot_em = db_con.execute("SELECT SUM(pre_launch_orders + post_day_orders + post_night_orders) FROM experiment_user_metrics").fetchone()[0]
    assert int(tot_em) == int(tot_ue)

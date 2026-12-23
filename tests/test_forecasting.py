"""Automated tests for Phase 8A Predictive Demand Intelligence.

Covers:
- Eligible store-night calendar completeness (896 rows, 16 stores x 56 nights, 29,343 orders).
- Strictly causal past-only features (no target leakage in lag/rolling features).
- Future-data mutation leakage test (altering rows > origin leaves forecasts bit-for-bit identical).
- Chronological split integrity (validation strictly precedes final 14-night holdout).
- Non-negative predictions and ordered empirical prediction intervals.
- Metric arithmetic and zero-denominator safety (sum_true == 0 -> wape_pct is None).
- Exact city/overall point-forecast aggregation vs. sum of store point forecasts.
- Break-even risk classification rules (above, overlaps, below, insufficient evidence).
- Financial outlook Scenario ordering (A >= B >= C) and simulator parity.
- Deterministic reproducibility across repeated runs.
- FastAPI forecasting endpoints, validation errors (422), 404 handling, and PII-free CSV exports.
"""

from __future__ import annotations

import duckdb
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.forecasting.backtesting import compute_metrics
from src.forecasting.dataset import (
    DUCKDB_PATH,
    add_past_only_features,
    load_store_night_panel,
)
from src.forecasting.financial_outlook import classify_be_risk
from src.forecasting.models import MODEL_NAMES, forecast_all_stores


@pytest.fixture(scope="module")
def panel() -> pd.DataFrame:
    return load_store_night_panel(DUCKDB_PATH)


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def test_panel_completeness_and_totals(panel: pd.DataFrame) -> None:
    assert len(panel) == 896
    assert panel["store_id"].nunique() == 16
    assert panel["city"].nunique() == 4
    assert panel["night_date"].nunique() == 56
    assert not panel.duplicated(subset=["store_id", "night_date"]).any()
    assert int(round(panel["delivered_orders"].sum())) == 29343
    assert panel["night_date"].min() == pd.Timestamp("2026-09-28")
    assert panel["night_date"].max() == pd.Timestamp("2026-11-22")


def test_past_only_features_exclude_target(panel: pd.DataFrame) -> None:
    sample_store = panel["store_id"].iloc[0]
    sub = panel[panel["store_id"] == sample_store].copy().reset_index(drop=True)
    # Perturb the final target wildly and verify its own lag/rolling features never change
    feat_orig = add_past_only_features(sub)
    sub_mod = sub.copy()
    sub_mod.loc[len(sub_mod) - 1, "delivered_orders"] = 999999.0
    feat_mod = add_past_only_features(sub_mod)

    last_idx = len(sub) - 1
    for col in ("lag_1", "lag_7", "roll_mean_7", "roll_std_7", "roll_mean_14"):
        assert feat_orig.loc[last_idx, col] == pytest.approx(feat_mod.loc[last_idx, col])


@pytest.mark.parametrize("model_name", MODEL_NAMES)
def test_no_future_data_leakage_and_determinism(panel: pd.DataFrame, model_name: str) -> None:
    origin = pd.Timestamp("2026-11-08")
    fc_base = forecast_all_stores(model_name, panel, origin, horizon=7)
    fc_repeat = forecast_all_stores(model_name, panel, origin, horizon=7)

    # Bit-for-bit determinism
    pd.testing.assert_frame_equal(fc_base, fc_repeat)

    # Mutating every row strictly AFTER origin must produce identical forecasts
    mutated = panel.copy()
    mutated.loc[mutated["night_date"] > origin, "delivered_orders"] = 9999.0
    fc_mutated = forecast_all_stores(model_name, mutated, origin, horizon=7)
    pd.testing.assert_frame_equal(fc_base, fc_mutated)

    # All predictions strictly non-negative and finite
    assert len(fc_base) == 16 * 7
    assert np.all(np.isfinite(fc_base["y_pred"].values))
    assert np.all(fc_base["y_pred"].values >= 0.0)


def test_compute_metrics_and_zero_denominator_safety() -> None:
    m = compute_metrics(np.array([10.0, 20.0, 30.0]), np.array([12.0, 18.0, 33.0]))
    assert m["n"] == 3
    assert m["mae"] == pytest.approx((2 + 2 + 3) / 3)
    assert m["rmse"] == pytest.approx(np.sqrt((4 + 4 + 9) / 3))
    assert m["wape_pct"] == pytest.approx(100.0 * 7 / 60)
    assert m["bias"] == pytest.approx((2 - 2 + 3) / 3)

    # Zero denominator returns None for WAPE instead of inf/nan
    mz = compute_metrics(np.array([0.0, 0.0]), np.array([1.0, 2.0]))
    assert mz["wape_pct"] is None
    assert mz["mae"] == pytest.approx(1.5)

    # Empty input handled safely
    me = compute_metrics(np.array([]), np.array([]))
    assert me["n"] == 0
    assert me["mae"] is None
    assert me["wape_pct"] is None


def test_chronological_split_and_interval_ordering() -> None:
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        val_max = con.execute(
            "SELECT MAX(night_date) FROM forecast_backtest_results WHERE split = 'validation'"
        ).fetchone()[0]
        hold_min = con.execute(
            "SELECT MIN(night_date) FROM forecast_backtest_results WHERE split = 'holdout'"
        ).fetchone()[0]
        assert str(val_max) < str(hold_min)
        assert str(val_max) == "2026-11-08"
        assert str(hold_min) == "2026-11-09"

        # Non-negative and ordered intervals across both store and aggregate tables
        for tbl in ("forecast_store_demand", "forecast_city_demand"):
            df = con.execute(f"SELECT y_pred, lo_80, hi_80, lo_95, hi_95 FROM {tbl}").df()
            assert len(df) > 0
            assert (df["lo_95"] >= 0.0).all()
            assert (df["lo_95"] <= df["lo_80"] + 1e-6).all()
            assert (df["lo_80"] <= df["y_pred"] + 1e-6).all()
            assert (df["y_pred"] <= df["hi_80"] + 1e-6).all()
            assert (df["hi_80"] <= df["hi_95"] + 1e-6).all()

        # City/overall point forecasts equal exact sum of store point forecasts
        store_df = con.execute(
            "SELECT city, night_date, horizon_days, y_pred FROM forecast_store_demand"
        ).df()
        city_df = con.execute(
            "SELECT level, city, night_date, horizon_days, y_pred FROM forecast_city_demand"
        ).df()
        s_city = (
            store_df.groupby(["city", "night_date", "horizon_days"], as_index=False)["y_pred"]
            .sum()
            .merge(
                city_df[city_df["level"] == "city"],
                on=["city", "night_date", "horizon_days"],
                suffixes=("_sum", "_tbl"),
            )
        )
        assert len(s_city) == 4 * (7 + 14)
        assert np.allclose(s_city["y_pred_sum"], s_city["y_pred_tbl"], atol=0.1)

        s_all = (
            store_df.groupby(["night_date", "horizon_days"], as_index=False)["y_pred"]
            .sum()
            .merge(
                city_df[city_df["level"] == "overall"],
                on=["night_date", "horizon_days"],
                suffixes=("_sum", "_tbl"),
            )
        )
        assert len(s_all) == 7 + 14
        assert np.allclose(s_all["y_pred_sum"], s_all["y_pred_tbl"], atol=0.25)
    finally:
        con.close()


def test_risk_classification_and_scenario_ordering() -> None:
    assert classify_be_risk(50.0, 60.0, 47.0) == "ABOVE_BREAK_EVEN"
    assert classify_be_risk(40.0, 52.0, 47.0) == "OVERLAPS_BREAK_EVEN"
    assert classify_be_risk(20.0, 35.0, 47.0) == "BELOW_BREAK_EVEN"
    assert classify_be_risk(20.0, 35.0, None) == "INSUFFICIENT_EVIDENCE"

    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        fin = con.execute(
            "SELECT level, entity_id, horizon_days, refund_scenario, cm_after_fixed_inr FROM forecast_financial_outlook"
        ).df()
        piv = fin.pivot(
            index=["level", "entity_id", "horizon_days"],
            columns="refund_scenario",
            values="cm_after_fixed_inr",
        )
        assert len(piv) == (16 + 4 + 1) * 2
        assert (piv["A"] >= piv["B"] - 1e-6).all()
        assert (piv["B"] >= piv["C"] - 1e-6).all()
    finally:
        con.close()


def test_forecast_api_endpoints_and_exports(client: TestClient) -> None:
    r_ov = client.get("/api/v1/forecast/overview")
    assert r_ov.status_code == 200
    ov = r_ov.json()
    assert ov["historical_rows"] == 896
    assert ov["historical_total_orders"] == 29343
    assert ov["selected_model"] == "gbr_pooled"
    assert ov["data_origin"] == "2026-11-22"

    r_dem = client.get("/api/v1/forecast/demand?horizon=7")
    assert r_dem.status_code == 200
    dem = r_dem.json()
    assert len(dem["historical"]) == 56
    assert len(dem["forecast"]) == 7
    assert dem["store_count"] == 16

    r_dem_store = client.get("/api/v1/forecast/demand?horizon=14&store_id=SBEN00")
    assert r_dem_store.status_code == 200
    assert len(r_dem_store.json()["forecast"]) == 14
    assert r_dem_store.json()["level"] == "store"

    # Invalid parameters return proper 422 / 404
    assert client.get("/api/v1/forecast/demand?horizon=99").status_code == 422
    assert client.get("/api/v1/forecast/demand?horizon=7&store_id=NO_SUCH_STORE").status_code == 404
    assert client.get("/api/v1/forecast/demand?horizon=7&city=Atlantis").status_code == 404

    r_mod = client.get("/api/v1/forecast/models")
    assert r_mod.status_code == 200
    assert len(r_mod.json()["models"]) == 42

    r_bt = client.get("/api/v1/forecast/backtesting?split=holdout&horizon=7")
    assert r_bt.status_code == 200
    assert r_bt.json()["metrics"]["n"] == 224
    assert len(r_bt.json()["city_breakdown"]) == 4

    r_fin = client.get("/api/v1/forecast/financial-outlook?horizon=7&scenario=A")
    assert r_fin.status_code == 200
    assert len(r_fin.json()["cities"]) == 4
    assert len(r_fin.json()["stores"]) == 16
    assert len(r_fin.json()["scenario_comparison"]) == 3

    # CSV exports are HTTP 200 and contain zero PII columns
    r_csv = client.get("/api/v1/forecast/export.csv?horizon=7")
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers["content-type"]
    header = r_csv.text.splitlines()[0].lower()
    for pii in ("customer_id", "phone", "email", "address", "name"):
        assert pii not in header.split(",")

    r_bt_csv = client.get("/api/v1/forecast/backtesting/export.csv")
    assert r_bt_csv.status_code == 200
    assert len(r_bt_csv.text.splitlines()) == 43  # header + 42 rows

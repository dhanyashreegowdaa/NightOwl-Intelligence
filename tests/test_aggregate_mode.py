"""Regression, parity, privacy, and missing-data tests for aggregate-snapshot mode."""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.services import aggregate_store, analytics, forecasting_service, optimizer_service
from src.export_aggregate_snapshot import FORBIDDEN_KEYS, MIN_CELL_THRESHOLD, OUTPUT_PATH
from src.optimization import constraints as opt_constraints


def _assert_close(a, b, tol=1e-4, label=""):
    if a is None or b is None:
        assert a is b, f"{label}: expected {a} == {b}"
        return
    assert math.isclose(float(a), float(b), rel_tol=tol, abs_tol=1e-3), f"{label}: {a} != {b}"


def _scan_keys(obj, found):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_KEYS:
                found.append(str(k))
            _scan_keys(v, found)
    elif isinstance(obj, list):
        for item in obj:
            _scan_keys(item, found)


def test_aggregate_snapshot_exists_and_privacy_safe():
    assert OUTPUT_PATH.is_file(), f"Missing {OUTPUT_PATH}; run python -m src.export_aggregate_snapshot"
    raw = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
    found = []
    _scan_keys(raw, found)
    assert found == [], f"Forbidden identifier keys found: {found}"

    # Verify minimum cell counts >= 10 across every cube & histogram
    min_cells = raw["meta"]["min_cell_counts"]
    for name, val in min_cells.items():
        assert val >= MIN_CELL_THRESHOLD, f"{name}: min cell {val} < {MIN_CELL_THRESHOLD}"

    # Double-check raw rows independently
    for r in raw["cubes"]["daily_city_band_arm"]:
        assert r["orders"] >= MIN_CELL_THRESHOLD
    for r in raw["cubes"]["week_hour_arm"]:
        assert r["orders"] >= MIN_CELL_THRESHOLD
    for r in raw["cubes"]["post_city_hour_arm"]:
        assert r["orders"] >= MIN_CELL_THRESHOLD
    for r in raw["cubes"]["post_city_store_band_arm"]:
        assert r["orders"] >= MIN_CELL_THRESHOLD
    for r in raw["tables"]["store_night_profitability"]:
        assert r["delivered_orders"] >= MIN_CELL_THRESHOLD


def test_duckdb_vs_aggregate_exact_parity(monkeypatch):
    # First capture authoritative DuckDB outputs
    monkeypatch.setenv("DATA_MODE", "duckdb")
    monkeypatch.delenv("AGGREGATE_SNAPSHOT_PATH", raising=False)
    opt_constraints._cached_ctx_clear = None  # noop marker

    db_ov = analytics.get_overview(date(2026, 9, 28), date(2026, 11, 22), None, "A", "all")
    db_ov_b = analytics.get_overview(date(2026, 9, 28), date(2026, 11, 22), None, "B", "all")
    db_ov_c = analytics.get_overview(date(2026, 9, 28), date(2026, 11, 22), None, "C", "all")
    db_w9_all = analytics.get_overview(date(2026, 9, 28), date(2026, 10, 4), None, "A", "all")
    db_w9_ctl = analytics.get_overview(date(2026, 9, 28), date(2026, 10, 4), None, "A", "control")
    db_w9_trt = analytics.get_overview(date(2026, 9, 28), date(2026, 10, 4), None, "A", "free_delivery")
    db_blr = analytics.get_overview(date(2026, 9, 28), date(2026, 11, 22), ["Bengaluru"], "A", "all")
    db_fin = analytics.get_financials(date(2026, 9, 28), date(2026, 11, 22), None, None, "night", "A", "all")
    db_mkt = analytics.get_markets(date(2026, 9, 28), date(2026, 11, 22), None, None, "A", "all")
    db_ops = analytics.get_operations(date(2026, 9, 28), date(2026, 11, 22), None, None, "all")
    db_sim = analytics.get_simulator_baseline()
    db_bq = analytics.get_business_answers()
    db_fc_d = forecasting_service.get_forecast_demand(7, None, None)
    db_fc_bt = forecasting_service.get_forecast_backtesting("gbr_pooled", "holdout", 7, None)
    db_fc_fin = forecasting_service.get_forecast_financial_outlook(14, "A", None)

    # Now switch strictly to aggregate_snapshot mode
    monkeypatch.setenv("DATA_MODE", "aggregate")
    monkeypatch.setenv("AGGREGATE_SNAPSHOT_PATH", str(OUTPUT_PATH))
    assert aggregate_store.active_data_mode() == "aggregate_snapshot"

    ag_ov = analytics.get_overview(date(2026, 9, 28), date(2026, 11, 22), None, "A", "all")
    ag_ov_b = analytics.get_overview(date(2026, 9, 28), date(2026, 11, 22), None, "B", "all")
    ag_ov_c = analytics.get_overview(date(2026, 9, 28), date(2026, 11, 22), None, "C", "all")
    ag_w9_all = analytics.get_overview(date(2026, 9, 28), date(2026, 10, 4), None, "A", "all")
    ag_w9_ctl = analytics.get_overview(date(2026, 9, 28), date(2026, 10, 4), None, "A", "control")
    ag_w9_trt = analytics.get_overview(date(2026, 9, 28), date(2026, 10, 4), None, "A", "free_delivery")
    ag_blr = analytics.get_overview(date(2026, 9, 28), date(2026, 11, 22), ["Bengaluru"], "A", "all")
    ag_fin = analytics.get_financials(date(2026, 9, 28), date(2026, 11, 22), None, None, "night", "A", "all")
    ag_mkt = analytics.get_markets(date(2026, 9, 28), date(2026, 11, 22), None, None, "A", "all")
    ag_ops = analytics.get_operations(date(2026, 9, 28), date(2026, 11, 22), None, None, "all")
    ag_sim = analytics.get_simulator_baseline()
    ag_bq = analytics.get_business_answers()
    ag_fc_d = forecasting_service.get_forecast_demand(7, None, None)
    ag_fc_bt = forecasting_service.get_forecast_backtesting("gbr_pooled", "holdout", 7, None)
    ag_fc_fin = forecasting_service.get_forecast_financial_outlook(14, "A", None)

    for label, d_src, a_src in [
        ("ov_A", db_ov["kpis"], ag_ov["kpis"]),
        ("ov_B", db_ov_b["kpis"], ag_ov_b["kpis"]),
        ("ov_C", db_ov_c["kpis"], ag_ov_c["kpis"]),
        ("w9_all", db_w9_all["kpis"], ag_w9_all["kpis"]),
        ("w9_ctl", db_w9_ctl["kpis"], ag_w9_ctl["kpis"]),
        ("w9_trt", db_w9_trt["kpis"], ag_w9_trt["kpis"]),
        ("blr", db_blr["kpis"], ag_blr["kpis"]),
    ]:
        for k, v in d_src.items():
            _assert_close(v, a_src[k], label=f"{label}.{k}")

    # Financials selected + hourly
    for k in ("orders", "gross_gmv", "net_gmv", "refund_amount", "cm_before_store", "cm_after_store", "on_time_pct"):
        _assert_close(db_fin["selected"][k], ag_fin["selected"][k], label=f"fin.{k}")
    assert len(db_fin["hourly"]) == len(ag_fin["hourly"]) == 24
    for dh, ah in zip(db_fin["hourly"], ag_fin["hourly"]):
        assert dh["order_hour"] == ah["order_hour"]
        assert dh["orders"] == ah["orders"]
        _assert_close(dh["cm_after_store"], ah["cm_after_store"], label=f"hourly_{dh['order_hour']}")

    # Markets + ops + simulator + 12 business answers
    assert len(db_mkt["store_nights"]) == len(ag_mkt["store_nights"]) == 896
    for k in ("unique_night_customers", "one_time_customers", "repeat_customers", "repeat_rate_pct"):
        _assert_close(db_ops["customer_summary"][k], ag_ops["customer_summary"][k], label=f"ops.{k}")
    for k, v in db_sim["baseline_result"].items():
        if isinstance(v, (int, float)):
            _assert_close(v, ag_sim["baseline_result"][k], label=f"sim.{k}")
    assert db_bq["count"] == ag_bq["count"] == 12
    assert [r["final_answer"] for r in db_bq["answers"]] == [r["final_answer"] for r in ag_bq["answers"]]

    # Forecasting parity
    assert db_fc_d["forecast"] == ag_fc_d["forecast"]
    assert db_fc_bt["metrics"] == ag_fc_bt["metrics"]
    assert db_fc_fin["overall"]["cm_after_fixed_inr"] == ag_fc_fin["overall"]["cm_after_fixed_inr"]


def test_aggregate_mode_disclosures_and_no_fake_values(monkeypatch):
    monkeypatch.setenv("DATA_MODE", "aggregate")
    monkeypatch.setenv("AGGREGATE_SNAPSHOT_PATH", str(OUTPUT_PATH))
    client = TestClient(app)

    # Health honesty: duckdb_active must be False when aggregate mode serves
    h = client.get("/api/v1/health")
    assert h.status_code == 200
    hj = h.json()
    assert hj["status"] == "ok"
    assert hj["data_mode"] == "aggregate_snapshot"
    assert hj["duckdb_active"] is False
    assert hj["aggregate_snapshot_exists"] is True
    assert len(hj["disclosures"]) >= 1

    # Custom multi-city date range must NOT fabricate or sum distinct customer counts
    ov_custom = client.get("/api/v1/overview?start_date=2026-10-01&end_date=2026-10-15&cities=Bengaluru,Mumbai").json()
    assert ov_custom["kpis"]["night_repeat_rate_pct"] is None
    assert ov_custom["kpis"]["night_customers_1plus"] is None
    assert "never summed" in ov_custom["meta"]["fixed_cost_allocation_note"]

    # Single-arm markets view must NOT expose <10-order store-night x arm heatmap rows
    mkt_ctl = client.get("/api/v1/markets?experiment_group=control").json()
    assert mkt_ctl["store_nights"] == []
    assert "omitted" in mkt_ctl["meta"]["fixed_cost_allocation_note"]

    # Optimizer, Decision Intelligence, and Research still work cleanly via aggregate_store
    optimizer_service._cached_ctx.cache_clear()
    opt_res = client.get("/api/v1/optimizer/baseline")
    assert opt_res.status_code == 200
    dec_res = client.get("/api/v1/decisions/baseline")
    assert dec_res.status_code == 200
    rq_res = client.post("/api/v1/research/query", json={"question": "Why are late-night orders losing money?"})
    assert rq_res.status_code == 200
    assert rq_res.json()["status"] == "COMPLETED"
    assert rq_res.json()["intent"] == "financial_performance"
    optimizer_service._cached_ctx.cache_clear()


def test_missing_data_behavior_returns_degraded(monkeypatch):
    monkeypatch.setenv("DATA_MODE", "aggregate")
    monkeypatch.setenv("AGGREGATE_SNAPSHOT_PATH", "C:/nonexistent/aggregate_snapshot.json")
    client = TestClient(app)
    h = client.get("/api/v1/health")
    assert h.status_code == 200
    hj = h.json()
    assert hj["status"] == "degraded"
    assert hj["data_mode"] == "unavailable"
    assert hj["aggregate_snapshot_exists"] is False
    assert hj["duckdb_active"] is False

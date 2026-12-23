"""Integration tests for Phase 6B FastAPI read-only analytics backend."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_health_and_filters() -> None:
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["duckdb_read_only"] is True
    assert body["data_mode"] == "historical_snapshot"

    rf = client.get("/api/v1/filters")
    assert rf.status_code == 200
    fb = rf.json()
    assert fb["cities"] == ["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"]
    assert len(fb["stores"]) == 28


def test_overview_matches_validated_duckdb_baseline() -> None:
    r = client.get("/api/v1/overview?start_date=2026-09-28&end_date=2026-11-22&scenario=A")
    assert r.status_code == 200
    k = r.json()["kpis"]
    assert k["delivered_orders_16wk"] == 316981
    assert k["selected_orders"] == 173726
    assert k["night_orders"] == 29343
    assert k["night_order_share_pct"] == pytest.approx(16.89039, rel=1e-4)
    assert k["post_launch_net_gmv"] == pytest.approx(95121024.41, abs=0.05)
    assert k["night_cm_after_store"] == pytest.approx(-631513.43, abs=0.05)
    assert k["night_cm_per_order"] == pytest.approx(-21.521775, rel=1e-4)
    assert k["night_store_nights"] == 896
    assert k["orders_per_store_night"] == pytest.approx(32.748884, rel=1e-4)
    assert k["break_even_orders_continuous"] == pytest.approx(47.218592, rel=1e-4)
    assert k["break_even_orders_rounded"] == 48


def test_financials_day_zero_fixed_cost_and_scenarios() -> None:
    r = client.get("/api/v1/financials?start_date=2026-09-28&end_date=2026-11-22&band=day&scenario=A")
    assert r.status_code == 200
    sel = r.json()["selected"]
    assert sel["orders"] == 144383
    assert sel["fixed_store_costs"] == 0.0
    assert sel["cm_after_per_order"] == pytest.approx(97.174278, rel=1e-4)

    rc = client.get("/api/v1/financials?start_date=2026-09-28&end_date=2026-11-22&band=night&scenario=C")
    assert rc.status_code == 200
    assert rc.json()["selected"]["cm_after_per_order"] == pytest.approx(-34.437914, rel=1e-4)


def test_markets_and_empty_selection_and_bad_dates() -> None:
    rm = client.get("/api/v1/markets?cities=Hyderabad&scenario=A")
    assert rm.status_code == 200
    mb = rm.json()
    assert len(mb["cities"]) == 1
    assert mb["cities"][0]["store_nights"] == 224
    assert mb["cities"][0]["cm_per_order"] == pytest.approx(-52.143089, rel=1e-4)

    # Empty pre-launch night range -> safe zero response (no 500, no NaN!)
    re = client.get("/api/v1/overview?start_date=2026-08-03&end_date=2026-08-05&cities=Bengaluru&scenario=A")
    assert re.status_code == 200
    assert re.json()["kpis"]["night_orders"] == 0
    assert re.json()["kpis"]["night_cm_per_order"] is None

    rb = client.get("/api/v1/overview?start_date=2026-11-22&end_date=2026-09-28")
    assert rb.status_code == 400


def test_operations_and_experiment_and_answers_and_dq() -> None:
    ro = client.get("/api/v1/operations")
    assert ro.status_code == 200
    assert ro.json()["customer_summary"]["repeat_rate_pct"] == pytest.approx(85.715879, rel=1e-4)

    rexp = client.get("/api/v1/experiment")
    assert rexp.status_code == 200
    eb = rexp.json()
    assert eb["scope_fixed"] is True
    assert eb["population"]["total_assigned"] == 42000
    assert eb["population"]["control"] == 20902
    assert eb["population"]["free_delivery"] == 21098

    rbq = client.get("/api/v1/business-answers")
    assert rbq.status_code == 200
    assert rbq.json()["count"] == 12
    assert all(a["validation_status"] == "PASS" for a in rbq.json()["answers"])

    rcsv = client.get("/api/v1/business-answers/export.csv")
    assert rcsv.status_code == 200
    assert "Q1" in rcsv.text and "Q12" in rcsv.text

    rdq = client.get("/api/v1/data-quality")
    assert rdq.status_code == 200
    assert len(rdq.json()["manifest"]) == 9

    rmet = client.get("/api/v1/metrics?metric_id=night_cm_after_fixed")
    assert rmet.status_code == 200
    assert rmet.json()["metric"]["id"] == "night_cm_after_fixed"
    assert client.get("/api/v1/metrics?metric_id=nonexistent").status_code == 404


def test_simulator_baseline_and_unattainable_break_even() -> None:
    rb = client.get("/api/v1/simulator/baseline")
    assert rb.status_code == 200
    base = rb.json()["baseline_inputs"]
    assert rb.json()["baseline_result"]["cm_after_store"] == pytest.approx(-631513.43, abs=0.05)

    # Round-trip POST baseline
    rr = client.post("/api/v1/simulator/run", json=base)
    assert rr.status_code == 200
    assert rr.json()["delta_vs_baseline"]["cm_after_store"] == pytest.approx(0.0, abs=0.05)

    # Negative variable contribution -> unattainable break-even safely serialized as null
    bad = {**base, "avg_basket_gmv": 150.0, "avg_delivery_fee": 0.0}
    rneg = client.post("/api/v1/simulator/run", json=bad)
    assert rneg.status_code == 200
    res_neg = rneg.json()["result"]
    assert res_neg["break_even_orders_continuous"] is None
    assert res_neg["break_even_status"] == "UNATTAINABLE_NON_POSITIVE_CONTRIBUTION"

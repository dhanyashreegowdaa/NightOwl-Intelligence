"""Automated regression & mathematical validation tests for Phase 8B Optimizer."""

from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.dashboard.simulator import compute_scenario
from src.optimization.constraints import (
    VariableBound,
    build_default_bounds,
    load_baseline_context,
    resolve_scope_baseline,
    validate_variable_bounds,
)
from src.optimization.objectives import evaluate_candidate, vector_to_inputs
from src.optimization.pareto import compute_pareto_analysis, extract_pareto_indices, is_dominated
from src.optimization.portfolio import evaluate_portfolio, run_preset_portfolios
from src.optimization.solver import (
    exhaustive_grid_benchmark,
    solve_optimization,
    solve_strategy_archetypes,
)
from src.optimization.stress_testing import evaluate_stress_suite


@pytest.fixture(scope="module")
def ctx():
    return load_baseline_context()


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def test_historical_baseline_reconciliation(ctx) -> None:
    inp, meta = resolve_scope_baseline(ctx, "overall", None, "historical", 7, "A")
    fin = compute_scenario(inp)
    assert meta["historical_store_nights"] == 896
    assert round(fin["total_orders"]) == 29343
    assert inp.orders_per_store_night == pytest.approx(29343 / 896, rel=1e-6)
    assert inp.avg_basket_gmv == pytest.approx(475.07597, abs=1e-3)
    assert fin["cm_before_per_order"] == pytest.approx(48.7096, abs=1e-2)
    assert fin["fixed_costs"] == pytest.approx(2060800.0, abs=1e-2)
    assert fin["cm_after_store"] == pytest.approx(-631513.43, abs=0.05)
    assert fin["cm_after_per_order"] == pytest.approx(-21.5218, abs=1e-2)
    assert fin["break_even_orders_continuous"] == pytest.approx(47.2186, abs=1e-2)
    assert fin["break_even_orders_rounded"] == 48


def test_bounds_validation_rejects_invalid_and_negative_inputs(ctx) -> None:
    inp, _ = resolve_scope_baseline(ctx, "overall", None, "historical", 7, "A")
    b = build_default_bounds(inp)
    assert validate_variable_bounds(b) == []

    # Lower > Upper
    bad1 = dict(b)
    bad1["avg_delivery_fee"] = VariableBound("avg_delivery_fee", 11.58, 30.0, 10.0, False, 1.0)
    assert any("lower bound" in e for e in validate_variable_bounds(bad1))

    # Negative cost rejected
    bad2 = dict(b)
    bad2["rider_cost_per_order"] = VariableBound("rider_cost_per_order", 58.0, -5.0, 60.0, False, 1.0)
    assert any("allowed minimum" in e for e in validate_variable_bounds(bad2))

    # Refund rate > 100 rejected
    bad3 = dict(b)
    bad3["refund_rate_pct"] = VariableBound("refund_rate_pct", 2.7, 0.0, 120.0, False, 1.0)
    assert any("allowed maximum" in e for e in validate_variable_bounds(bad3))

    # Negative weight rejected
    bad4 = dict(b)
    bad4["avg_basket_gmv"] = VariableBound("avg_basket_gmv", 475.0, 400.0, 600.0, False, -1.0)
    assert any("weight" in e for e in validate_variable_bounds(bad4))


def test_locked_variables_and_infeasible_target(ctx) -> None:
    inp, _ = resolve_scope_baseline(ctx, "overall", None, "historical", 7, "A")
    b = build_default_bounds(inp)
    b["avg_delivery_fee"] = VariableBound("avg_delivery_fee", inp.avg_delivery_fee, 0.0, 30.0, True, 1.0)
    b["rider_cost_per_order"] = VariableBound("rider_cost_per_order", inp.rider_cost_per_order, 45.0, 70.0, True, 1.0)

    res = solve_optimization("break_even", b, refund_scenario="A")
    assert res["status"] == "FEASIBLE_LOCAL"
    sol_vals = res["best_solution"]["values"]
    assert sol_vals["avg_delivery_fee"] == pytest.approx(inp.avg_delivery_fee, abs=1e-6)
    assert sol_vals["rider_cost_per_order"] == pytest.approx(inp.rider_cost_per_order, abs=1e-6)
    assert res["best_solution"]["financials"]["cm_after_store"] >= -0.05

    # Absurdly high target must return explicit INFEASIBLE (never fabricated!)
    infeas = solve_optimization("target_contribution", b, refund_scenario="A", target_contribution_inr=99_000_000.0)
    assert infeas["status"] == "INFEASIBLE"
    assert "shortfall" in infeas["infeasibility_reason"].lower()


def test_zero_demand_and_negative_var_cm_and_integer_store_nights(ctx) -> None:
    inp, _ = resolve_scope_baseline(ctx, "overall", None, "historical", 7, "A")
    b = build_default_bounds(inp)
    # Zero demand still pays full fixed costs
    vals_zero = {n: float(b[n].baseline) for n in b}
    vals_zero["orders_per_store_night"] = 0.0
    ev_zero = evaluate_candidate(vals_zero, b, "A")
    assert ev_zero["financials"]["cm_after_store"] == pytest.approx(-2060800.0, abs=1e-2)
    assert ev_zero["financials"]["cm_after_per_order"] is None

    # Negative variable contribution makes break-even unattainable
    vals_neg = dict(vals_zero)
    vals_neg["orders_per_store_night"] = 30.0
    vals_neg["rider_cost_per_order"] = 180.0
    ev_neg = evaluate_candidate(vals_neg, b, "A")
    assert ev_neg["financials"]["cm_before_per_order"] < 0.0
    assert ev_neg["financials"]["break_even_status"] == "UNATTAINABLE_NON_POSITIVE_CONTRIBUTION"

    # Unlocked integer store-nights remains exact integer
    b_int = dict(b)
    b_int["operating_store_nights"] = VariableBound("operating_store_nights", 896.0, 890.0, 900.0, False, 1.0)
    res_int = solve_optimization("max_contribution", b_int, refund_scenario="A")
    n_opt = res_int["best_solution"]["values"]["operating_store_nights"]
    assert n_opt == pytest.approx(round(n_opt), abs=1e-9)
    assert 890 <= round(n_opt) <= 900


def test_solver_matches_exhaustive_enumeration_on_small_problem(ctx) -> None:
    inp, _ = resolve_scope_baseline(ctx, "overall", None, "historical", 7, "A")
    b = build_default_bounds(inp)
    # Lock all except 3 variables so grid enumeration is fast and exact
    for n in b:
        if n not in ("orders_per_store_night", "avg_delivery_fee", "rider_cost_per_order"):
            b[n] = VariableBound(b[n].name, b[n].baseline, b[n].lower, b[n].upper, True, b[n].weight)

    res = solve_optimization("max_contribution", b, refund_scenario="A")
    bench = exhaustive_grid_benchmark(b, refund_scenario="A", grid_points_per_var=5)
    assert res["best_solution"]["financials"]["cm_after_store"] >= bench["best_cm_after_store"] - 1e-2


def test_pareto_dominance_and_refund_scenarios(ctx) -> None:
    pts = [
        (100.0, 0.2, 50.0),   # non-dominated
        (80.0, 0.3, 60.0),    # dominated by pts[0]
        (150.0, 0.5, 40.0),   # non-dominated (higher CM & lower exposure)
        (120.0, 0.1, 80.0),   # non-dominated (lowest intervention)
    ]
    assert is_dominated(pts[1], pts[0])
    assert not is_dominated(pts[0], pts[2])
    assert set(extract_pareto_indices(pts)) == {0, 2, 3}

    inp, _ = resolve_scope_baseline(ctx, "overall", None, "historical", 7, "A")
    b = build_default_bounds(inp)
    pa = compute_pareto_analysis(b, "A", n_samples=100, random_seed=42)
    assert pa["frontier_count"] >= 1
    # Verify NO returned frontier point dominates another frontier point
    f_tuples = [
        (p["cm_after_store"], p["intervention_score"], p["downside_refund_exposure_inr"])
        for p in pa["frontier"]
    ]
    for i in range(len(f_tuples)):
        for j in range(len(f_tuples)):
            if i != j:
                assert not is_dominated(f_tuples[i], f_tuples[j])

    # Refund scenarios maintain A >= B >= C
    archetypes = solve_strategy_archetypes(b, "A", 0.0)
    for s in archetypes:
        if s["scenarios"]:
            assert s["scenarios"]["A"] >= s["scenarios"]["B"] - 1e-2
            assert s["scenarios"]["B"] >= s["scenarios"]["C"] - 1e-2


def test_stress_testing_and_portfolio_assumptions(ctx) -> None:
    inp, _ = resolve_scope_baseline(ctx, "overall", None, "historical", 7, "A")
    b = build_default_bounds(inp)
    vals = {n: float(b[n].baseline) for n in b}
    st_base = evaluate_stress_suite("baseline", "Baseline", vals, "A")
    assert st_base["classification"] == "INFEASIBLE"
    assert st_base["scenarios_total"] == 10

    # Portfolio with 0% avoidable fixed cost CANNOT save any fixed costs
    ben_ids = sorted(ctx["panel"][ctx["panel"]["city"] == "Bengaluru"]["store_id"].unique().tolist())
    p_zero = evaluate_portfolio(ctx["panel"], ben_ids, avoidable_fixed_cost_pct=0.0, demand_transfer_pct=0.0)
    assert p_zero["avoided_fixed_cost_inr"] == pytest.approx(0.0, abs=1e-6)
    assert p_zero["retained_fixed_cost_inr"] == pytest.approx(2060800.0, abs=1e-2)

    # Portfolio with 100% avoidable fixed cost saves exactly paused stores' fixed costs
    p_full = evaluate_portfolio(ctx["panel"], ben_ids, avoidable_fixed_cost_pct=100.0, demand_transfer_pct=0.0)
    assert p_full["avoided_fixed_cost_inr"] == pytest.approx(12 * 56 * 2300.0, abs=1e-2)

    # Demand transfer respects same-city constraint & capacity cap
    p_xfer = evaluate_portfolio(
        ctx["panel"],
        ["SBEN01"],
        avoidable_fixed_cost_pct=70.0,
        demand_transfer_pct=50.0,
        max_orders_per_store_night_capacity=50.0,
    )
    assert p_xfer["transferred_orders"] > 0
    assert p_xfer["capacity_clipped_orders"] > 0
    # Zero orders transferred from other cities (Mumbai/Gurugram/Hyderabad have no active store)
    ben_paused = ctx["panel"][(ctx["panel"]["city"] == "Bengaluru") & (ctx["panel"]["store_id"] != "SBEN01")]["delivered_orders"].sum()
    assert p_xfer["transferred_orders"] <= ben_paused * 0.50 + 1e-6

    presets = run_preset_portfolios(ctx["panel"])
    assert len(presets) == 5
    assert presets[0]["delta_cm_vs_all16_inr"] == pytest.approx(0.0, abs=1e-2)


def test_forecast_baseline_integration(ctx) -> None:
    inp_c, meta_c = resolve_scope_baseline(ctx, "overall", None, "forecast_central", 7, "A")
    inp_d, _ = resolve_scope_baseline(ctx, "overall", None, "forecast_downside", 7, "A")
    inp_u, _ = resolve_scope_baseline(ctx, "overall", None, "forecast_upside", 7, "A")
    assert meta_c["is_forecast_baseline"] is True
    assert meta_c["forecast_origin"] == "2026-11-22"
    assert inp_d.orders_per_store_night <= inp_c.orders_per_store_night <= inp_u.orders_per_store_night


def test_optimizer_api_endpoints_and_reproducibility(client: TestClient) -> None:
    r_base = client.get("/api/v1/optimizer/baseline?scope_level=overall&baseline_mode=historical")
    assert r_base.status_code == 200
    base = r_base.json()
    assert base["meta"]["historical_store_nights"] == 896
    assert len(base["bounds"]) == 9
    assert "experiment_evidence" in base

    # Solve determinism
    r1 = client.post("/api/v1/optimizer/solve", json={"objective": "break_even", "include_pareto": True, "pareto_samples": 60})
    r2 = client.post("/api/v1/optimizer/solve", json={"objective": "break_even", "include_pareto": True, "pareto_samples": 60})
    assert r1.status_code == 200
    assert r1.json()["solution"]["best_solution"]["financials"]["cm_after_store"] == pytest.approx(
        r2.json()["solution"]["best_solution"]["financials"]["cm_after_store"], abs=1e-4
    )

    # Reject unsupported objective & negative bounds
    assert client.post("/api/v1/optimizer/solve", json={"objective": "magic_profit"}).status_code == 422
    assert client.post(
        "/api/v1/optimizer/solve",
        json={"objective": "break_even", "bounds": [{"name": "rider_cost_per_order", "lower": -10, "upper": 50}]},
    ).status_code == 422

    # Portfolio & export
    r_port = client.post("/api/v1/optimizer/portfolio", json={"avoidable_fixed_cost_pct": 70, "demand_transfer_pct": 10})
    assert r_port.status_code == 200
    assert len(r_port.json()["presets"]) == 5

    r_exp = client.post("/api/v1/optimizer/export", json={"strategies": r1.json()["strategies"]})
    assert r_exp.status_code == 200
    assert "text/csv" in r_exp.headers["content-type"]
    hdr = r_exp.text.splitlines()[0].lower()
    for pii in ("customer_id", "phone", "email", "address"):
        assert pii not in hdr

"""Automated test suite for Phase 8D — Explainable Decision Intelligence."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.dashboard.simulator import SimulatorInputs
from src.decision_intelligence.attribution import exact_shapley_financial_bridge
from src.decision_intelligence.decision_scoring import score_and_rank_alternatives
from src.decision_intelligence.evaluation import run_decision_evaluation
from src.decision_intelligence.export import render_decision_html, render_decision_markdown, render_strategy_csv
from src.decision_intelligence.financial_drivers import compute_fixed_cost_absorption
from src.decision_intelligence.orchestration import analyze_decision, get_capabilities
from src.decision_intelligence.schemas import DecisionRequest, HardConstraints, PreferenceWeights
from src.research.orchestrator import run_research_query
from src.research.tool_registry import TOOL_REGISTRY


client = TestClient(app)


def test_capabilities_structure() -> None:
    caps = get_capabilities()
    assert len(caps["objectives"]) == 11
    assert len(caps["profiles"]) == 4
    assert len(caps["criteria"]) == 6
    assert caps["human_approval_required"] is True
    assert set(caps["scopes"]["cities"]) == {"Bengaluru", "Gurugram", "Hyderabad", "Mumbai"}
    assert len(caps["scopes"]["stores"]) == 16


def test_financial_baseline_reconciliation() -> None:
    res = analyze_decision(DecisionRequest(profile="cfo", refund_scenario="A"))
    bf = res.baseline_financials
    assert abs(float(bf["total_orders"]) - 29343.0) < 0.1
    assert abs(float(bf["cm_after_a"]) + 631513.43) < 0.05
    assert abs(float(bf["cm_after_b"]) + 714893.05) < 0.05
    assert abs(float(bf["cm_after_c"]) + 1010511.71) < 0.05
    assert abs(float(bf["break_even_orders_continuous"]) - 47.2186) < 0.01
    assert int(bf["break_even_orders_rounded"]) == 48


def test_shapley_financial_bridge_exact_reconciliation() -> None:
    base = SimulatorInputs(32.74888392857143, 475.07597246362, 11.577718706335412, 10.840027945336196, 58.0, 7.0, 2300.0, 896, 2.718752410706824, "A")
    target = SimulatorInputs(35.0, 525.0, 15.0, 9.0, 54.0, 7.0, 2150.0, 896, 2.718752410706824, "B")
    sh = exact_shapley_financial_bridge(base, target)
    assert sh["is_ml_shap"] is False
    assert abs(sh["reconciliation_error_inr"]) < 1e-4
    assert sum(c["contribution_inr"] for c in sh["components"]) == pytest.approx(sh["total_delta_cm_inr"], abs=0.05)


def test_fixed_cost_absorption_edge_cases() -> None:
    zero_ord = compute_fixed_cost_absorption(SimulatorInputs(0.0, 475.0, 11.5, 10.8, 58.0, 7.0, 2300.0, 56, 2.7, "A"))
    assert zero_ord["status"] == "ZERO_ORDER_VOLUME"
    assert zero_ord["fixed_cost_per_order_inr"] is None

    neg_var = compute_fixed_cost_absorption(SimulatorInputs(25.0, 100.0, 0.0, 40.0, 90.0, 7.0, 2300.0, 56, 5.0, "C"))
    assert neg_var["status"] == "NON_POSITIVE_UNIT_CONTRIBUTION"
    assert neg_var["break_even_orders_continuous"] is None


def test_hard_constraints_exclude_before_mcda_ranking() -> None:
    cands = [
        {"strategy_id": "bad", "label": "Infeasible High Loss", "optimizer_feasible": True, "base_cm_after": -500000.0, "worst_case_cm_inr": -800000.0, "intervention_pct_rms": 0.0, "stress_viable_count": 0, "cities_covered": 4, "cities_total": 4, "order_coverage_pct": 100.0, "downside_refund_exposure_inr": 300000.0},
        {"strategy_id": "ok", "label": "Break-Even Option", "optimizer_feasible": True, "base_cm_after": 100.0, "worst_case_cm_inr": -400000.0, "intervention_pct_rms": 10.0, "stress_viable_count": 2, "cities_covered": 4, "cities_total": 4, "order_coverage_pct": 100.0, "downside_refund_exposure_inr": 250000.0},
    ]
    ranked, excluded = score_and_rank_alternatives(cands, PreferenceWeights().model_dump(), HardConstraints(require_break_even=True))
    assert [r["strategy_id"] for r in ranked] == ["ok"]
    assert [e["strategy_id"] for e in excluded] == ["bad"]
    assert excluded[0]["violations"]


def test_decision_evaluation_suite_all_pass() -> None:
    ev = run_decision_evaluation()
    assert ev["total_cases"] >= 30
    assert ev["adversarial_total"] == 10
    assert ev["failed_cases"] == 0, [c for c in ev["cases"] if not c["passed"]]


def test_market_actions_distinguish_worst_city_metrics() -> None:
    res = analyze_decision(DecisionRequest(profile="cfo", refund_scenario="A"))
    ma = res.market_actions
    assert ma["worst_city_by_total_loss"] == "Gurugram"
    assert ma["worst_city_by_cm_per_order"] == "Hyderabad"
    assert len(ma["city_actions"]) == 4
    assert len(ma["store_actions"]) == 16
    assert ma["profitable_stores_count"] == 1


def test_phase_8d_tools_registered_in_research_engine() -> None:
    expected = {
        "get_financial_driver_analysis",
        "get_counterfactual_requirements",
        "compare_management_strategies",
        "get_decision_recommendation",
        "get_strategy_risk_assessment",
        "get_market_action_plan",
        "get_decision_reversal_conditions",
        "get_monitoring_scorecard",
    }
    assert expected.issubset(set(TOOL_REGISTRY.keys()))
    assert len(TOOL_REGISTRY) == 29


def test_research_routes_decision_questions() -> None:
    q_sh = run_research_query("Show the exact Shapley financial driver attribution.")
    assert q_sh.intent == "decision_driver_analysis"
    assert q_sh.status == "COMPLETED"
    q_rk = run_research_query("Show the risk register and minimax regret analysis.")
    assert q_rk.intent == "decision_risk_assessment"
    q_mn = run_research_query("Show the monitoring scorecard thresholds.")
    assert q_mn.intent == "decision_monitoring_scorecard"


def test_decision_api_endpoints_and_exports() -> None:
    r_caps = client.get("/api/v1/decisions/capabilities")
    assert r_caps.status_code == 200
    assert r_caps.json()["human_approval_required"] is True

    r_base = client.get("/api/v1/decisions/baseline")
    assert r_base.status_code == 200
    assert abs(float(r_base.json()["baseline_financials"]["cm_after_a"]) + 631513.43) < 0.05

    r_an = client.post("/api/v1/decisions/analyze", json={"profile": "cfo", "refund_scenario": "A"})
    assert r_an.status_code == 200
    payload = r_an.json()
    assert payload["human_approval_required"] is True

    for endpoint in ("drivers", "counterfactual", "compare", "risk", "weight-sensitivity", "portfolio"):
        rx = client.post(f"/api/v1/decisions/{endpoint}", json={"profile": "cfo", "refund_scenario": "A"})
        assert rx.status_code == 200, f"{endpoint} failed: {rx.text}"

    assert client.get("/api/v1/decisions/markets").status_code == 200
    assert client.get("/api/v1/decisions/action-plan").status_code == 200

    # Export safety checks
    for fmt in ("markdown", "html", "json", "strategy_csv", "risk_csv", "action_csv"):
        ex = client.post("/api/v1/decisions/export", json={"format": fmt, "response": payload})
        assert ex.status_code == 200, f"export {fmt} failed"


def test_export_xss_and_csv_formula_neutralization() -> None:
    res = analyze_decision(DecisionRequest(profile="cfo", refund_scenario="A"))
    tampered = res.model_copy(deep=True)
    tampered.recommendation_headline = "<script>alert(1)</script>"
    tampered.decision_matrix[0]["label"] = "=HYPERLINK('evil')"
    assert "<script>" not in render_decision_html(tampered)
    assert "&lt;script&gt;" in render_decision_html(tampered)
    assert "'=HYPERLINK" in render_strategy_csv(tampered)
    assert "Human management approval required" in render_decision_markdown(res)

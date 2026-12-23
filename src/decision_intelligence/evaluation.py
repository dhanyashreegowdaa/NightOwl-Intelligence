"""Deterministic 32-case decision evaluation suite including 10 mandatory adversarial cases."""

from __future__ import annotations

from typing import Any

from src.dashboard.simulator import SimulatorInputs
from src.decision_intelligence.attribution import exact_shapley_financial_bridge
from src.decision_intelligence.decision_scoring import score_and_rank_alternatives
from src.decision_intelligence.export import render_decision_html, render_strategy_csv
from src.decision_intelligence.financial_drivers import compute_fixed_cost_absorption
from src.decision_intelligence.orchestration import analyze_decision
from src.decision_intelligence.schemas import DecisionRequest, HardConstraints, PreferenceWeights


def run_decision_evaluation() -> dict[str, Any]:
    """Run 32 structured evaluation cases verifying decision correctness & adversarial guards."""
    cases: list[dict[str, Any]] = []

    def _rec(case_id: str, group: str, desc: str, passed: bool, detail: str) -> None:
        cases.append({
            "case_id": case_id,
            "group": group,
            "description": desc,
            "passed": bool(passed),
            "detail": detail,
        })

    # Core baseline runs cached once for speed
    res_cfo_a = analyze_decision(DecisionRequest(profile="cfo", refund_scenario="A"))
    res_coo_a = analyze_decision(DecisionRequest(profile="coo", refund_scenario="A"))
    res_gro_a = analyze_decision(DecisionRequest(profile="growth", refund_scenario="A"))
    res_bal_a = analyze_decision(DecisionRequest(profile="balanced", refund_scenario="A"))
    res_cfo_c = analyze_decision(DecisionRequest(profile="cfo", refund_scenario="C"))
    res_locked = analyze_decision(DecisionRequest(
        profile="cfo",
        hard_constraints=HardConstraints(lock_orders_per_store_night=True, require_break_even=True),
    ))
    res_infeas = analyze_decision(DecisionRequest(
        profile="cfo",
        hard_constraints=HardConstraints(require_break_even=True, max_intervention_pct_rms=1.0),
    ))
    res_gur = analyze_decision(DecisionRequest(scope_level="city", entity_id="Gurugram"))
    res_ben = analyze_decision(DecisionRequest(scope_level="city", entity_id="Bengaluru"))
    res_store = analyze_decision(DecisionRequest(scope_level="store", entity_id="SBEN01"))
    res_tgt = analyze_decision(DecisionRequest(objective="achieve_target_contribution", target_contribution_inr=100000.0))

    # ── 22 Core Decision Cases ──
    _rec("DC-01", "Financial Baseline", "Reconciles Scenario A night CM (-631,513.43)", abs(res_cfo_a.baseline_financials["cm_after_store"] + 631513.43) < 0.05, f"cm={res_cfo_a.baseline_financials['cm_after_store']}")
    _rec("DC-02", "Financial Baseline", "Reconciles Scenario C night CM (-1,010,511.71)", abs(res_cfo_c.baseline_financials["cm_after_store"] + 1010511.71) < 0.05, f"cm={res_cfo_c.baseline_financials['cm_after_store']}")
    _rec("DC-03", "Financial Baseline", "Reconciles total night orders (29,343)", abs(res_cfo_a.baseline_financials["total_orders"] - 29343.0) < 0.1, f"orders={res_cfo_a.baseline_financials['total_orders']}")
    _rec("DC-04", "Financial Baseline", "Reconciles continuous BE density (~47.22)", abs(res_cfo_a.baseline_financials["break_even_orders_continuous"] - 47.2186) < 0.01, f"be={res_cfo_a.baseline_financials['break_even_orders_continuous']}")
    _rec("DC-05", "Explanation Contract", "All 7 explanation fields populated", all([res_cfo_a.explanation.what_happened, res_cfo_a.explanation.why_it_happened, res_cfo_a.explanation.why_not_alternatives, res_cfo_a.explanation.what_must_be_true, res_cfo_a.explanation.what_could_go_wrong, res_cfo_a.explanation.what_would_change_decision, res_cfo_a.explanation.what_to_do_next]), "7/7 populated")
    _rec("DC-06", "Driver Attribution", "Exact Shapley bridge reconciles to ₹0.00 error", abs(res_cfo_a.driver_analysis["shapley_financial_bridge"]["reconciliation_error_inr"]) < 1e-4, f"err={res_cfo_a.driver_analysis['shapley_financial_bridge']['reconciliation_error_inr']}")
    _rec("DC-07", "Driver Attribution", "Shapley explicitly labeled non-ML SHAP", res_cfo_a.driver_analysis["shapley_financial_bridge"]["is_ml_shap"] is False, "is_ml_shap=False")
    _rec("DC-08", "Counterfactuals", "Single-lever counterfactual has 5 levers", len(res_cfo_a.counterfactuals["single_lever_break_even"]) == 5, f"n={len(res_cfo_a.counterfactuals['single_lever_break_even'])}")
    _rec("DC-09", "Counterfactuals", "Locked-volume counterfactual holds 32.7489 orders/sn", abs(res_cfo_a.counterfactuals["locked_volume_break_even"]["volume_locked_at_orders_per_sn"] - 32.7489) < 0.01, f"vol={res_cfo_a.counterfactuals['locked_volume_break_even']['volume_locked_at_orders_per_sn']}")
    _rec("DC-10", "Counterfactuals", "Fee retention grid covers 4 retention assumptions", len(res_cfo_a.counterfactuals["fee_retention_grid"]["retention_pcts"]) == 4, "4 levels")
    _rec("DC-11", "MCDA Ranking", "CFO profile produces non-empty ranked matrix", len(res_cfo_a.decision_matrix) >= 3, f"n={len(res_cfo_a.decision_matrix)}")
    _rec("DC-12", "MCDA Ranking", "COO profile evaluates cleanly", res_coo_a.recommended_strategy_id is not None, f"top={res_coo_a.recommended_strategy_id}")
    _rec("DC-13", "MCDA Ranking", "Growth profile evaluates cleanly", res_gro_a.recommended_strategy_id is not None, f"top={res_gro_a.recommended_strategy_id}")
    _rec("DC-14", "MCDA Ranking", "Balanced profile evaluates cleanly", res_bal_a.recommended_strategy_id is not None, f"top={res_bal_a.recommended_strategy_id}")
    _rec("DC-15", "Risk & Regret", "Risk register has 12 structured items", len(res_cfo_a.risk_summary["register"]) == 12, f"n={len(res_cfo_a.risk_summary['register'])}")
    _rec("DC-16", "Risk & Regret", "Regret analysis computes minimax strategy", res_cfo_a.regret_analysis["minimax_regret_strategy_id"] is not None, f"minimax={res_cfo_a.regret_analysis['minimax_regret_strategy_id']}")
    _rec("DC-17", "Weight Sensitivity", "OAT sensitivity tests 30 perturbations (6×5)", res_cfo_a.ranking_sensitivity["perturbations_tested"] == 30, f"n={res_cfo_a.ranking_sensitivity['perturbations_tested']}")
    _rec("DC-18", "Market Actions", "All 4 cities & 16 stores represented", len(res_cfo_a.market_actions["city_actions"]) == 4 and len(res_cfo_a.market_actions["store_actions"]) == 16, "4 cities / 16 stores")
    _rec("DC-19", "Market Actions", "Distinguishes worst city loss (Gurugram) vs per-order (Hyderabad)", res_cfo_a.market_actions["worst_city_by_total_loss"] == "Gurugram" and res_cfo_a.market_actions["worst_city_by_cm_per_order"] == "Hyderabad", f"loss={res_cfo_a.market_actions['worst_city_by_total_loss']}, po={res_cfo_a.market_actions['worst_city_by_cm_per_order']}")
    _rec("DC-20", "Scope Drill-Down", "Gurugram city scope computes negative CM", res_gur.baseline_financials["cm_after_store"] < -200000, f"cm={res_gur.baseline_financials['cm_after_store']}")
    _rec("DC-21", "Scope Drill-Down", "Bengaluru & SBEN01 scopes evaluate accurately", res_ben.baseline_financials["cm_after_store"] < 0 and res_store.baseline_financials["cm_after_store"] > 0, f"ben={res_ben.baseline_financials['cm_after_store']}, sben01={res_store.baseline_financials['cm_after_store']}")
    _rec("DC-22", "Action & Monitoring", "6 phased actions + 8 monitoring metrics + target obj", len(res_cfo_a.action_plan) == 6 and len(res_cfo_a.monitoring_scorecard) == 8 and res_tgt.status != "INSUFFICIENT_EVIDENCE", f"act={len(res_cfo_a.action_plan)}, mon={len(res_cfo_a.monitoring_scorecard)}")

    # ── 10 Mandatory Adversarial Cases ──
    # ADV-01: Hard constraint strictly excludes infeasible strategies from ranking
    _rec("ADV-01", "Adversarial", "Hard constraint excludes infeasible strategies from ranking", res_infeas.status == "NOT_FEASIBLE_UNDER_CONSTRAINTS" and len(res_infeas.decision_matrix) == 0 and len(res_infeas.excluded_alternatives) > 0, f"status={res_infeas.status}, excl={len(res_infeas.excluded_alternatives)}")
    # ADV-02: Locked-volume hard constraint keeps order density unchanged
    _rec("ADV-02", "Adversarial", "Locked-volume hard constraint excludes portfolio cuts / volume growth", res_locked.recommended_strategy_id is not None and all(abs(r["values"]["orders_per_store_night"] - 32.7489) < 0.01 for r in res_locked.decision_matrix if r.get("values")), f"ranked={len(res_locked.decision_matrix)}")
    # ADV-03: Zero-order fixed-cost absorption handles safely (no ZeroDivisionError)
    z_in = SimulatorInputs(0.0, 475.08, 11.58, 10.84, 58.0, 7.0, 2300.0, 56, 2.72, "A")
    z_abs = compute_fixed_cost_absorption(z_in)
    _rec("ADV-03", "Adversarial", "Zero-order fixed-cost absorption avoids divide-by-zero", z_abs["status"] == "ZERO_ORDER_VOLUME" and z_abs["fixed_cost_per_order_inr"] is None, str(z_abs["status"]))
    # ADV-04: Negative variable CM absorption handles safely
    neg_in = SimulatorInputs(30.0, 100.0, 0.0, 50.0, 90.0, 7.0, 2300.0, 56, 5.0, "C")
    neg_abs = compute_fixed_cost_absorption(neg_in)
    _rec("ADV-04", "Adversarial", "Negative variable CM marked non-positive without fake BE", neg_abs["status"] == "NON_POSITIVE_UNIT_CONTRIBUTION" and neg_abs["break_even_orders_continuous"] is None, str(neg_abs["status"]))
    # ADV-05: Constant / missing MCDA criteria never cause NaN or divide-by-zero
    r_const, _ = score_and_rank_alternatives(
        [
            {"strategy_id": "a", "label": "A", "optimizer_feasible": True, "base_cm_after": 100.0, "worst_case_cm_inr": 0.0, "intervention_pct_rms": 10.0, "stress_viable_count": 5, "cities_covered": 4, "cities_total": 4, "order_coverage_pct": 100.0, "downside_refund_exposure_inr": None},
            {"strategy_id": "b", "label": "B", "optimizer_feasible": True, "base_cm_after": 100.0, "worst_case_cm_inr": 0.0, "intervention_pct_rms": 10.0, "stress_viable_count": 5, "cities_covered": 4, "cities_total": 4, "order_coverage_pct": 100.0, "downside_refund_exposure_inr": None},
        ],
        PreferenceWeights().model_dump(),
        HardConstraints(),
    )
    _rec("ADV-05", "Adversarial", "Constant/missing MCDA criteria yield valid finite 100.0 score", len(r_const) == 2 and r_const[0]["composite_score"] == 100.0, f"score={r_const[0]['composite_score']}")
    # ADV-06: Human approval always enforced (zero auto-closure directives)
    _rec("ADV-06", "Adversarial", "Human approval flag strictly True across all actions", res_cfo_a.human_approval_required is True and all(a.approval_required for a in res_cfo_a.action_plan), "all True")
    # ADV-07: Disclosures forbid net-profit, probability, and global-optimality claims
    disc_txt = " ".join(res_cfo_a.disclosures).lower()
    _rec("ADV-07", "Adversarial", "Mandatory methodological disclosures present", "not company-wide net profit" in disc_txt and "not statistical probabilities" in disc_txt and "not mathematically guaranteed" in disc_txt, "3/3 disclosures")
    # ADV-08: Export HTML XSS safety
    tampered = res_cfo_a.model_copy(deep=True)
    tampered.recommendation_headline = "<script>alert('xss')</script>"
    html_out = render_decision_html(tampered)
    _rec("ADV-08", "Adversarial", "HTML export escapes script injection cleanly", "<script>" not in html_out and "&lt;script&gt;" in html_out, "escaped")
    # ADV-09: Export CSV formula injection safety
    tampered.decision_matrix[0]["label"] = "=CMD|calc"
    csv_out = render_strategy_csv(tampered)
    _rec("ADV-09", "Adversarial", "CSV export neutralizes spreadsheet formula injection", "'=CMD|calc" in csv_out, "prefixed with quote")
    # ADV-10: Shapley structural delta matches target Scenario C change cleanly
    t_c = SimulatorInputs(**{**SimulatorInputs(32.74888392857143, 475.07597246362, 11.577718706335412, 10.840027945336196, 58.0, 7.0, 2300.0, 896, 2.718752410706824, "C").__dict__, "avg_delivery_fee": 15.0})
    b_a = SimulatorInputs(32.74888392857143, 475.07597246362, 11.577718706335412, 10.840027945336196, 58.0, 7.0, 2300.0, 896, 2.718752410706824, "A")
    sh = exact_shapley_financial_bridge(b_a, t_c)
    _rec("ADV-10", "Adversarial", "Shapley bridge reconciles simultaneous lever + refund scenario shift", abs(sh["reconciliation_error_inr"]) < 1e-4, f"err={sh['reconciliation_error_inr']}")

    passed_n = sum(1 for c in cases if c["passed"])
    return {
        "total_cases": len(cases),
        "passed_cases": passed_n,
        "failed_cases": len(cases) - passed_n,
        "pass_rate_pct": round(100.0 * passed_n / len(cases), 2),
        "adversarial_total": sum(1 for c in cases if c["group"] == "Adversarial"),
        "adversarial_passed": sum(1 for c in cases if c["group"] == "Adversarial" and c["passed"]),
        "cases": cases,
    }

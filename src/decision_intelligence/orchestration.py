"""Unified orchestration layer for Phase 8D Explainable Decision Intelligence.

Zero duplicated financial formulas: reuses `src.dashboard.simulator.compute_scenario`,
`src.optimization.*` (solver, stress_testing, portfolio), and cached context loaded
from DuckDB and verified Phase 3–8B report artifacts.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.dashboard.simulator import SimulatorInputs, compute_scenario
from src.decision_intelligence.action_planning import build_execution_roadmap
from src.decision_intelligence.attribution import (
    exact_shapley_financial_bridge,
    sequential_scenario_bridge,
)
from src.decision_intelligence.counterfactuals import (
    compute_fee_retention_grid,
    compute_locked_volume_counterfactual,
    compute_single_lever_counterfactuals,
)
from src.decision_intelligence.decision_scoring import score_and_rank_alternatives
from src.decision_intelligence.financial_drivers import (
    build_contribution_waterfall,
    compute_fixed_cost_absorption,
    compute_forecast_permutation_importance,
    compute_local_sensitivities,
)
from src.decision_intelligence.market_actions import build_market_and_store_actions
from src.decision_intelligence.monitoring import build_monitoring_scorecard
from src.decision_intelligence.objectives import (
    CRITERION_METADATA,
    DECISION_OBJECTIVES,
    MANAGEMENT_PROFILES,
    resolve_weights,
)
from src.decision_intelligence.ranking_sensitivity import analyze_ranking_sensitivity
from src.decision_intelligence.risk_analysis import build_risk_register, compute_regret_analysis
from src.decision_intelligence.schemas import (
    DecisionRequest,
    DecisionResponse,
    DecisionStatus,
    EvidenceItem,
    ExplanationBlock,
)
from src.optimization.constraints import (
    VariableBound,
    build_default_bounds,
    load_baseline_context,
    resolve_scope_baseline,
)
from src.optimization.objectives import inputs_to_vector
from src.optimization.solver import solve_strategy_archetypes


REPORTS_DIR = Path(__file__).resolve().parent.parent.parent / "reports"


@lru_cache(maxsize=1)
def _cached_opt_context() -> dict[str, Any]:
    return load_baseline_context()


def _load_json_safe(name: str) -> dict[str, Any]:
    p = REPORTS_DIR / name
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def get_capabilities() -> dict[str, Any]:
    ctx = _cached_opt_context()
    return {
        "feature_name": "Explainable Decision Intelligence",
        "subtitle": "Management Decision Support — Diagnostic, Counterfactual, Risk & Action Intelligence",
        "data_cutoff": "2026-11-22 IST",
        "objectives": [{"id": k, **v} for k, v in DECISION_OBJECTIVES.items()],
        "profiles": list(MANAGEMENT_PROFILES.values()),
        "criteria": [{"id": k, **v} for k, v in CRITERION_METADATA.items()],
        "scopes": {
            "levels": ["overall", "city", "store"],
            "cities": sorted(ctx["cities"].keys()),
            "stores": [
                {"store_id": sid, "city": ctx["store_city_map"][sid]}
                for sid in sorted(ctx["stores"].keys())
            ],
        },
        "statuses": [
            "PROCEED_TO_CONTROLLED_PILOT",
            "CONDITIONAL_APPROVAL",
            "HOLD_AND_VALIDATE",
            "REDESIGN_REQUIRED",
            "NOT_FEASIBLE_UNDER_CONSTRAINTS",
            "INSUFFICIENT_EVIDENCE",
        ],
        "human_approval_required": True,
        "disclosures": [
            "Management preference weights are subjective decision inputs, not empirical facts.",
            "Deterministic stress counts (X/10) and regret figures are NOT probabilities.",
            "Contribution margin excludes corporate overhead, marketing, technology, and taxes — not company-wide net profit.",
            "All recommendations are advisory decision support requiring human management approval.",
        ],
    }


def _determine_status(
    ranked: list[dict[str, Any]],
    excluded: list[dict[str, Any]],
    base_cm: float,
    refund_scenario: str,
) -> tuple[DecisionStatus, str]:
    if not ranked:
        return "NOT_FEASIBLE_UNDER_CONSTRAINTS", "Not Feasible Under Active Hard Constraints"
    top = ranked[0]
    sid = str(top["strategy_id"])
    top_cm = float(top.get("base_cm_after") or 0.0)
    stress_n = int(top.get("stress_viable_count") or 0)
    inter = float(top.get("intervention_pct_rms") or 0.0)

    if sid == "status_quo" and base_cm >= 0:
        return "CONDITIONAL_APPROVAL", "Conditional Approval — Maintain & Monitor"
    if sid == "selective_10_hubs":
        return "HOLD_AND_VALIDATE", "Hold & Validate — Audit Avoidable Fixed Costs First"
    if top_cm >= -0.05 and stress_n >= 6 and inter <= 20.0:
        return "PROCEED_TO_CONTROLLED_PILOT", "Proceed to Controlled Pilot (Human Approval)"
    if top_cm >= -0.05 and stress_n >= 1:
        return "CONDITIONAL_APPROVAL", "Conditional Approval — Pilot Required Before Scale"
    if top_cm >= -0.05:
        return "HOLD_AND_VALIDATE", "Hold & Validate — Fragile Under Downside Shocks"
    return "REDESIGN_REQUIRED", "Redesign Required — Unprofitable Under Current Levers"


def _build_candidates(
    base_in: SimulatorInputs,
    base_fin: dict[str, Any],
    req: DecisionRequest,
    ctx: dict[str, Any],
    market_info: dict[str, Any],
) -> list[dict[str, Any]]:
    """Assemble candidate alternatives: Status Quo + Phase 8B archetypes + Selective 10 Hubs."""
    bounds = build_default_bounds(base_in)
    if req.hard_constraints.lock_orders_per_store_night:
        bounds = {
            n: VariableBound(
                name=b.name,
                baseline=b.baseline,
                lower=b.lower,
                upper=b.upper,
                locked=(b.locked or n == "orders_per_store_night"),
                weight=b.weight,
            )
            for n, b in bounds.items()
        }

    target_cm = (
        float(req.target_contribution_inr)
        if req.objective == "achieve_target_contribution" and req.target_contribution_inr is not None
        else 0.0
    )

    arch = solve_strategy_archetypes(
        bounds=bounds,
        refund_scenario=req.refund_scenario,
        target_contribution_inr=target_cm,
        gross_margin_rate=base_in.gross_margin_rate,
    )

    # Also compute Status Quo baseline candidate
    base_vec = inputs_to_vector(base_in)
    fin_a = compute_scenario(SimulatorInputs(**{**base_in.__dict__, "refund_scenario": "A"}))
    fin_c = compute_scenario(SimulatorInputs(**{**base_in.__dict__, "refund_scenario": "C"}))
    base_refund_exp = max(0.0, float(fin_a["cm_after_store"]) - float(fin_c["cm_after_store"]))

    candidates: list[dict[str, Any]] = [
        {
            "strategy_id": "status_quo",
            "label": "Status Quo (Unchanged Operations)",
            "description": "Continue current operations at baseline volume, pricing, discounts, and cost structure.",
            "strategy_type": "Baseline",
            "optimizer_feasible": True,
            "infeasibility_reason": None,
            "base_cm_after": round(float(base_fin["cm_after_store"]), 2),
            "cm_per_order": round(float(base_fin["cm_after_per_order"]), 2) if base_fin["cm_after_per_order"] is not None else None,
            "intervention_pct_rms": 0.0,
            "downside_refund_exposure_inr": round(base_refund_exp, 2),
            "cities_covered": 4 if req.scope_level == "overall" else 1,
            "cities_total": 4 if req.scope_level == "overall" else 1,
            "order_coverage_pct": 100.0,
            "values": base_vec,
        }
    ]

    for s in arch:
        candidates.append({
            "strategy_id": s["strategy_id"],
            "label": s["label"],
            "description": s["description"],
            "strategy_type": "Optimizer Archetype",
            "optimizer_feasible": bool(s["feasible"]),
            "infeasibility_reason": s.get("infeasibility_reason"),
            "base_cm_after": s["cm_after_store"],
            "cm_per_order": s["cm_per_order"],
            "intervention_pct_rms": s["intervention_pct_rms"],
            "downside_refund_exposure_inr": s["downside_refund_exposure_inr"],
            "cities_covered": 4 if req.scope_level == "overall" else 1,
            "cities_total": 4 if req.scope_level == "overall" else 1,
            "order_coverage_pct": 100.0,
            "values": s["values"],
            "binding_constraints": s.get("binding_constraints", []),
            "scenarios": s.get("scenarios"),
        })

    # For overall network scope, include Selective 10 Hubs as a footprint alternative (approx vector)
    if req.scope_level == "overall":
        sel = next((p for p in market_info["portfolio_presets"] if "10" in p["config_name"]), None)
        if sel:
            sel_sn = int(round(sel["active_stores_count"] * 56))
            total_retained = float(sel["retained_orders"]) + float(sel["transferred_orders"])
            # Construct effective operational parameters matching portfolio fixed/order structure
            eff_fixed_per_sn = float(sel["retained_fixed_cost_inr"]) / sel_sn if sel_sn > 0 else base_in.fixed_cost_per_store_night
            eff_ord_sn = total_retained / sel_sn if sel_sn > 0 else base_in.orders_per_store_night
            candidates.append({
                "strategy_id": "selective_10_hubs",
                "label": f"Selective 10 Hubs ({req.avoidable_fixed_cost_pct:.0f}% Avoidable Fixed)",
                "description": f"Retain 10 core hubs across 4 cities under illustrative {req.avoidable_fixed_cost_pct:.0f}% avoidable fixed cost & {req.demand_transfer_pct:.0f}% transfer assumptions.",
                "strategy_type": "Portfolio Option",
                "optimizer_feasible": not req.hard_constraints.lock_orders_per_store_night,
                "infeasibility_reason": "Excluded when order volume is locked flat." if req.hard_constraints.lock_orders_per_store_night else None,
                "base_cm_after": sel["portfolio_cm_after_inr"],
                "cm_per_order": round(sel["portfolio_cm_after_inr"] / total_retained, 2) if total_retained > 0 else None,
                "intervention_pct_rms": 37.5,  # structural footprint change (6/16 hubs)
                "downside_refund_exposure_inr": round(base_refund_exp * (sel["order_coverage_pct"] / 100.0), 2),
                "cities_covered": sel["cities_covered"],
                "cities_total": sel["cities_total"],
                "order_coverage_pct": sel["order_coverage_pct"],
                "values": {
                    **base_vec,
                    "orders_per_store_night": round(eff_ord_sn, 4),
                    "fixed_cost_per_store_night": round(eff_fixed_per_sn, 4),
                    "operating_store_nights": float(sel_sn),
                },
            })

    return candidates


def analyze_decision(req: DecisionRequest | None = None) -> DecisionResponse:
    """Execute complete Phase 8D explainable decision intelligence analysis."""
    request = req if req is not None else DecisionRequest()
    ctx = _cached_opt_context()
    cfo_summary = _load_json_safe("cfo_memo_summary.json")
    exp_summary = _load_json_safe("experiment_summary.json")
    fc_summary = _load_json_safe("forecasting_summary.json")

    base_in, scope_meta = resolve_scope_baseline(
        ctx,
        scope_level=request.scope_level,
        entity_id=request.entity_id,
        baseline_mode=request.baseline_mode,
        forecast_horizon=request.forecast_horizon,
        refund_scenario=request.refund_scenario,
    )
    base_fin = compute_scenario(base_in)
    fin_a = compute_scenario(SimulatorInputs(**{**base_in.__dict__, "refund_scenario": "A"}))
    fin_b = compute_scenario(SimulatorInputs(**{**base_in.__dict__, "refund_scenario": "B"}))
    fin_c = compute_scenario(SimulatorInputs(**{**base_in.__dict__, "refund_scenario": "C"}))
    refund_gap = max(0.0, float(fin_a["cm_after_store"]) - float(fin_c["cm_after_store"]))

    weights = resolve_weights(request.profile, request.custom_weights)
    obj_meta = {"id": request.objective, **DECISION_OBJECTIVES[request.objective]}
    profile_meta = MANAGEMENT_PROFILES[request.profile]

    # Market & store actions (always computed on full 16-store panel for regional context)
    market_info = build_market_and_store_actions(
        panel=ctx["panel"],
        refund_scenario=request.refund_scenario,
        avoidable_fixed_cost_pct=request.avoidable_fixed_cost_pct,
        demand_transfer_pct=request.demand_transfer_pct,
    )

    # Candidate generation + deterministic stress & regret
    candidates = _build_candidates(base_in, base_fin, request, ctx, market_info)
    regret = compute_regret_analysis(
        candidates=candidates,
        refund_scenario=request.refund_scenario,
        gross_margin_rate=base_in.gross_margin_rate,
    )
    regret_map = {r["strategy_id"]: r for r in regret["strategies"]}
    for c in candidates:
        rm = regret_map.get(c["strategy_id"])
        if rm:
            c["stress_viable_count"] = rm["scenarios_viable_count"]
            c["stress_total"] = rm["scenarios_total"]
            c["worst_case_cm_inr"] = rm["worst_case_cm_inr"]
            c["worst_case_label"] = rm["worst_case_label"]
            c["max_regret_inr"] = rm["max_regret_inr"]
            c["mean_regret_inr"] = rm["mean_regret_inr"]
            c["stress_classification"] = rm["classification"]
        else:
            c["stress_viable_count"] = None
            c["stress_total"] = 10
            c["worst_case_cm_inr"] = None
            c["worst_case_label"] = None
            c["max_regret_inr"] = None
            c["mean_regret_inr"] = None
            c["stress_classification"] = "NOT_EVALUATED"

    # Hard constraints first, then MCDA scoring
    ranked, excluded = score_and_rank_alternatives(candidates, weights, request.hard_constraints)
    status, status_label = _determine_status(ranked, excluded, float(base_fin["cm_after_store"]), request.refund_scenario)

    top = ranked[0] if ranked else None
    rec_id = str(top["strategy_id"]) if top else None
    rec_label = str(top["label"]) if top else "No Feasible Strategy Under Active Constraints"

    # Driver analysis & exact Shapley financial decomposition
    driver_analysis: dict[str, Any] | None = None
    if request.include_driver_attribution:
        waterfall = build_contribution_waterfall(base_in, base_fin)
        absorption = compute_fixed_cost_absorption(base_in, base_fin)
        sensitivities = compute_local_sensitivities(base_in)
        shapley_bridge = None
        seq_bridge = None
        if top and top.get("values"):
            tv = top["values"]
            target_in = SimulatorInputs(
                orders_per_store_night=float(tv["orders_per_store_night"]),
                avg_basket_gmv=float(tv["avg_basket_gmv"]),
                avg_delivery_fee=float(tv["avg_delivery_fee"]),
                avg_discount_per_order=float(tv["avg_discount_per_order"]),
                rider_cost_per_order=float(tv["rider_cost_per_order"]),
                packaging_cost_per_order=float(tv["packaging_cost_per_order"]),
                fixed_cost_per_store_night=float(tv["fixed_cost_per_store_night"]),
                operating_store_nights=max(1, int(round(float(tv["operating_store_nights"])))),
                refund_rate_pct=float(tv["refund_rate_pct"]),
                refund_scenario=request.refund_scenario,
                gross_margin_rate=base_in.gross_margin_rate,
            )
            shapley_bridge = exact_shapley_financial_bridge(base_in, target_in)
            seq_bridge = sequential_scenario_bridge(base_in, target_in)
        perm_imp = compute_forecast_permutation_importance() if request.include_forecast_importance else {
            "status": "SKIPPED_ON_DEMAND",
            "note": "Enable include_forecast_importance=True (computed in Phase 8D pipeline report) to refit gbr_pooled permutation importance.",
            "features": [],
        }
        driver_analysis = {
            "waterfall": waterfall,
            "fixed_cost_absorption": absorption,
            "local_sensitivities": sensitivities,
            "shapley_financial_bridge": shapley_bridge,
            "sequential_bridge": seq_bridge,
            "forecast_permutation_importance": perm_imp,
        }

    # Counterfactuals
    single_cf = compute_single_lever_counterfactuals(base_in, target_cm=0.0)
    locked_cf = compute_locked_volume_counterfactual(base_in, target_cm=0.0)
    retention_grid = compute_fee_retention_grid(base_in)
    counterfactuals = {
        "single_lever_break_even": single_cf,
        "locked_volume_break_even": locked_cf,
        "fee_retention_grid": retention_grid,
    }

    # Risk register
    exp_stats = {
        "orders_lift_pct": (cfo_summary.get("experiment", {}) or {}).get("orders_lift_pct", 14.85),
        "var_cm_diff_inr": (cfo_summary.get("experiment", {}) or {}).get("var_cm_diff_inr", -12.48),
    }
    risk_items = build_risk_register(
        baseline_cm_a=float(fin_a["cm_after_store"]),
        baseline_cm_c=float(fin_c["cm_after_store"]),
        refund_exposure_gap=refund_gap,
        worst_city_loss=market_info["worst_city_by_total_loss"] or "Gurugram",
        worst_city_po=market_info["worst_city_by_cm_per_order"] or "Hyderabad",
        experiment_summary=exp_stats,
        forecast_meta=fc_summary,
    )
    risk_summary = {
        "register": [r.model_dump() for r in risk_items],
        "counts_by_severity": {
            sev: sum(1 for r in risk_items if r.severity == sev)
            for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
        },
        "minimax_regret_strategy_id": regret["minimax_regret_strategy_id"],
        "minimax_regret_strategy_label": regret["minimax_regret_strategy_label"],
    }

    # Ranking sensitivity
    ranking_sens = (
        analyze_ranking_sensitivity(candidates, weights, request.hard_constraints)
        if request.include_ranking_sensitivity
        else None
    )

    # Action plan & monitoring
    action_plan = build_execution_roadmap(cfo_summary, market_info["worst_city_by_total_loss"] or "Gurugram")
    monitoring = build_monitoring_scorecard(
        baseline_fin=base_fin,
        actual_density=float(base_in.orders_per_store_night),
        refund_rate_pct=float(base_in.refund_rate_pct),
        forecast_meta=fc_summary,
    )

    # Reversal conditions
    reversal_conditions = [
        {"condition": "Verified refund recovery rate", "threshold": "Net refund loss > 40% of refunded GMV", "effect": "Re-evaluate even core metro markets; pause expansion."},
        {"condition": "Pilot fee-restoration retention", "threshold": "Controlled 3-arm pilot var CM/user <= control (Bonferroni α=0.025)", "effect": "Do not roll out proposed fee/MOV policy; redesign pricing."},
        {"condition": "Audited store fixed-cost avoidability", "threshold": "Avoidable fixed cost < 40% of ₹2,300/sn", "effect": "Selective hub pausing becomes financially worse than keeping hubs open."},
        {"condition": "Sustained night order density", "threshold": ">= 48 orders/store-night across 4 consecutive weeks", "effect": "Shifts hub status from restructure to selective growth pilot."},
        {"condition": "Weight-preference shift", "threshold": (
            f"{len(ranking_sens['reversal_events'])} criterion threshold(s) flip top-ranked alternative"
            if ranking_sens and ranking_sens["reversal_events"]
            else "Top-ranked alternative remained stable across tested OAT weight sweeps"
        ), "effect": "Confirm executive priority weights before authorizing final strategy."},
    ]

    # Required 7-part Explanation Contract
    base_cm = float(base_fin["cm_after_store"])
    var_po = float(base_fin["cm_before_per_order"])
    be_cont = base_fin["break_even_orders_continuous"]
    be_int = base_fin["break_even_orders_rounded"]
    top_cm_txt = f"₹{top['base_cm_after']:,.2f}" if top and top.get("base_cm_after") is not None else "N/A"
    top_inter_txt = f"{top['intervention_pct_rms']:.2f}%" if top and top.get("intervention_pct_rms") is not None else "N/A"
    excluded_note = (
        f"{len(excluded)} alternative(s) excluded by hard constraints ({', '.join(e['label'] for e in excluded[:3])})."
        if excluded
        else "All candidate strategies satisfied active hard constraints."
    )
    explanation = ExplanationBlock(
        what_happened=(
            f"Under Scenario {request.refund_scenario} ({scope_meta['label']}), night delivery generated "
            f"₹{base_cm:,.2f} post-fixed contribution (₹{base_fin['cm_after_per_order']:,.2f}/order) on "
            f"{base_fin['total_orders']:,.0f} orders across {base_in.operating_store_nights} store-nights."
        ),
        why_it_happened=(
            f"Although unit variable contribution is positive (₹{var_po:,.2f}/order), fixed night dark-store "
            f"costs (₹{base_fin['fixed_costs']:,.0f} total) are only absorbed at {base_in.orders_per_store_night:.2f} orders/sn "
            f"versus {f'{be_cont:.2f}' if be_cont is not None else 'N/A'} continuous break-even ({f'{be_int}' if be_int is not None else 'N/A'} integer target)."
        ),
        why_not_alternatives=(
            f"{excluded_note} Status quo sustains a ₹{abs(base_cm):,.2f} deficit; single-lever fee or rider cuts alone "
            f"hit illustrative bounds before closing the deficit, while aggressive single-lever demand (+44.2%) carries higher execution risk."
        ),
        what_must_be_true=[
            f"Recommended option ({rec_label}) achieves {top_cm_txt} CM at ~{top_inter_txt} RMS normalized change — real customer retention must be pilot-verified.",
            "Actual net refund reversal rate must be confirmed by Finance (Scenario A–C span ₹{:,.2f}).".format(refund_gap),
            "Any store-hour pause assumes verified avoidable fixed-cost savings (not the illustrative 70% placeholder).",
        ],
        what_could_go_wrong=[
            "Unobserved fee elasticity could reduce night volume and worsen fixed-cost absorption.",
            "Last-mile rider cost surge (+15%) or festive/weather demand shocks not captured in the 56-night dataset.",
            "Nonconvex local solver (FEASIBLE_LOCAL) does not prove mathematical global optimality.",
        ],
        what_would_change_decision=[
            "Verified refund losses > 40% of refunded GMV or rider cost > ₹63/order sustained.",
            "Controlled 3-arm pilot demonstrating positive variable CM/user vs. control at Bonferroni α=0.025.",
            "Executive committee changing priority weights (e.g., shifting strongly toward geographic coverage vs. capital preservation).",
        ],
        what_to_do_next=[
            "Approve stopping unconditional free night delivery promotions (Days 0–7).",
            "Complete Finance refund-accounting & store fixed-cost avoidability audits (Days 0–7).",
            "Pre-register and execute the CFO Memo v1.1 proposed 3-arm pricing/MOV pilot before network rollout (Days 8–60).",
        ],
    )

    headline = (
        f"Recommend {rec_label} (status: {status_label}) under '{profile_meta['label']}' preferences; "
        f"human executive approval required before execution."
    )

    evidence_items = [
        EvidenceItem(
            evidence_id="DEC-EV-01",
            label="Post-Fixed Contribution (Active Scope)",
            source="src.dashboard.simulator.compute_scenario / store_night_profitability",
            classification="VERIFIED_HISTORICAL",
            value_display=f"₹{base_cm:,.2f}",
            scope=scope_meta["label"],
            period="2026-09-28 to 2026-11-22 IST",
            note=f"Refund Scenario {request.refund_scenario}. Excludes corporate overhead.",
        ),
        EvidenceItem(
            evidence_id="DEC-EV-02",
            label="Refund Sensitivity Span (Scen A → C)",
            source="compute_scenario (A/B/C)",
            classification="CONDITIONAL_SCENARIO",
            value_display=f"₹{fin_a['cm_after_store']:,.2f} → ₹{fin_c['cm_after_store']:,.2f}",
            scope=scope_meta["label"],
            period="2026-09-28 to 2026-11-22 IST",
            note="Official cost_sheet.json leaves refund reversal unspecified.",
        ),
        EvidenceItem(
            evidence_id="DEC-EV-03",
            label="Free-Delivery Experiment ITT Impact",
            source="reports/cfo_memo_summary.json / experiment_itt_summary",
            classification="OBSERVED_EXPERIMENT",
            value_display=f"+{exp_stats['orders_lift_pct']:.2f}% orders | ₹{exp_stats['var_cm_diff_inr']:,.2f} var CM/user",
            scope="n = 42,000 assigned customers",
            period="2026-09-28 to 2026-11-22 IST",
            note="Randomization mechanism undocumented; causal interpretation conditional.",
        ),
        EvidenceItem(
            evidence_id="DEC-EV-04",
            label="Phase 8A Holdout Demand Forecast Accuracy",
            source="reports/forecasting_summary.json (gbr_pooled)",
            classification="FORECAST_ESTIMATE",
            value_display=f"7d WAPE {fc_summary.get('holdout_7d', {}).get('wape_pct', 14.53):.2f}% | 80% cov {fc_summary.get('holdout_coverage_80_pct', 83.93):.1f}%",
            scope="16 night-enabled stores (224 holdout store-nights)",
            period="2026-11-09 to 2026-11-22 IST (holdout)",
            note="Short 56-night history; empirical residual intervals.",
        ),
        EvidenceItem(
            evidence_id="DEC-EV-05",
            label="MCDA Top Ranked Alternative",
            source="src.decision_intelligence.decision_scoring",
            classification="LOCAL_OPTIMIZATION",
            value_display=f"{rec_label} (score {top['composite_score']:.1f}/100)" if top else "None feasible",
            scope=scope_meta["label"],
            period="Scenario evaluation",
            note="Depends on management preference weights & active hard constraints.",
        ),
    ]

    disclosures = [
        "Contribution margin excludes corporate overhead, marketing, technology, and taxes — it is NOT company-wide net profit.",
        "Management preference weights and hard constraints reflect decision-maker judgment, not empirical facts.",
        "Optimizer strategies use multi-start SLSQP (FEASIBLE_LOCAL); global optimality is NOT mathematically guaranteed.",
        "Stress survival counts (e.g., 2/10 viable) and regret values reflect deterministic shocks — NOT statistical probabilities.",
        "Static historical snapshot ends 2026-11-22 IST. No live production data feed is connected.",
        "All actions require explicit human management approval before execution.",
    ]

    return DecisionResponse(
        request_id=f"DEC-{uuid.uuid4().hex[:8].upper()}",
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        status=status,
        status_label=status_label,
        recommended_strategy_id=rec_id,
        recommended_strategy_label=rec_label,
        recommendation_headline=headline,
        scope_meta=scope_meta,
        objective_meta=obj_meta,
        profile_meta=profile_meta,
        weights_used={k: round(v, 4) for k, v in weights.items()},
        hard_constraints_applied=request.hard_constraints.model_dump(),
        baseline_financials={
            **{k: round(v, 4) if isinstance(v, float) else v for k, v in base_fin.items()},
            "cm_after_a": round(float(fin_a["cm_after_store"]), 2),
            "cm_after_b": round(float(fin_b["cm_after_store"]), 2),
            "cm_after_c": round(float(fin_c["cm_after_store"]), 2),
            "refund_exposure_gap_inr": round(refund_gap, 2),
        },
        explanation=explanation,
        decision_matrix=ranked,
        excluded_alternatives=excluded,
        regret_analysis=regret,
        driver_analysis=driver_analysis,
        counterfactuals=counterfactuals,
        risk_summary=risk_summary,
        ranking_sensitivity=ranking_sens,
        market_actions=market_info,
        action_plan=action_plan,
        monitoring_scorecard=monitoring,
        reversal_conditions=reversal_conditions,
        evidence_items=evidence_items,
        disclosures=disclosures,
    )

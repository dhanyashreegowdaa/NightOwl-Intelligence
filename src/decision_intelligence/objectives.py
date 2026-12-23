"""Management objectives and configurable decision-preference profiles.

All weights represent explicit management preferences (NOT empirical facts or
observed implementation costs). Users can override weights per analysis request.
"""

from __future__ import annotations

from typing import Any

from src.decision_intelligence.schemas import (
    DecisionObjectiveId,
    ManagementProfileId,
    PreferenceWeights,
)


CRITERION_METADATA: dict[str, dict[str, str]] = {
    "base_cm_after": {
        "label": "Post-Fixed Contribution (Base)",
        "unit": "INR",
        "direction": "maximize",
        "description": "Contribution after allocated fixed store costs under the selected refund scenario.",
    },
    "downside_worst_case_cm": {
        "label": "Worst-Case Stress CM",
        "unit": "INR",
        "direction": "maximize",
        "description": "Minimum post-fixed contribution across the 10 deterministic assumption shocks.",
    },
    "intervention_feasibility": {
        "label": "Operational Simplicity (Low Intervention)",
        "unit": "% RMS (inverted)",
        "direction": "maximize",
        "description": "Lower required normalized change from baseline scores higher (easier execution).",
    },
    "stress_survival": {
        "label": "Stress-Test Survival Count",
        "unit": "count / 10",
        "direction": "maximize",
        "description": "Number of deterministic shocks remaining >= ₹0 CM (NOT a probability).",
    },
    "geographic_coverage": {
        "label": "Geographic / Order Coverage",
        "unit": "coverage index",
        "direction": "maximize",
        "description": "Cities/orders retained relative to status quo across the 4 markets.",
    },
    "refund_resilience": {
        "label": "Refund Downside Resilience",
        "unit": "INR exposure (inverted)",
        "direction": "maximize",
        "description": "Smaller gap between Scenario A and Scenario C full-refund stress scores higher.",
    },
}


MANAGEMENT_PROFILES: dict[ManagementProfileId, dict[str, Any]] = {
    "cfo": {
        "id": "cfo",
        "label": "CFO — Capital Preservation & Profitability",
        "description": "Prioritizes eliminating operating losses, protecting downside stress outcomes, and limiting refund exposure.",
        "weights": PreferenceWeights(
            base_cm_after=0.30,
            downside_worst_case_cm=0.25,
            intervention_feasibility=0.10,
            stress_survival=0.15,
            geographic_coverage=0.05,
            refund_resilience=0.15,
        ).model_dump(),
    },
    "coo": {
        "id": "coo",
        "label": "COO — Operational Feasibility & Stability",
        "description": "Prioritizes low operational disruption, achievable store-level execution, and downside resilience.",
        "weights": PreferenceWeights(
            base_cm_after=0.15,
            downside_worst_case_cm=0.20,
            intervention_feasibility=0.35,
            stress_survival=0.15,
            geographic_coverage=0.10,
            refund_resilience=0.05,
        ).model_dump(),
    },
    "growth": {
        "id": "growth",
        "label": "Growth — Market Reach & Controlled Scale",
        "description": "Weights geographic coverage and low volume shock while still penalizing unsustainable losses.",
        "weights": PreferenceWeights(
            base_cm_after=0.20,
            downside_worst_case_cm=0.10,
            intervention_feasibility=0.15,
            stress_survival=0.10,
            geographic_coverage=0.35,
            refund_resilience=0.10,
        ).model_dump(),
    },
    "balanced": {
        "id": "balanced",
        "label": "Balanced Executive Committee",
        "description": "Equal-leaning trade-off across profitability, downside protection, execution simplicity, and footprint.",
        "weights": PreferenceWeights(
            base_cm_after=0.22,
            downside_worst_case_cm=0.18,
            intervention_feasibility=0.20,
            stress_survival=0.15,
            geographic_coverage=0.15,
            refund_resilience=0.10,
        ).model_dump(),
    },
}


DECISION_OBJECTIVES: dict[DecisionObjectiveId, dict[str, str]] = {
    "minimize_operating_loss": {
        "label": "Minimize Operating Loss",
        "optimizer_objective": "min_loss",
        "recommended_profile": "cfo",
        "description": "Reduce near-term post-fixed contribution deficit within active bounds.",
    },
    "achieve_break_even": {
        "label": "Achieve Break-Even",
        "optimizer_objective": "break_even",
        "recommended_profile": "balanced",
        "description": "Find the smallest feasible combination of levers that brings post-fixed CM to >= ₹0.",
    },
    "maximize_contribution": {
        "label": "Maximize Conditional Contribution",
        "optimizer_objective": "max_contribution",
        "recommended_profile": "cfo",
        "description": "Upper-bound contribution ceiling inside active scenario bounds (not a forecast).",
    },
    "minimize_intervention": {
        "label": "Minimize Operational Intervention",
        "optimizer_objective": "min_intervention",
        "recommended_profile": "coo",
        "description": "Reach break-even with the lowest weighted RMS distance from baseline.",
    },
    "protect_downside_resilience": {
        "label": "Protect Downside Resilience",
        "optimizer_objective": "break_even",
        "recommended_profile": "cfo",
        "description": "Favor alternatives minimizing worst-case loss and regret across 10 deterministic shocks.",
    },
    "preserve_customer_experience": {
        "label": "Preserve Customer Experience",
        "optimizer_objective": "break_even",
        "recommended_profile": "growth",
        "description": "Avoid sharp price shocks or aggressive fee hikes without controlled retention testing.",
    },
    "maintain_geographic_coverage": {
        "label": "Maintain Geographic Coverage",
        "optimizer_objective": "break_even",
        "recommended_profile": "growth",
        "description": "Retain multi-city presence while diagnosing underperforming stores.",
    },
    "balance_growth_and_profitability": {
        "label": "Balance Growth & Profitability",
        "optimizer_objective": "break_even",
        "recommended_profile": "balanced",
        "description": "Jointly weigh order retention, unit contribution, and execution complexity.",
    },
    "minimize_fixed_cost_exposure": {
        "label": "Minimize Fixed-Cost Exposure",
        "optimizer_objective": "min_loss",
        "recommended_profile": "cfo",
        "description": "Evaluate selective hub concentration and dark-store night cost rationalization.",
    },
    "optimize_pilot_readiness": {
        "label": "Optimize Pilot Readiness",
        "optimizer_objective": "break_even",
        "recommended_profile": "coo",
        "description": "Prioritize testable, reversible interventions suitable for controlled A/B piloting.",
    },
    "achieve_target_contribution": {
        "label": "Achieve Target Contribution",
        "optimizer_objective": "target_contribution",
        "recommended_profile": "cfo",
        "description": "Test feasibility of reaching a user-defined INR post-fixed contribution target.",
    },
}


def resolve_weights(
    profile: ManagementProfileId,
    custom_weights: PreferenceWeights | None = None,
) -> dict[str, float]:
    """Return normalized criterion weights summing to 1.0."""
    raw = (
        custom_weights.model_dump()
        if custom_weights is not None
        else dict(MANAGEMENT_PROFILES[profile]["weights"])
    )
    total = sum(max(0.0, float(v)) for v in raw.values())
    if total <= 0.0:
        n = len(raw)
        return {k: round(1.0 / n, 6) for k in raw}
    return {k: float(v) / total for k, v in raw.items()}

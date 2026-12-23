"""Typed Pydantic schemas for Phase 8D Explainable Decision Intelligence."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


RefundScenario = Literal["A", "B", "C"]
ScopeLevel = Literal["overall", "city", "store"]

DecisionStatus = Literal[
    "PROCEED_TO_CONTROLLED_PILOT",
    "CONDITIONAL_APPROVAL",
    "HOLD_AND_VALIDATE",
    "REDESIGN_REQUIRED",
    "NOT_FEASIBLE_UNDER_CONSTRAINTS",
    "INSUFFICIENT_EVIDENCE",
]

EvidenceClass = Literal[
    "VERIFIED_HISTORICAL",
    "OBSERVED_EXPERIMENT",
    "FORECAST_ESTIMATE",
    "CONDITIONAL_SCENARIO",
    "LOCAL_OPTIMIZATION",
    "PROPOSED",
]

ManagementProfileId = Literal["cfo", "coo", "growth", "balanced"]

DecisionObjectiveId = Literal[
    "minimize_operating_loss",
    "achieve_break_even",
    "maximize_contribution",
    "minimize_intervention",
    "protect_downside_resilience",
    "preserve_customer_experience",
    "maintain_geographic_coverage",
    "balance_growth_and_profitability",
    "minimize_fixed_cost_exposure",
    "optimize_pilot_readiness",
    "achieve_target_contribution",
]

ScoringCriterionId = Literal[
    "base_cm_after",
    "downside_worst_case_cm",
    "intervention_feasibility",
    "stress_survival",
    "geographic_coverage",
    "refund_resilience",
]


class HardConstraints(BaseModel):
    require_break_even: bool = False
    max_loss_inr: float | None = Field(default=None, ge=0.0)
    max_intervention_pct_rms: float | None = Field(default=None, ge=0.0, le=500.0)
    min_cities_covered: int | None = Field(default=None, ge=1, le=4)
    min_stress_viable_count: int | None = Field(default=None, ge=0, le=10)
    max_downside_refund_exposure_inr: float | None = Field(default=None, ge=0.0)
    lock_orders_per_store_night: bool = False


class PreferenceWeights(BaseModel):
    base_cm_after: float = Field(default=0.25, ge=0.0, le=1.0)
    downside_worst_case_cm: float = Field(default=0.20, ge=0.0, le=1.0)
    intervention_feasibility: float = Field(default=0.20, ge=0.0, le=1.0)
    stress_survival: float = Field(default=0.15, ge=0.0, le=1.0)
    geographic_coverage: float = Field(default=0.10, ge=0.0, le=1.0)
    refund_resilience: float = Field(default=0.10, ge=0.0, le=1.0)


class DecisionRequest(BaseModel):
    scope_level: ScopeLevel = "overall"
    entity_id: str | None = None
    refund_scenario: RefundScenario = "A"
    objective: DecisionObjectiveId = "achieve_break_even"
    profile: ManagementProfileId = "cfo"
    custom_weights: PreferenceWeights | None = None
    hard_constraints: HardConstraints = Field(default_factory=HardConstraints)
    target_contribution_inr: float | None = None
    baseline_mode: Literal["historical", "forecast_central", "forecast_downside", "forecast_upside"] = "historical"
    forecast_horizon: int = Field(default=7, ge=7, le=14)
    avoidable_fixed_cost_pct: float = Field(default=70.0, ge=0.0, le=100.0)
    demand_transfer_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    include_driver_attribution: bool = True
    include_ranking_sensitivity: bool = True
    include_forecast_importance: bool = False


class EvidenceItem(BaseModel):
    evidence_id: str
    label: str
    source: str
    classification: EvidenceClass
    value_display: str
    scope: str
    period: str
    note: str | None = None


class ExplanationBlock(BaseModel):
    what_happened: str
    why_it_happened: str
    why_not_alternatives: str
    what_must_be_true: list[str]
    what_could_go_wrong: list[str]
    what_would_change_decision: list[str]
    what_to_do_next: list[str]


class RiskRegisterItem(BaseModel):
    risk_id: str
    title: str
    category: Literal["Financial", "Operational", "Experiment", "Forecast", "Optimization", "Data & Governance"]
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    evidence_basis: str
    exposure_estimate: str
    likelihood_note: str
    mitigation: str
    owner_role: str
    reversal_trigger: str


class ActionItem(BaseModel):
    action_id: str
    phase_window: Literal["Days 0–7", "Days 8–30", "Days 31–60", "Days 61–90"]
    title: str
    description: str
    owner_role: str
    approval_required: bool = True
    approval_level: str = "CFO / Exec Committee (Human Approval Required)"
    dependencies: list[str] = Field(default_factory=list)
    measurable_exit_gate: str
    classification: EvidenceClass = "PROPOSED"


class MonitoringMetric(BaseModel):
    metric_id: str
    metric_name: str
    scope: str
    current_baseline: str
    data_cutoff: str
    green_threshold: str
    amber_threshold: str
    red_threshold: str
    cadence: str
    owner_role: str
    data_source: str
    decision_trigger: str


class DecisionResponse(BaseModel):
    request_id: str
    generated_at: str
    data_cutoff: str = "2026-11-22 IST"
    status: DecisionStatus
    status_label: str
    recommended_strategy_id: str | None
    recommended_strategy_label: str
    recommendation_headline: str
    human_approval_required: bool = True
    scope_meta: dict[str, Any]
    objective_meta: dict[str, Any]
    profile_meta: dict[str, Any]
    weights_used: dict[str, float]
    hard_constraints_applied: dict[str, Any]
    baseline_financials: dict[str, Any]
    explanation: ExplanationBlock
    decision_matrix: list[dict[str, Any]]
    excluded_alternatives: list[dict[str, Any]]
    regret_analysis: dict[str, Any]
    driver_analysis: dict[str, Any] | None = None
    counterfactuals: dict[str, Any]
    risk_summary: dict[str, Any]
    ranking_sensitivity: dict[str, Any] | None = None
    market_actions: dict[str, Any]
    action_plan: list[ActionItem]
    monitoring_scorecard: list[MonitoringMetric]
    reversal_conditions: list[dict[str, str]]
    evidence_items: list[EvidenceItem]
    disclosures: list[str]


class DecisionExportRequest(BaseModel):
    response: DecisionResponse
    format: Literal["markdown", "html", "json", "strategy_csv", "risk_csv", "action_csv"] = "markdown"

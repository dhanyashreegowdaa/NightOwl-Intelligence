"""Approved Analytical Tool Registry wrapping existing validated NightOwl services.

Zero duplicated financial math: every tool invokes validated services in
`api.services.analytics`, `api.services.forecasting_service`,
`api.services.optimizer_service`, and `src.dashboard.simulator` directly
(no internal HTTP calls).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, Field

from api.schemas.models import SimulatorRequest
from api.services import analytics, forecasting_service, optimizer_service
from src.decision_intelligence.orchestration import analyze_decision as _di_analyze
from src.decision_intelligence.schemas import DecisionRequest as _DIRequest
from src.research.schemas import ToolExecutionRecord


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
REPORTS_DIR = ROOT_DIR / "reports"

VALID_CITIES = ("Bengaluru", "Mumbai", "Gurugram", "Hyderabad")
VALID_SCENARIOS = ("A", "B", "C")


# ── Typed Tool Input Schemas ─────────────────────────────────────────────────


class EmptyInput(BaseModel):
    pass


class ScopeInput(BaseModel):
    start_date: str = "2026-09-28"
    end_date: str = "2026-11-22"
    city: str | None = None
    store_id: str | None = None
    refund_scenario: str = "A"
    band: str = "night"


class BusinessQuestionInput(BaseModel):
    question_id: str | None = None


class MetricDefInput(BaseModel):
    metric_id: str | None = None


class ForecastInput(BaseModel):
    horizon_days: int = Field(default=7, ge=7, le=14)
    city: str | None = None
    store_id: str | None = None
    refund_scenario: str = "A"


class SimulatorInputModel(BaseModel):
    orders_per_store_night: float | None = Field(default=None, ge=0.0, le=500.0)
    avg_basket_gmv: float | None = Field(default=None, ge=0.0, le=5000.0)
    avg_delivery_fee: float | None = Field(default=None, ge=0.0, le=200.0)
    avg_discount_per_order: float | None = Field(default=None, ge=0.0, le=500.0)
    rider_cost_per_order: float | None = Field(default=None, ge=0.0, le=300.0)
    packaging_cost_per_order: float | None = Field(default=None, ge=0.0, le=100.0)
    fixed_cost_per_store_night: float | None = Field(default=None, ge=0.0, le=20000.0)
    operating_store_nights: int | None = Field(default=None, ge=1, le=2000)
    refund_scenario: str = "A"


class OptimizerInput(BaseModel):
    scope_level: str = "overall"
    entity_id: str | None = None
    baseline_mode: str = "historical"
    forecast_horizon: int = Field(default=7, ge=7, le=14)
    refund_scenario: str = "A"
    objective: str = "break_even"
    target_contribution_inr: float | None = None
    lock_orders_per_store_night: bool = False
    lock_store_nights: bool = True
    include_pareto: bool = True
    pareto_samples: int = Field(default=240, ge=40, le=400)


class PortfolioInput(BaseModel):
    avoidable_fixed_cost_pct: float = Field(default=70.0, ge=0.0, le=100.0)
    demand_transfer_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    refund_scenario: str = "A"
    active_store_ids: list[str] | None = None
    max_orders_per_store_night_capacity: float | None = Field(default=None, gt=0.0)


class DecisionToolInput(BaseModel):
    scope_level: str = "overall"
    entity_id: str | None = None
    refund_scenario: str = "A"
    objective: str = "achieve_break_even"
    profile: str = "cfo"
    avoidable_fixed_cost_pct: float = Field(default=70.0, ge=0.0, le=100.0)
    demand_transfer_pct: float = Field(default=0.0, ge=0.0, le=100.0)


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    input_model: type[BaseModel]
    evidence_source: str
    fn: Callable[[BaseModel], dict[str, Any]]
    allowed_filters: list[str]


def _parse_date(s: str, default: date) -> date:
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        return default


def _norm_city(city: str | None) -> list[str] | None:
    if not city:
        return None
    for c in VALID_CITIES:
        if c.lower() == city.strip().lower():
            return [c]
    return None


def _norm_scen(s: str) -> str:
    up = (s or "A").strip().upper()
    return up if up in VALID_SCENARIOS else "A"


# ── Tool Handler Implementations (Zero Duplicated Math) ──────────────────────


def _t_overview(args: ScopeInput) -> dict[str, Any]:
    sd = _parse_date(args.start_date, date(2026, 9, 28))
    ed = _parse_date(args.end_date, date(2026, 11, 22))
    return analytics.get_overview(sd, ed, _norm_city(args.city), _norm_scen(args.refund_scenario))


def _t_city_prof(args: ScopeInput) -> dict[str, Any]:
    sd = _parse_date(args.start_date, date(2026, 9, 28))
    ed = _parse_date(args.end_date, date(2026, 11, 22))
    m = analytics.get_markets(sd, ed, _norm_city(args.city), None, _norm_scen(args.refund_scenario))
    return {"cities": m["cities"], "refund_scenario": _norm_scen(args.refund_scenario)}


def _t_store_prof(args: ScopeInput) -> dict[str, Any]:
    sd = _parse_date(args.start_date, date(2026, 9, 28))
    ed = _parse_date(args.end_date, date(2026, 11, 22))
    stores = [args.store_id] if args.store_id else None
    m = analytics.get_markets(sd, ed, _norm_city(args.city), stores, _norm_scen(args.refund_scenario))
    return {"stores": m["stores"], "refund_scenario": _norm_scen(args.refund_scenario)}


def _t_hourly_prof(args: ScopeInput) -> dict[str, Any]:
    sd = _parse_date(args.start_date, date(2026, 9, 28))
    ed = _parse_date(args.end_date, date(2026, 11, 22))
    f = analytics.get_financials(sd, ed, _norm_city(args.city), None, args.band if args.band in ("all", "night", "day") else "all", _norm_scen(args.refund_scenario))
    return {"hourly": f["hourly"], "refund_scenario": _norm_scen(args.refund_scenario)}


def _t_weekly_prof(args: ScopeInput) -> dict[str, Any]:
    sd = _parse_date(args.start_date, date(2026, 8, 3))
    ed = _parse_date(args.end_date, date(2026, 11, 22))
    ov = analytics.get_overview(sd, ed, _norm_city(args.city), _norm_scen(args.refund_scenario))
    return {"weekly_trend": ov["weekly_trend"]}


def _t_unit_economics(args: ScopeInput) -> dict[str, Any]:
    sd = _parse_date(args.start_date, date(2026, 9, 28))
    ed = _parse_date(args.end_date, date(2026, 11, 22))
    f = analytics.get_financials(sd, ed, _norm_city(args.city), [args.store_id] if args.store_id else None, "all", _norm_scen(args.refund_scenario))
    return {"night": f["night"], "day": f["day"], "selected": f["selected"], "meta": f["meta"]}


def _t_break_even(args: ScopeInput) -> dict[str, Any]:
    sd = _parse_date(args.start_date, date(2026, 9, 28))
    ed = _parse_date(args.end_date, date(2026, 11, 22))
    f = analytics.get_financials(sd, ed, _norm_city(args.city), None, "night", _norm_scen(args.refund_scenario))
    return {"break_even": f["break_even"], "night": f["night"]}


def _t_refund_sensitivity(args: ScopeInput) -> dict[str, Any]:
    sd = _parse_date(args.start_date, date(2026, 9, 28))
    ed = _parse_date(args.end_date, date(2026, 11, 22))
    f = analytics.get_financials(sd, ed, _norm_city(args.city), None, "night", "A")
    return {"refund_sensitivity": f["refund_sensitivity"], "night_a": f["night"]}


def _t_experiment(_: EmptyInput) -> dict[str, Any]:
    return analytics.get_experiment()


def _t_business_question(args: BusinessQuestionInput) -> dict[str, Any]:
    payload = analytics.get_business_answers()
    if args.question_id:
        qid = args.question_id.strip().upper()
        if not qid.startswith("Q"):
            qid = f"Q{qid}"
        hits = [a for a in payload["answers"] if a["question_id"].upper() == qid]
        return {"answers": hits, "count": len(hits)}
    return payload


def _t_data_quality(_: EmptyInput) -> dict[str, Any]:
    return analytics.get_data_quality()


def _t_metric_def(args: MetricDefInput) -> dict[str, Any]:
    return analytics.get_metrics_catalog(args.metric_id)


def _t_forecast(args: ForecastInput) -> dict[str, Any]:
    ov = forecasting_service.get_forecast_overview()
    dem = forecasting_service.get_forecast_demand(
        horizon=args.horizon_days if args.horizon_days in (7, 14) else 7,
        city=_norm_city(args.city)[0] if _norm_city(args.city) else None,
        store_id=args.store_id,
    )
    fin = forecasting_service.get_forecast_financial_outlook(
        horizon=args.horizon_days if args.horizon_days in (7, 14) else 7,
        scenario=_norm_scen(args.refund_scenario),
        city=_norm_city(args.city)[0] if _norm_city(args.city) else None,
    )
    return {"overview": ov, "demand": dem, "financial_outlook": fin}


def _t_simulator(args: SimulatorInputModel) -> dict[str, Any]:
    base = analytics.get_simulator_baseline()["baseline_inputs"]
    req = SimulatorRequest(
        orders_per_store_night=args.orders_per_store_night if args.orders_per_store_night is not None else base["orders_per_store_night"],
        avg_basket_gmv=args.avg_basket_gmv if args.avg_basket_gmv is not None else base["avg_basket_gmv"],
        avg_delivery_fee=args.avg_delivery_fee if args.avg_delivery_fee is not None else base["avg_delivery_fee"],
        avg_discount_per_order=args.avg_discount_per_order if args.avg_discount_per_order is not None else base["avg_discount_per_order"],
        rider_cost_per_order=args.rider_cost_per_order if args.rider_cost_per_order is not None else base["rider_cost_per_order"],
        packaging_cost_per_order=args.packaging_cost_per_order if args.packaging_cost_per_order is not None else base["packaging_cost_per_order"],
        fixed_cost_per_store_night=args.fixed_cost_per_store_night if args.fixed_cost_per_store_night is not None else base["fixed_cost_per_store_night"],
        operating_store_nights=args.operating_store_nights if args.operating_store_nights is not None else base["operating_store_nights"],
        refund_rate_pct=base["refund_rate_pct"],
        refund_scenario=_norm_scen(args.refund_scenario),
        gross_margin_rate=base["gross_margin_rate"],
    )
    return analytics.run_simulation(req)


def _t_opt_baseline(args: OptimizerInput) -> dict[str, Any]:
    return optimizer_service.get_optimizer_baseline(
        scope_level=args.scope_level,
        entity_id=args.entity_id,
        baseline_mode=args.baseline_mode,
        forecast_horizon=args.forecast_horizon,
        refund_scenario=_norm_scen(args.refund_scenario),
    )


def _t_opt_solve(args: OptimizerInput) -> dict[str, Any]:
    base_data = optimizer_service.get_optimizer_baseline(
        scope_level=args.scope_level,
        entity_id=args.entity_id,
        baseline_mode=args.baseline_mode,
        forecast_horizon=args.forecast_horizon,
        refund_scenario=_norm_scen(args.refund_scenario),
    )
    bound_overrides = []
    for b in base_data["bounds"]:
        locked = b["locked"]
        if b["name"] == "orders_per_store_night" and args.lock_orders_per_store_night:
            locked = True
        if b["name"] == "operating_store_nights":
            locked = args.lock_store_nights
        bound_overrides.append({
            "name": b["name"],
            "lower": b["lower"],
            "upper": b["upper"],
            "locked": locked,
            "weight": b["weight"],
        })
    return optimizer_service.solve_optimizer_request({
        "scope_level": args.scope_level,
        "entity_id": args.entity_id,
        "baseline_mode": args.baseline_mode,
        "forecast_horizon": args.forecast_horizon,
        "refund_scenario": _norm_scen(args.refund_scenario),
        "objective": args.objective,
        "target_contribution_inr": args.target_contribution_inr,
        "bounds": bound_overrides,
        "include_pareto": args.include_pareto,
        "pareto_samples": args.pareto_samples,
    })


def _load_opt_summary() -> dict[str, Any]:
    p = REPORTS_DIR / "optimization_summary.json"
    if not p.exists():
        raise FileNotFoundError("reports/optimization_summary.json missing. Run src.optimization.pipeline.")
    return json.loads(p.read_text(encoding="utf-8"))


def _t_strategy_comparison(_: EmptyInput) -> dict[str, Any]:
    s = _load_opt_summary()
    return {
        "strategies": s["strategies"],
        "break_even_solution": s["break_even_solution"],
        "max_contribution_solution": s["max_contribution_solution"],
        "baseline_financials": s["baseline_financials"],
    }


def _t_stress_tests(_: EmptyInput) -> dict[str, Any]:
    s = _load_opt_summary()
    return {"stress_summary": s["stress_summary"], "strategies": s["strategies"]}


def _t_pareto(_: EmptyInput) -> dict[str, Any]:
    s = _load_opt_summary()
    return {"pareto_summary": s["pareto_summary"], "strategies": s["strategies"]}


def _t_portfolio(args: PortfolioInput) -> dict[str, Any]:
    return optimizer_service.portfolio_request({
        "avoidable_fixed_cost_pct": args.avoidable_fixed_cost_pct,
        "demand_transfer_pct": args.demand_transfer_pct,
        "refund_scenario": _norm_scen(args.refund_scenario),
        "active_store_ids": args.active_store_ids,
        "max_orders_per_store_night_capacity": args.max_orders_per_store_night_capacity,
    })


def _t_cfo(_: EmptyInput) -> dict[str, Any]:
    p = REPORTS_DIR / "cfo_memo_summary.json"
    if not p.exists():
        raise FileNotFoundError("reports/cfo_memo_summary.json missing.")
    return json.loads(p.read_text(encoding="utf-8"))


# ── Phase 8D Decision Intelligence Tool Adapters ───────────────────────────────


def _run_di(args: DecisionToolInput, *, drivers: bool = False, sens: bool = False):
    return _di_analyze(
        _DIRequest(
            scope_level=args.scope_level if args.scope_level in ("overall", "city", "store") else "overall",  # type: ignore[arg-type]
            entity_id=args.entity_id,
            refund_scenario=_norm_scen(args.refund_scenario),  # type: ignore[arg-type]
            objective=args.objective,  # type: ignore[arg-type]
            profile=args.profile if args.profile in ("cfo", "coo", "growth", "balanced") else "cfo",  # type: ignore[arg-type]
            avoidable_fixed_cost_pct=args.avoidable_fixed_cost_pct,
            demand_transfer_pct=args.demand_transfer_pct,
            include_driver_attribution=drivers,
            include_ranking_sensitivity=sens,
            include_forecast_importance=False,
        )
    )


def _t_di_drivers(args: DecisionToolInput) -> dict[str, Any]:
    r = _run_di(args, drivers=True)
    return {"request_id": r.request_id, "scope": r.scope_meta, "driver_analysis": r.driver_analysis, "baseline_financials": r.baseline_financials}


def _t_di_counterfactuals(args: DecisionToolInput) -> dict[str, Any]:
    r = _run_di(args)
    return {"request_id": r.request_id, "scope": r.scope_meta, "counterfactuals": r.counterfactuals}


def _t_di_compare(args: DecisionToolInput) -> dict[str, Any]:
    r = _run_di(args, sens=True)
    return {"request_id": r.request_id, "status": r.status, "recommended_strategy_label": r.recommended_strategy_label, "decision_matrix": r.decision_matrix, "excluded_alternatives": r.excluded_alternatives, "ranking_sensitivity": r.ranking_sensitivity}


def _t_di_recommendation(args: DecisionToolInput) -> dict[str, Any]:
    r = _run_di(args, drivers=True, sens=True)
    return {"request_id": r.request_id, "status": r.status, "status_label": r.status_label, "recommended_strategy_id": r.recommended_strategy_id, "recommended_strategy_label": r.recommended_strategy_label, "recommendation_headline": r.recommendation_headline, "explanation": r.explanation.model_dump(), "decision_matrix": r.decision_matrix[:4], "human_approval_required": r.human_approval_required, "disclosures": r.disclosures}


def _t_di_risk(args: DecisionToolInput) -> dict[str, Any]:
    r = _run_di(args)
    return {"request_id": r.request_id, "risk_summary": r.risk_summary, "regret_analysis": r.regret_analysis}


def _t_di_markets(args: DecisionToolInput) -> dict[str, Any]:
    r = _run_di(args)
    return {"request_id": r.request_id, "market_actions": r.market_actions}


def _t_di_reversals(args: DecisionToolInput) -> dict[str, Any]:
    r = _run_di(args, sens=True)
    return {"request_id": r.request_id, "reversal_conditions": r.reversal_conditions, "ranking_sensitivity": r.ranking_sensitivity}


def _t_di_monitoring(args: DecisionToolInput) -> dict[str, Any]:
    r = _run_di(args)
    return {"request_id": r.request_id, "data_cutoff": r.data_cutoff, "monitoring_scorecard": [m.model_dump() for m in r.monitoring_scorecard]}


TOOL_REGISTRY: dict[str, ToolDefinition] = {
    "get_overview_metrics": ToolDefinition("get_overview_metrics", "Retrieve validated executive KPIs, waterfall, weekly trend, and city comparison.", ScopeInput, "DuckDB nightowl.duckdb (via analytics.get_overview)", _t_overview, ["start_date", "end_date", "city", "refund_scenario"]),
    "get_city_profitability": ToolDefinition("get_city_profitability", "Compare night profitability, order density, and break-even across cities.", ScopeInput, "DuckDB store_night_profitability (via analytics.get_markets)", _t_city_prof, ["start_date", "end_date", "city", "refund_scenario"]),
    "get_store_profitability": ToolDefinition("get_store_profitability", "Retrieve profitability and store-night metrics for individual night-enabled stores.", ScopeInput, "DuckDB store_night_profitability (via analytics.get_markets)", _t_store_prof, ["start_date", "end_date", "city", "store_id", "refund_scenario"]),
    "get_hourly_profitability": ToolDefinition("get_hourly_profitability", "Retrieve IST hour-by-hour demand, rider cost, and contribution margin.", ScopeInput, "DuckDB hourly_profitability (via analytics.get_financials)", _t_hourly_prof, ["start_date", "end_date", "city", "band", "refund_scenario"]),
    "get_weekly_profitability": ToolDefinition("get_weekly_profitability", "Retrieve 16-week order and launch-period trend series.", ScopeInput, "DuckDB weekly_profitability (via analytics.get_overview)", _t_weekly_prof, ["start_date", "end_date", "city"]),
    "get_unit_economics": ToolDefinition("get_unit_economics", "Retrieve full day vs. night revenue, cost, margin, SLA, and refund decomposition.", ScopeInput, "DuckDB order_unit_economics (via analytics.get_financials)", _t_unit_economics, ["start_date", "end_date", "city", "store_id", "refund_scenario"]),
    "get_break_even": ToolDefinition("get_break_even", "Retrieve continuous and rounded break-even order density & required basket values.", ScopeInput, "DuckDB break_even_analysis (via analytics.get_financials)", _t_break_even, ["city", "refund_scenario"]),
    "get_refund_sensitivity": ToolDefinition("get_refund_sensitivity", "Compare Scenarios A (0%), B (22%), and C (100%) refund sensitivity.", ScopeInput, "DuckDB refund_sensitivity_analysis (via analytics.get_financials)", _t_refund_sensitivity, ["city"]),
    "get_experiment_results": ToolDefinition("get_experiment_results", "Retrieve 42,000-customer ITT A/B experiment estimates, CIs, Holm p-values, and integrity checks.", EmptyInput, "reports/experiment_summary.json & DuckDB experiment_user_metrics", _t_experiment, []),
    "get_business_question": ToolDefinition("get_business_question", "Retrieve one or all 12 official competition answers with validated SQL.", BusinessQuestionInput, "DuckDB business_questions_answers", _t_business_question, ["question_id"]),
    "get_data_quality_summary": ToolDefinition("get_data_quality_summary", "Retrieve deduplication, UTC timestamp conversion, refund reconciliation, and SHA-256 audit.", EmptyInput, "reports/cleaning_summary.json & reports/initial_data_audit.md", _t_data_quality, []),
    "get_metric_definition": ToolDefinition("get_metric_definition", "Retrieve official metric formulas, denominators, and methodological limitations.", MetricDefInput, "api.services.metrics_catalog", _t_metric_def, ["metric_id"]),
    "get_forecast": ToolDefinition("get_forecast", "Retrieve Phase 8A historical-origin 7d/14d demand forecasts, intervals, and conditional outlook.", ForecastInput, "DuckDB forecast_* tables & reports/forecasting_summary.json", _t_forecast, ["horizon_days", "city", "store_id", "refund_scenario"]),
    "run_profitability_scenario": ToolDefinition("run_profitability_scenario", "Run deterministic profitability simulation via src.dashboard.simulator.compute_scenario.", SimulatorInputModel, "src.dashboard.simulator.compute_scenario", _t_simulator, ["orders_per_store_night", "avg_basket_gmv", "avg_delivery_fee", "rider_cost_per_order", "fixed_cost_per_store_night", "refund_scenario"]),
    "get_optimizer_baseline": ToolDefinition("get_optimizer_baseline", "Retrieve Phase 8B decision-variable baselines, bounds, experiment & forecast metadata.", OptimizerInput, "src.optimization.constraints", _t_opt_baseline, ["scope_level", "entity_id", "baseline_mode", "forecast_horizon", "refund_scenario"]),
    "run_strategy_optimization": ToolDefinition("run_strategy_optimization", "Execute constrained nonlinear multi-start SLSQP optimization with optional locked volume.", OptimizerInput, "src.optimization.solver.solve_optimization", _t_opt_solve, ["scope_level", "entity_id", "baseline_mode", "objective", "lock_orders_per_store_night", "refund_scenario"]),
    "get_strategy_comparison": ToolDefinition("get_strategy_comparison", "Retrieve validated Phase 8B 6-archetype comparison.", EmptyInput, "reports/optimization_summary.json", _t_strategy_comparison, []),
    "get_stress_test_results": ToolDefinition("get_stress_test_results", "Retrieve 10-scenario deterministic robustness stress tests across archetypes.", EmptyInput, "reports/optimization_summary.json", _t_stress_tests, []),
    "get_pareto_frontier": ToolDefinition("get_pareto_frontier", "Retrieve 3-objective non-dominated Pareto frontier summary (327 evaluated, 54 frontier).", EmptyInput, "reports/optimization_summary.json", _t_pareto, []),
    "evaluate_store_portfolio": ToolDefinition("evaluate_store_portfolio", "Evaluate store operating configurations under explicit avoidable-cost and transfer assumptions.", PortfolioInput, "src.optimization.portfolio", _t_portfolio, ["avoidable_fixed_cost_pct", "demand_transfer_pct", "refund_scenario", "active_store_ids"]),
    "get_cfo_recommendation": ToolDefinition("get_cfo_recommendation", "Retrieve CFO Strategic Decision Memorandum v1.1 summary and action plan.", EmptyInput, "reports/cfo_memo_summary.json", _t_cfo, []),
    "get_financial_driver_analysis": ToolDefinition("get_financial_driver_analysis", "Decompose contribution drivers via exact Shapley accounting bridge, waterfall & fixed-cost absorption.", DecisionToolInput, "src.decision_intelligence.financial_drivers & attribution", _t_di_drivers, ["scope_level", "entity_id", "refund_scenario"]),
    "get_counterfactual_requirements": ToolDefinition("get_counterfactual_requirements", "Compute single-lever, locked-volume, and illustrative fee-retention break-even counterfactuals.", DecisionToolInput, "src.decision_intelligence.counterfactuals", _t_di_counterfactuals, ["scope_level", "entity_id", "refund_scenario"]),
    "compare_management_strategies": ToolDefinition("compare_management_strategies", "Compare candidate strategies using hard constraints, MCDA utility scoring, and OAT weight sensitivity.", DecisionToolInput, "src.decision_intelligence.decision_scoring", _t_di_compare, ["scope_level", "entity_id", "refund_scenario", "profile"]),
    "get_decision_recommendation": ToolDefinition("get_decision_recommendation", "Generate full 7-part explainable decision recommendation under selected management profile.", DecisionToolInput, "src.decision_intelligence.orchestration", _t_di_recommendation, ["scope_level", "entity_id", "refund_scenario", "profile", "objective"]),
    "get_strategy_risk_assessment": ToolDefinition("get_strategy_risk_assessment", "Retrieve 12-item risk register and minimax/mean regret analysis across 10 deterministic shocks.", DecisionToolInput, "src.decision_intelligence.risk_analysis", _t_di_risk, ["scope_level", "entity_id", "refund_scenario"]),
    "get_market_action_plan": ToolDefinition("get_market_action_plan", "Retrieve rule-based 4-city and 16-store action registers and portfolio sensitivity sweeps.", DecisionToolInput, "src.decision_intelligence.market_actions", _t_di_markets, ["refund_scenario", "avoidable_fixed_cost_pct", "demand_transfer_pct"]),
    "get_decision_reversal_conditions": ToolDefinition("get_decision_reversal_conditions", "Retrieve empirical thresholds and preference-weight sweeps that reverse the top recommendation.", DecisionToolInput, "src.decision_intelligence.ranking_sensitivity", _t_di_reversals, ["profile", "refund_scenario"]),
    "get_monitoring_scorecard": ToolDefinition("get_monitoring_scorecard", "Retrieve management monitoring scorecard anchored to the static 2026-11-22 IST data cutoff.", DecisionToolInput, "src.decision_intelligence.monitoring", _t_di_monitoring, ["refund_scenario"]),
}


def execute_tool(name: str, raw_args: dict[str, Any] | None = None) -> tuple[dict[str, Any] | None, ToolExecutionRecord]:
    """Validate arguments strictly via Pydantic and invoke approved tool safely."""
    t0 = time.perf_counter()
    if name not in TOOL_REGISTRY:
        rec = ToolExecutionRecord(
            tool_name=name,
            arguments=raw_args or {},
            duration_ms=0.0,
            status="BLOCKED",
            error_message=f"Tool '{name}' is not in the approved analytical tool registry.",
        )
        return None, rec

    td = TOOL_REGISTRY[name]
    try:
        parsed = td.input_model.model_validate(raw_args or {})
        out = td.fn(parsed)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        rec = ToolExecutionRecord(
            tool_name=name,
            arguments=parsed.model_dump(),
            duration_ms=dt_ms,
            status="SUCCESS",
        )
        return out, rec
    except Exception as exc:
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        rec = ToolExecutionRecord(
            tool_name=name,
            arguments=raw_args or {},
            duration_ms=dt_ms,
            status="ERROR",
            error_message=f"{type(exc).__name__}: {exc}",
        )
        return None, rec


def list_tool_specs() -> list[dict[str, Any]]:
    return [
        {
            "name": td.name,
            "description": td.description,
            "evidence_source": td.evidence_source,
            "allowed_filters": td.allowed_filters,
            "input_schema": td.input_model.model_json_schema(),
        }
        for td in TOOL_REGISTRY.values()
    ]

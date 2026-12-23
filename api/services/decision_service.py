"""FastAPI service layer for Phase 8D Explainable Decision Intelligence."""

from __future__ import annotations

from typing import Any

from api.services.analytics import sanitize_json
from src.decision_intelligence.export import (
    render_action_csv,
    render_decision_html,
    render_decision_markdown,
    render_risk_csv,
    render_strategy_csv,
)
from src.decision_intelligence.orchestration import analyze_decision, get_capabilities
from src.decision_intelligence.schemas import DecisionExportRequest, DecisionRequest


def capabilities() -> dict[str, Any]:
    return sanitize_json(get_capabilities())


def default_baseline(
    scope_level: str = "overall",
    entity_id: str | None = None,
    refund_scenario: str = "A",
) -> dict[str, Any]:
    req = DecisionRequest(
        scope_level=scope_level,  # type: ignore[arg-type]
        entity_id=entity_id,
        refund_scenario=refund_scenario,  # type: ignore[arg-type]
        include_driver_attribution=True,
        include_ranking_sensitivity=False,
        include_forecast_importance=False,
    )
    res = analyze_decision(req)
    return sanitize_json({
        "request_id": res.request_id,
        "data_cutoff": res.data_cutoff,
        "scope_meta": res.scope_meta,
        "baseline_financials": res.baseline_financials,
        "driver_analysis": res.driver_analysis,
        "evidence_items": [e.model_dump() for e in res.evidence_items],
        "disclosures": res.disclosures,
    })


def run_analysis(req: DecisionRequest) -> dict[str, Any]:
    res = analyze_decision(req)
    return sanitize_json(res.model_dump())


def export_payload(req: DecisionExportRequest) -> tuple[str, str, str]:
    fmt = req.format
    rid = req.response.request_id
    if fmt == "markdown":
        return render_decision_markdown(req.response), "text/markdown; charset=utf-8", f"{rid}_decision_brief.md"
    if fmt == "html":
        return render_decision_html(req.response), "text/html; charset=utf-8", f"{rid}_decision_brief.html"
    if fmt == "strategy_csv":
        return render_strategy_csv(req.response), "text/csv; charset=utf-8", f"{rid}_strategy_matrix.csv"
    if fmt == "risk_csv":
        return render_risk_csv(req.response), "text/csv; charset=utf-8", f"{rid}_risk_register.csv"
    if fmt == "action_csv":
        return render_action_csv(req.response), "text/csv; charset=utf-8", f"{rid}_action_plan.csv"
    return req.response.model_dump_json(indent=2), "application/json", f"{rid}_decision_brief.json"

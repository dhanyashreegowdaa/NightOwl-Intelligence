"""FastAPI router exposing typed read-only analytics & simulator endpoints."""

from __future__ import annotations

import csv
import io
from datetime import date
import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Body, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse

from api.schemas.models import DayNightBand, ExperimentGroup, HealthResponse, RefundScenario, SimulatorRequest
from api.services import analytics, decision_service, forecasting_service, optimizer_service
from src.decision_intelligence.schemas import DecisionExportRequest, DecisionRequest
from src.research import evidence as research_evidence
from src.research import export as research_export
from src.research import orchestrator as research_orchestrator
from src.research import providers as research_providers
from src.research.schemas import (
    ResearchExportRequest,
    ResearchFollowUpRequest,
    ResearchQueryRequest,
)


router = APIRouter(prefix="/api/v1", tags=["NightOwl Analytics"])

DEFAULT_START = date(2026, 9, 28)
DEFAULT_END = date(2026, 11, 22)


def _split_csv_param(val: str | None) -> list[str] | None:
    if not val:
        return None
    items = [x.strip() for x in val.split(",") if x.strip()]
    return items or None


@router.get("/health", response_model=HealthResponse)
def health() -> dict:
    return analytics.get_health()


@router.get("/filters")
def filters() -> dict:
    return analytics.get_filters()


@router.get("/overview")
def overview(
    start_date: date = Query(DEFAULT_START),
    end_date: date = Query(DEFAULT_END),
    cities: str | None = Query(None, description="Comma-separated canonical cities"),
    scenario: RefundScenario = Query("A"),
    experiment_group: ExperimentGroup = Query("all"),
) -> dict:
    if start_date > end_date:
        raise HTTPException(status_code=400, detail="start_date must be <= end_date")
    return analytics.get_overview(start_date, end_date, _split_csv_param(cities), scenario, experiment_group)


@router.get("/financials")
def financials(
    start_date: date = Query(DEFAULT_START),
    end_date: date = Query(DEFAULT_END),
    cities: str | None = Query(None),
    stores: str | None = Query(None),
    band: DayNightBand = Query("all"),
    scenario: RefundScenario = Query("A"),
    experiment_group: ExperimentGroup = Query("all"),
) -> dict:
    if start_date > end_date:
        raise HTTPException(status_code=400, detail="start_date must be <= end_date")
    return analytics.get_financials(start_date, end_date, _split_csv_param(cities), _split_csv_param(stores), band, scenario, experiment_group)


@router.get("/markets")
def markets(
    start_date: date = Query(DEFAULT_START),
    end_date: date = Query(DEFAULT_END),
    cities: str | None = Query(None),
    stores: str | None = Query(None),
    scenario: RefundScenario = Query("A"),
    experiment_group: ExperimentGroup = Query("all"),
) -> dict:
    if start_date > end_date:
        raise HTTPException(status_code=400, detail="start_date must be <= end_date")
    return analytics.get_markets(start_date, end_date, _split_csv_param(cities), _split_csv_param(stores), scenario, experiment_group)


@router.get("/operations")
def operations(
    start_date: date = Query(DEFAULT_START),
    end_date: date = Query(DEFAULT_END),
    cities: str | None = Query(None),
    stores: str | None = Query(None),
    experiment_group: ExperimentGroup = Query("all"),
) -> dict:
    if start_date > end_date:
        raise HTTPException(status_code=400, detail="start_date must be <= end_date")
    return analytics.get_operations(start_date, end_date, _split_csv_param(cities), _split_csv_param(stores), experiment_group)


@router.get("/experiment")
def experiment() -> dict:
    return analytics.get_experiment()


@router.get("/simulator/baseline")
def simulator_baseline() -> dict:
    return analytics.get_simulator_baseline()


@router.post("/simulator/run")
def simulator_run(req: SimulatorRequest) -> dict:
    return analytics.run_simulation(req)


@router.get("/business-answers")
def business_answers() -> dict:
    return analytics.get_business_answers()


@router.get("/business-answers/export.csv")
def business_answers_csv() -> StreamingResponse:
    payload = analytics.get_business_answers()
    rows = payload["answers"]
    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=business_questions_answer_table.csv"},
    )


@router.get("/data-quality")
def data_quality() -> dict:
    return analytics.get_data_quality()


@router.get("/metrics")
def metrics(metric_id: str | None = Query(None)) -> dict:
    res = analytics.get_metrics_catalog(metric_id)
    if metric_id is not None and res["metric"] is None:
        raise HTTPException(status_code=404, detail=f"Unknown metric_id: {metric_id}")
    return res


REPORTS_DIR = Path(__file__).resolve().parent.parent.parent / "reports"


@router.get("/cfo-memo")
def cfo_memo() -> dict:
    path = REPORTS_DIR / "cfo_memo_summary.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="CFO memo summary not generated yet")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/cfo-memo/export.pdf")
def cfo_memo_pdf() -> FileResponse:
    path = REPORTS_DIR / "cfo_memo.pdf"
    if not path.exists():
        raise HTTPException(status_code=404, detail="CFO memo PDF not generated yet")
    return FileResponse(str(path), media_type="application/pdf", filename="NightOwl_CFO_Memorandum.pdf")


@router.get("/cfo-memo/export.md")
def cfo_memo_md() -> FileResponse:
    path = REPORTS_DIR / "cfo_memo.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="CFO memo Markdown not generated yet")
    return FileResponse(str(path), media_type="text/markdown", filename="NightOwl_CFO_Memorandum.md")


# ── Phase 8A: Predictive Demand Intelligence ───────────────────────────────────


@router.get("/forecast/overview")
def forecast_overview() -> dict:
    try:
        return forecasting_service.get_forecast_overview()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/forecast/demand")
def forecast_demand(
    horizon: int = Query(7, description="Forecast horizon in nights (7 or 14)"),
    city: str | None = Query(None),
    store_id: str | None = Query(None),
) -> dict:
    try:
        return forecasting_service.get_forecast_demand(horizon=horizon, city=city or None, store_id=store_id or None)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/forecast/models")
def forecast_models() -> dict:
    try:
        return forecasting_service.get_forecast_models()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/forecast/backtesting")
def forecast_backtesting(
    model: str | None = Query(None),
    split: Literal["validation", "holdout"] = Query("holdout"),
    horizon: int = Query(7, description="Backtest horizon in nights (1, 7, or 14)"),
    city: str | None = Query(None),
) -> dict:
    try:
        return forecasting_service.get_forecast_backtesting(
            model=model or None, split=split, horizon=horizon, city=city or None
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/forecast/financial-outlook")
def forecast_financial_outlook(
    horizon: int = Query(7, description="Forecast horizon in nights (7 or 14)"),
    scenario: RefundScenario = Query("A"),
    city: str | None = Query(None),
) -> dict:
    try:
        return forecasting_service.get_forecast_financial_outlook(
            horizon=horizon, scenario=scenario, city=city or None
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/forecast/export.csv")
def forecast_export_csv(horizon: int = Query(7, description="Forecast horizon in nights (7 or 14)")) -> StreamingResponse:
    try:
        rows = forecasting_service.get_forecast_export_rows(horizon=horizon)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=nightowl_forecast_store_demand_{horizon}d.csv"},
    )


@router.get("/forecast/backtesting/export.csv")
def forecast_backtesting_export_csv() -> StreamingResponse:
    try:
        rows = forecasting_service.get_backtest_export_rows()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=nightowl_forecast_model_comparison.csv"},
    )


# ── Phase 8B: Strategic Profitability Optimizer ────────────────────────────────


@router.get("/optimizer/baseline")
def optimizer_baseline(
    scope_level: str = Query("overall"),
    entity_id: str | None = Query(None),
    baseline_mode: str = Query("historical"),
    forecast_horizon: int = Query(7),
    refund_scenario: RefundScenario = Query("A"),
) -> dict:
    try:
        return optimizer_service.get_optimizer_baseline(
            scope_level=scope_level,
            entity_id=entity_id or None,
            baseline_mode=baseline_mode,
            forecast_horizon=forecast_horizon,
            refund_scenario=refund_scenario,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/optimizer/solve")
def optimizer_solve(payload: dict = Body(...)) -> dict:
    try:
        return optimizer_service.solve_optimizer_request(payload)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/optimizer/stress-test")
def optimizer_stress_test(payload: dict = Body(...)) -> dict:
    try:
        return optimizer_service.stress_test_request(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/optimizer/portfolio")
def optimizer_portfolio(payload: dict = Body(...)) -> dict:
    try:
        return optimizer_service.portfolio_request(payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/optimizer/compare")
def optimizer_compare(payload: dict = Body(...)) -> dict:
    try:
        return optimizer_service.compare_strategies_request(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/optimizer/export")
def optimizer_export(payload: dict = Body(...)) -> StreamingResponse:
    try:
        csv_text = optimizer_service.build_export_csv(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=nightowl_optimization_strategies.csv"},
    )


# ── Phase 8C: Evidence-Grounded AI Financial Research Intelligence ─────────────


@router.get("/research/capabilities")
def research_capabilities() -> dict:
    return research_orchestrator.get_capabilities()


@router.get("/research/health")
def research_health() -> dict:
    p = research_providers.public_provider_status()
    return {
        "status": "ok",
        "data_version": research_evidence.DATA_VERSION,
        "provider": p,
        "sql_mode": "Approved parameterized analytical services only (arbitrary NL2SQL disabled)",
    }


@router.get("/research/starter-questions")
def research_starter_questions() -> dict:
    return {"questions": research_orchestrator.get_starter_questions()}


@router.post("/research/query")
def research_query(req: ResearchQueryRequest) -> dict:
    res = research_orchestrator.run_research_query(
        req.question,
        city=req.city,
        store_id=req.store_id,
        start_date=req.start_date,
        end_date=req.end_date,
        refund_scenario=req.refund_scenario,
        horizon_days=req.horizon_days,
        context=req.context,
    )
    return res.model_dump()


@router.post("/research/follow-up")
def research_follow_up(req: ResearchFollowUpRequest) -> dict:
    from src.research.schemas import ConversationTurn
    turn = ConversationTurn(
        question=req.previous_intent or "",
        intent=req.previous_intent,
        scope=req.scope,
    )
    res = research_orchestrator.run_research_query(
        req.question,
        city=req.city or req.scope.city,
        store_id=req.store_id or req.scope.store_id,
        start_date=req.scope.start_date,
        end_date=req.scope.end_date,
        refund_scenario=req.refund_scenario or req.scope.refund_scenario,
        horizon_days=req.scope.horizon_days,
        context=[turn],
    )
    return res.model_dump()


@router.get("/research/evidence/{evidence_id}")
def research_get_evidence(evidence_id: str) -> dict:
    rec = research_evidence.get_evidence_by_id(evidence_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Evidence record '{evidence_id}' not found in active session cache.")
    return rec.model_dump()


@router.post("/research/export")
def research_export_brief(req: ResearchExportRequest) -> StreamingResponse:
    if req.format == "markdown":
        content = research_export.render_markdown_brief(req.response)
        return StreamingResponse(
            iter([content]),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={req.response.request_id}_research_brief.md"},
        )
    if req.format == "csv":
        content = research_export.render_evidence_csv(req.response)
        return StreamingResponse(
            iter([content]),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={req.response.request_id}_evidence.csv"},
        )
    content = req.response.model_dump_json(indent=2)
    return StreamingResponse(
        iter([content]),
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename={req.response.request_id}_research_brief.json"},
    )


# ── Phase 8D: Explainable Decision Intelligence ───────────────────────────────


@router.get("/decisions/capabilities")
def decisions_capabilities() -> dict:
    return decision_service.capabilities()


@router.get("/decisions/baseline")
def decisions_baseline(
    scope_level: str = Query("overall"),
    entity_id: str | None = Query(None),
    refund_scenario: RefundScenario = Query("A"),
) -> dict:
    try:
        return decision_service.default_baseline(scope_level, entity_id or None, refund_scenario)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/decisions/analyze")
def decisions_analyze(req: DecisionRequest) -> dict:
    try:
        return decision_service.run_analysis(req)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/decisions/drivers")
def decisions_drivers(req: DecisionRequest) -> dict:
    try:
        out = decision_service.run_analysis(req.model_copy(update={"include_driver_attribution": True, "include_ranking_sensitivity": False}))
        return {"request_id": out["request_id"], "scope_meta": out["scope_meta"], "driver_analysis": out["driver_analysis"], "baseline_financials": out["baseline_financials"]}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/decisions/counterfactual")
def decisions_counterfactual(req: DecisionRequest) -> dict:
    try:
        out = decision_service.run_analysis(req.model_copy(update={"include_driver_attribution": False, "include_ranking_sensitivity": False}))
        return {"request_id": out["request_id"], "scope_meta": out["scope_meta"], "counterfactuals": out["counterfactuals"]}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/decisions/compare")
def decisions_compare(req: DecisionRequest) -> dict:
    try:
        out = decision_service.run_analysis(req.model_copy(update={"include_driver_attribution": False}))
        return {
            "request_id": out["request_id"],
            "status": out["status"],
            "recommended_strategy_id": out["recommended_strategy_id"],
            "weights_used": out["weights_used"],
            "decision_matrix": out["decision_matrix"],
            "excluded_alternatives": out["excluded_alternatives"],
            "ranking_sensitivity": out["ranking_sensitivity"],
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/decisions/risk")
def decisions_risk(req: DecisionRequest) -> dict:
    try:
        out = decision_service.run_analysis(req.model_copy(update={"include_driver_attribution": False, "include_ranking_sensitivity": False}))
        return {
            "request_id": out["request_id"],
            "risk_summary": out["risk_summary"],
            "regret_analysis": out["regret_analysis"],
            "reversal_conditions": out["reversal_conditions"],
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/decisions/weight-sensitivity")
def decisions_weight_sensitivity(req: DecisionRequest) -> dict:
    try:
        out = decision_service.run_analysis(req.model_copy(update={"include_driver_attribution": False, "include_ranking_sensitivity": True}))
        return {
            "request_id": out["request_id"],
            "weights_used": out["weights_used"],
            "ranking_sensitivity": out["ranking_sensitivity"],
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/decisions/markets")
def decisions_markets(
    refund_scenario: RefundScenario = Query("A"),
    avoidable_fixed_cost_pct: float = Query(70.0, ge=0.0, le=100.0),
    demand_transfer_pct: float = Query(0.0, ge=0.0, le=100.0),
) -> dict:
    out = decision_service.run_analysis(
        DecisionRequest(
            refund_scenario=refund_scenario,
            avoidable_fixed_cost_pct=avoidable_fixed_cost_pct,
            demand_transfer_pct=demand_transfer_pct,
            include_driver_attribution=False,
            include_ranking_sensitivity=False,
        )
    )
    return {"request_id": out["request_id"], "market_actions": out["market_actions"]}


@router.post("/decisions/portfolio")
def decisions_portfolio(req: DecisionRequest) -> dict:
    out = decision_service.run_analysis(req.model_copy(update={"include_driver_attribution": False, "include_ranking_sensitivity": False}))
    return {
        "request_id": out["request_id"],
        "portfolio_presets": out["market_actions"]["portfolio_presets"],
        "portfolio_sensitivity_sweep": out["market_actions"]["portfolio_sensitivity_sweep"],
        "governance_note": out["market_actions"]["governance_note"],
    }


@router.get("/decisions/action-plan")
def decisions_action_plan(refund_scenario: RefundScenario = Query("A")) -> dict:
    out = decision_service.run_analysis(
        DecisionRequest(
            refund_scenario=refund_scenario,
            include_driver_attribution=False,
            include_ranking_sensitivity=False,
        )
    )
    return {
        "request_id": out["request_id"],
        "action_plan": out["action_plan"],
        "monitoring_scorecard": out["monitoring_scorecard"],
        "reversal_conditions": out["reversal_conditions"],
    }


@router.post("/decisions/export")
def decisions_export(req: DecisionExportRequest) -> StreamingResponse:
    content, media_type, filename = decision_service.export_payload(req)
    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

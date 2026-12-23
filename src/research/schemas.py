"""Typed Pydantic schemas for Phase 8C Evidence-Grounded Research Intelligence."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


EvidenceClassification = Literal[
    "VERIFIED_HISTORICAL",
    "OBSERVED_EXPERIMENT",
    "FORECAST_ESTIMATE",
    "CONDITIONAL_SCENARIO",
    "LOCAL_OPTIMIZATION",
    "INSUFFICIENT_EVIDENCE",
]

ProviderMode = Literal[
    "AI-assisted research",
    "Local analytical mode",
    "Provider unavailable — local fallback",
]

RefundScenario = Literal["A", "B", "C"]


class ResearchScope(BaseModel):
    city: str | None = None
    store_id: str | None = None
    start_date: str = "2026-09-28"
    end_date: str = "2026-11-22"
    refund_scenario: RefundScenario = "A"
    horizon_days: int = Field(default=7, ge=7, le=14)


class ConversationTurn(BaseModel):
    question: str = Field(..., max_length=1200)
    intent: str | None = None
    scope: ResearchScope | None = None
    evidence_ids: list[str] = Field(default_factory=list)


class ResearchQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1200)
    city: str | None = None
    store_id: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    refund_scenario: RefundScenario = "A"
    horizon_days: int = Field(default=7, ge=7, le=14)
    context: list[ConversationTurn] = Field(default_factory=list)


class ResearchFollowUpRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1200)
    previous_request_id: str | None = None
    previous_intent: str | None = None
    scope: ResearchScope = Field(default_factory=ResearchScope)
    refund_scenario: RefundScenario | None = None
    city: str | None = None
    store_id: str | None = None


class EvidenceRecord(BaseModel):
    evidence_id: str
    source_type: str
    source_name: str
    source_version: str = "1.0"
    source_location: str
    metric_id: str | None = None
    metric_value: float | int | str | None = None
    unit: str | None = None
    scope: str = "All 4 Markets (16 Night-Enabled Stores)"
    observation_period: str = "2026-09-28 to 2026-11-22 IST"
    refund_scenario: str | None = None
    numerator: float | int | None = None
    denominator: float | int | None = None
    formula: str | None = None
    executed_query_or_tool: str
    limitations: str | None = None
    generated_at: str


class ClaimItem(BaseModel):
    claim_id: str
    label: str
    metric_id: str
    value: float | int | str | None
    display_value: str
    unit: str | None = None
    scope: str
    period: str
    scenario: str | None = None
    evidence_ids: list[str]
    interpretation_type: EvidenceClassification
    verified: bool = True
    verification_note: str | None = None


class ChartSpec(BaseModel):
    chart_id: str
    chart_type: Literal["bar_h", "bar_v", "line", "waterfall", "scatter", "heatmap", "ci_forest"]
    title: str
    subtitle: str
    unit: str
    scope: str
    period: str
    scenario: str
    x_label: str = ""
    y_label: str = ""
    categories: list[str] = Field(default_factory=list)
    series: list[dict[str, Any]] = Field(default_factory=list)
    reference_lines: list[dict[str, Any]] = Field(default_factory=list)
    table_data: list[dict[str, Any]] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class ToolExecutionRecord(BaseModel):
    tool_name: str
    arguments: dict[str, Any]
    duration_ms: float
    status: Literal["SUCCESS", "ERROR", "BLOCKED"]
    evidence_count: int = 0
    error_message: str | None = None


class ToolDependency(BaseModel):
    tool_name: str
    depends_on: list[str] = Field(default_factory=list)


class ResearchPlan(BaseModel):
    intent: str
    resolved_scope: ResearchScope = Field(default_factory=ResearchScope)
    observation_period: str = "2026-09-28 to 2026-11-22 IST"
    refund_scenario: RefundScenario = "A"
    requested_tools: list[str] = Field(default_factory=list)
    validated_tool_arguments: dict[str, dict[str, Any]] = Field(default_factory=dict)
    tool_dependencies: list[ToolDependency] = Field(default_factory=list)
    clarification_required: bool = False
    clarification_question: str | None = None
    planner_source: Literal["local_router", "llm_planner", "llm_planner_fallback"] = "local_router"


class ExecutionSummary(BaseModel):
    request_id: str
    provider_mode: ProviderMode
    provider_name: str
    model_name: str | None = None
    intent: str
    planner_source: str = "local_router"
    post_synthesis_verified: bool = True
    post_synthesis_failures: list[str] = Field(default_factory=list)
    fallback_triggered: bool = False
    tools_called: list[ToolExecutionRecord]
    total_tool_calls: int
    total_duration_ms: float
    data_version: str
    sql_mode: str = "Approved parameterized templates only (arbitrary SQL disabled)"
    warnings: list[str] = Field(default_factory=list)


class ResearchResponse(BaseModel):
    request_id: str
    question: str
    intent: str
    status: Literal["COMPLETED", "CLARIFICATION_NEEDED", "UNSUPPORTED", "BLOCKED_UNSAFE"]
    provider_mode: ProviderMode
    classification: EvidenceClassification
    scope: ResearchScope
    direct_answer: str
    executive_assessment: str
    key_findings: list[ClaimItem] = Field(default_factory=list)
    charts: list[ChartSpec] = Field(default_factory=list)
    tables: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[EvidenceRecord] = Field(default_factory=list)
    business_implications: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    suggested_follow_ups: list[str] = Field(default_factory=list)
    execution: ExecutionSummary
    exported_markdown: str | None = None


class ResearchExportRequest(BaseModel):
    format: Literal["markdown", "csv", "json"] = "markdown"
    response: ResearchResponse

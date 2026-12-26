"""Typed Pydantic v2 request/response schemas for NightOwl Intelligence API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


RefundScenario = Literal["A", "B", "C"]
DayNightBand = Literal["all", "night", "day"]
ExperimentGroup = Literal["all", "control", "free_delivery"]


class SimulatorRequest(BaseModel):
    orders_per_store_night: float = Field(..., ge=0.0, le=500.0)
    avg_basket_gmv: float = Field(..., ge=0.0, le=5000.0)
    avg_delivery_fee: float = Field(..., ge=0.0, le=200.0)
    avg_discount_per_order: float = Field(..., ge=0.0, le=500.0)
    rider_cost_per_order: float = Field(..., ge=0.0, le=300.0)
    packaging_cost_per_order: float = Field(..., ge=0.0, le=100.0)
    fixed_cost_per_store_night: float = Field(..., ge=0.0, le=50000.0)
    operating_store_nights: int = Field(..., ge=1, le=10000)
    refund_rate_pct: float = Field(0.0, ge=0.0, le=100.0)
    refund_scenario: RefundScenario = "A"
    gross_margin_rate: float = Field(0.22, ge=0.01, le=1.0)


class MetricEvidence(BaseModel):
    id: str
    name: str
    definition: str
    formula: str
    source: str
    observation_period: str
    denominator: str
    refund_scenario_note: str
    validation_reference: str
    limitations: str
    category: str


class HealthResponse(BaseModel):
    status: str
    duckdb_exists: bool
    duckdb_read_only: bool
    analysis_period_start: str
    analysis_period_end: str
    raw_files_verified: bool
    data_mode: str = "historical_snapshot"
    aggregate_snapshot_exists: bool = False
    duckdb_active: bool = False
    disclosures: list[str] = Field(default_factory=list)


class ApiMeta(BaseModel):
    applied_filters: dict[str, Any]
    note: str | None = None

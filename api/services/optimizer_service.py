"""Read-only FastAPI service exposing Phase 8B Strategic Profitability Optimizer."""

from __future__ import annotations

import csv
import io
from functools import lru_cache
from typing import Any

from api.services.analytics import sanitize_json
from src.optimization.constraints import (
    DEFAULT_VARIABLE_ORDER,
    VALID_BASELINE_MODES,
    VALID_OBJECTIVES,
    VALID_SCOPES,
    VARIABLE_SPECS,
    VariableBound,
    build_default_bounds,
    load_baseline_context,
    resolve_scope_baseline,
)
from src.optimization.objectives import OBJECTIVE_DEFINITIONS
from src.optimization.pareto import compute_pareto_analysis
from src.optimization.portfolio import evaluate_portfolio, run_preset_portfolios
from src.optimization.solver import solve_optimization, solve_strategy_archetypes
from src.optimization.stress_testing import evaluate_stress_suite


@lru_cache(maxsize=1)
def _cached_ctx() -> dict[str, Any]:
    return load_baseline_context()


def _serialize_bounds(bounds: dict[str, VariableBound]) -> list[dict[str, Any]]:
    rows = []
    for name in DEFAULT_VARIABLE_ORDER:
        b = bounds[name]
        spec = VARIABLE_SPECS[name]
        rows.append({
            "name": name,
            "label": spec.label,
            "unit": spec.unit,
            "baseline": round(b.baseline, 4),
            "lower": round(b.lower, 4),
            "upper": round(b.upper, 4),
            "locked": b.locked,
            "weight": b.weight,
            "is_integer": spec.is_integer,
            "min_allowed": spec.min_allowed,
            "max_allowed": spec.max_allowed,
            "interpretation": spec.interpretation,
        })
    return rows


def _deserialize_bounds(
    base_inputs: Any,
    bound_overrides: list[dict[str, Any]] | None,
) -> dict[str, VariableBound]:
    defaults = build_default_bounds(base_inputs)
    if not bound_overrides:
        return defaults
    out = dict(defaults)
    for item in bound_overrides:
        name = str(item.get("name", ""))
        if name not in out:
            raise ValueError(f"Unknown decision variable: {name}")
        cur = out[name]
        out[name] = VariableBound(
            name=name,
            baseline=cur.baseline,
            lower=float(item["lower"]) if item.get("lower") is not None else cur.lower,
            upper=float(item["upper"]) if item.get("upper") is not None else cur.upper,
            locked=bool(item["locked"]) if item.get("locked") is not None else cur.locked,
            weight=float(item["weight"]) if item.get("weight") is not None else cur.weight,
        )
    return out


def get_optimizer_baseline(
    scope_level: str = "overall",
    entity_id: str | None = None,
    baseline_mode: str = "historical",
    forecast_horizon: int = 7,
    refund_scenario: str = "A",
) -> dict[str, Any]:
    ctx = _cached_ctx()
    base_in, meta = resolve_scope_baseline(
        ctx,
        scope_level=scope_level,
        entity_id=entity_id,
        baseline_mode=baseline_mode,
        forecast_horizon=forecast_horizon,
        refund_scenario=refund_scenario,
    )
    bounds = build_default_bounds(base_in)
    return sanitize_json({
        "meta": meta,
        "bounds": _serialize_bounds(bounds),
        "objectives": [
            {"id": k, **v} for k, v in OBJECTIVE_DEFINITIONS.items()
        ],
        "scopes": {
            "levels": list(VALID_SCOPES),
            "cities": sorted(ctx["cities"].keys()),
            "stores": [
                {"store_id": sid, "city": ctx["store_city_map"][sid]}
                for sid in sorted(ctx["stores"].keys())
            ],
        },
        "baseline_modes": list(VALID_BASELINE_MODES),
        "experiment_evidence": ctx["experiment_evidence"],
        "forecast_meta": ctx["forecast_meta"],
        "disclosures": [
            "Default lower/upper bounds are illustrative scenario assumptions, not verified operational constraints.",
            "Intervention weights represent management preferences, not observed implementation costs.",
            "Contribution margin excludes corporate overhead, marketing, technology, and taxes — not company-wide net profit.",
        ],
    })


def solve_optimizer_request(payload: dict[str, Any]) -> dict[str, Any]:
    ctx = _cached_ctx()
    scope_level = str(payload.get("scope_level", "overall"))
    entity_id = payload.get("entity_id") or None
    baseline_mode = str(payload.get("baseline_mode", "historical"))
    forecast_horizon = int(payload.get("forecast_horizon", 7))
    refund_scenario = str(payload.get("refund_scenario", "A"))
    objective = str(payload.get("objective", "break_even"))
    target_cm = payload.get("target_contribution_inr")
    target_val = float(target_cm) if target_cm is not None else (0.0 if objective in ("break_even", "min_intervention") else None)
    gross_margin_rate = float(payload.get("gross_margin_rate", 0.22))
    include_pareto = bool(payload.get("include_pareto", True))
    pareto_samples = min(500, max(40, int(payload.get("pareto_samples", 240))))

    if objective not in VALID_OBJECTIVES:
        raise ValueError(f"Unsupported objective: {objective}")

    base_in, meta = resolve_scope_baseline(
        ctx, scope_level, entity_id, baseline_mode, forecast_horizon, refund_scenario
    )
    bounds = _deserialize_bounds(base_in, payload.get("bounds"))

    primary = solve_optimization(
        objective=objective,
        bounds=bounds,
        refund_scenario=refund_scenario,
        target_contribution_inr=target_val,
        gross_margin_rate=gross_margin_rate,
    )
    if primary["status"] == "INVALID_INPUT":
        raise ValueError(primary["infeasibility_reason"])

    archetypes = solve_strategy_archetypes(
        bounds=bounds,
        refund_scenario=refund_scenario,
        target_contribution_inr=(target_val if target_val is not None else 0.0),
        gross_margin_rate=gross_margin_rate,
    )
    pareto = (
        compute_pareto_analysis(
            bounds=bounds,
            refund_scenario=refund_scenario,
            seed_strategies=archetypes,
            n_samples=pareto_samples,
            gross_margin_rate=gross_margin_rate,
        )
        if include_pareto
        else None
    )

    stress_best = None
    if primary.get("best_solution"):
        stress_best = evaluate_stress_suite(
            strategy_id="optimal_solution",
            strategy_label=primary["objective_label"],
            values=primary["best_solution"]["values"],
            refund_scenario=refund_scenario,
            gross_margin_rate=gross_margin_rate,
        )

    return sanitize_json({
        "meta": meta,
        "solution": primary,
        "strategies": archetypes,
        "pareto": pareto,
        "stress_test": stress_best,
        "experiment_evidence": ctx["experiment_evidence"],
        "forecast_meta": ctx["forecast_meta"],
    })


def stress_test_request(payload: dict[str, Any]) -> dict[str, Any]:
    values = payload.get("values")
    if not isinstance(values, dict):
        raise ValueError("values dict is required")
    for name in DEFAULT_VARIABLE_ORDER:
        if name not in values:
            raise ValueError(f"Missing variable in values: {name}")
        if float(values[name]) < 0.0:
            raise ValueError(f"Negative value rejected for {name}")
    if float(values["refund_rate_pct"]) > 100.0:
        raise ValueError("refund_rate_pct must be <= 100")
    if float(values["operating_store_nights"]) < 1.0:
        raise ValueError("operating_store_nights must be >= 1")

    res = evaluate_stress_suite(
        strategy_id=str(payload.get("strategy_id", "custom")),
        strategy_label=str(payload.get("strategy_label", "Custom Strategy")),
        values={k: float(v) for k, v in values.items()},
        refund_scenario=str(payload.get("refund_scenario", "A")),
        gross_margin_rate=float(payload.get("gross_margin_rate", 0.22)),
    )
    return sanitize_json(res)


def portfolio_request(payload: dict[str, Any]) -> dict[str, Any]:
    ctx = _cached_ctx()
    avoidable_pct = float(payload.get("avoidable_fixed_cost_pct", 70.0))
    transfer_pct = float(payload.get("demand_transfer_pct", 0.0))
    refund_scenario = str(payload.get("refund_scenario", "A"))
    cap_raw = payload.get("max_orders_per_store_night_capacity")
    cap = float(cap_raw) if cap_raw not in (None, "") else None
    active_ids = payload.get("active_store_ids")

    presets = run_preset_portfolios(
        panel=ctx["panel"],
        avoidable_fixed_cost_pct=avoidable_pct,
        demand_transfer_pct=transfer_pct,
        refund_scenario=refund_scenario,
        max_orders_per_store_night_capacity=cap,
    )
    custom = None
    if active_ids is not None:
        custom = evaluate_portfolio(
            panel=ctx["panel"],
            active_store_ids=list(active_ids),
            avoidable_fixed_cost_pct=avoidable_pct,
            demand_transfer_pct=transfer_pct,
            refund_scenario=refund_scenario,
            max_orders_per_store_night_capacity=cap,
            config_name=str(payload.get("config_name", "Selected Custom Configuration")),
        )
    return sanitize_json({"presets": presets, "custom": custom})


def compare_strategies_request(payload: dict[str, Any]) -> dict[str, Any]:
    strategies = payload.get("strategies", [])
    if not isinstance(strategies, list) or not strategies:
        raise ValueError("At least one strategy is required for comparison")
    refund_scenario = str(payload.get("refund_scenario", "A"))
    out = []
    for s in strategies[:6]:
        vals = s.get("values") or {}
        st = evaluate_stress_suite(
            strategy_id=str(s.get("strategy_id", "custom")),
            strategy_label=str(s.get("label", "Custom")),
            values={k: float(v) for k, v in vals.items()},
            refund_scenario=refund_scenario,
        )
        out.append({
            "strategy_id": st["strategy_id"],
            "label": st["label"],
            "classification": st["classification"],
            "scenarios_viable_count": st["scenarios_viable_count"],
            "scenarios_total": st["scenarios_total"],
            "worst_case_cm_inr": st["worst_case_cm_inr"],
            "base_cm_after_store": st["results"][0]["cm_after_store"],
            "values": {k: round(float(v), 4) for k, v in vals.items()},
        })
    return sanitize_json({"comparisons": out})


def build_export_csv(payload: dict[str, Any]) -> str:
    rows = payload.get("strategies", [])
    if not isinstance(rows, list) or not rows:
        raise ValueError("No strategies provided for export")
    flat = []
    for r in rows:
        vals = r.get("values") or {}
        flat.append({
            "strategy_id": r.get("strategy_id", ""),
            "label": r.get("label", ""),
            "status": r.get("status", ""),
            "feasible": r.get("feasible", ""),
            "cm_after_store_inr": r.get("cm_after_store", ""),
            "cm_per_order_inr": r.get("cm_per_order", ""),
            "intervention_pct_rms": r.get("intervention_pct_rms", ""),
            "downside_refund_exposure_inr": r.get("downside_refund_exposure_inr", ""),
            "orders_per_store_night": vals.get("orders_per_store_night", ""),
            "avg_basket_gmv": vals.get("avg_basket_gmv", ""),
            "avg_delivery_fee": vals.get("avg_delivery_fee", ""),
            "avg_discount_per_order": vals.get("avg_discount_per_order", ""),
            "rider_cost_per_order": vals.get("rider_cost_per_order", ""),
            "fixed_cost_per_store_night": vals.get("fixed_cost_per_store_night", ""),
            "operating_store_nights": vals.get("operating_store_nights", ""),
            "refund_rate_pct": vals.get("refund_rate_pct", ""),
        })
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(flat[0].keys()))
    writer.writeheader()
    writer.writerows(flat)
    return buf.getvalue()

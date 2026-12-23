"""Validated structured ECharts specifications built strictly from tool outputs.

Never emits executable JavaScript. Always attaches units, scope, period, scenario,
evidence_ids, and underlying table_data for CSV export.
"""

from __future__ import annotations

from typing import Any

from src.research.schemas import ChartSpec


def validate_chart_spec(spec: ChartSpec) -> ChartSpec:
    """Validate structural integrity of a ChartSpec before returning to UI."""
    if not spec.series:
        raise ValueError(f"ChartSpec '{spec.chart_id}' has empty series.")
    if not spec.unit:
        raise ValueError(f"ChartSpec '{spec.chart_id}' missing unit.")
    return spec


def city_cm_bar_chart(
    cities: list[dict[str, Any]],
    *,
    period: str,
    scenario: str,
    evidence_ids: list[str],
) -> ChartSpec:
    ordered = sorted(cities, key=lambda c: float(c.get("cm_after", 0.0)))
    return validate_chart_spec(ChartSpec(
        chart_id="chart_city_cm",
        chart_type="bar_h",
        title="City Night Contribution After Fixed Costs",
        subtitle="Distinguishes per-order deficit from absolute contribution deficit",
        unit="INR",
        scope="All 4 Markets (Night-Enabled Stores)",
        period=period,
        scenario=f"Scenario {scenario}",
        x_label="Post-Fixed CM (INR)",
        y_label="City",
        categories=[str(c["city"]) for c in ordered],
        series=[
            {
                "name": "Post-Fixed CM (INR)",
                "data": [round(float(c["cm_after"]), 2) for c in ordered],
                "color_by_sign": True,
            }
        ],
        table_data=[
            {
                "city": c["city"],
                "orders": c.get("orders"),
                "orders_per_store_night": round(float(c.get("orders_per_store_night", 0.0)), 2),
                "cm_after_inr": round(float(c["cm_after"]), 2),
                "cm_per_order_inr": round(float(c["cm_per_order"]), 2) if c.get("cm_per_order") is not None else None,
            }
            for c in ordered
        ],
        evidence_ids=evidence_ids,
    ))


def night_waterfall_chart(
    waterfall_steps: list[dict[str, Any]],
    *,
    scope_label: str,
    period: str,
    scenario: str,
    evidence_ids: list[str],
) -> ChartSpec:
    return validate_chart_spec(ChartSpec(
        chart_id="chart_night_waterfall",
        chart_type="waterfall",
        title="Night Contribution Waterfall (Revenue to Post-Fixed CM)",
        subtitle="Excludes corporate overhead, marketing, technology, and taxes",
        unit="INR",
        scope=scope_label,
        period=period,
        scenario=f"Scenario {scenario}",
        y_label="INR",
        categories=[str(s["label"]) for s in waterfall_steps],
        series=[
            {
                "name": "Waterfall",
                "steps": waterfall_steps,
            }
        ],
        table_data=[{"step": s["label"], "value_inr": round(float(s["value"]), 2), "type": s["type"]} for s in waterfall_steps],
        evidence_ids=evidence_ids,
    ))


def strategy_intervention_chart(
    strategies: list[dict[str, Any]],
    *,
    scenario: str,
    evidence_ids: list[str],
) -> ChartSpec:
    return validate_chart_spec(ChartSpec(
        chart_id="chart_strategy_compare",
        chart_type="bar_h",
        title="Strategy Archetypes — Normalized Intervention (RMS %)",
        subtitle="Management preference weights, NOT observed implementation costs or probabilities",
        unit="%",
        scope="All 4 Markets (16 Night-Enabled Stores)",
        period="2026-09-28 to 2026-11-22 IST",
        scenario=f"Scenario {scenario}",
        x_label="Weighted Intervention (RMS %)",
        categories=[str(s["label"]) for s in strategies],
        series=[
            {
                "name": "Intervention RMS (%)",
                "data": [round(float(s.get("intervention_pct_rms") or 0.0), 2) for s in strategies],
                "statuses": [str(s["status"]) for s in strategies],
            }
        ],
        table_data=[
            {
                "strategy": s["label"],
                "status": s["status"],
                "intervention_pct_rms": s.get("intervention_pct_rms"),
                "cm_after_inr": s.get("cm_after_store"),
                "downside_exposure_inr": s.get("downside_refund_exposure_inr"),
            }
            for s in strategies
        ],
        evidence_ids=evidence_ids,
    ))


def portfolio_comparison_chart(
    presets: list[dict[str, Any]],
    *,
    scenario: str,
    evidence_ids: list[str],
) -> ChartSpec:
    return validate_chart_spec(ChartSpec(
        chart_id="chart_portfolio_compare",
        chart_type="bar_v",
        title="Store Portfolio Configurations — Conditional Post-Fixed CM",
        subtitle="70% avoidable fixed cost, 0% demand transfer (illustrative assumptions)",
        unit="INR",
        scope="Night-Enabled Store Portfolio",
        period="2026-09-28 to 2026-11-22 IST",
        scenario=f"Scenario {scenario}",
        y_label="Conditional CM (INR)",
        categories=[str(p["config_name"]).split(" (")[0] for p in presets],
        series=[
            {
                "name": "Portfolio CM (INR)",
                "data": [round(float(p["portfolio_cm_after_inr"]), 2) for p in presets],
                "color_by_sign": True,
            }
        ],
        table_data=[
            {
                "configuration": p["config_name"],
                "active_stores": p["active_stores_count"],
                "cities_covered": f"{p['cities_covered']}/{p['cities_total']}",
                "order_coverage_pct": p["order_coverage_pct"],
                "avoided_fixed_inr": p["avoided_fixed_cost_inr"],
                "portfolio_cm_after_inr": p["portfolio_cm_after_inr"],
                "delta_vs_all16_inr": p["delta_cm_vs_all16_inr"],
            }
            for p in presets
        ],
        evidence_ids=evidence_ids,
    ))


def forecast_series_chart(
    demand: dict[str, Any],
    *,
    scenario: str,
    evidence_ids: list[str],
) -> ChartSpec:
    hist = demand.get("historical", [])[-28:]
    fc = demand.get("forecast", [])
    labels = [str(r["night_date"]) for r in hist] + [str(r["night_date"]) for r in fc]
    obs = [float(r["orders"]) for r in hist] + [None for _ in fc]
    pts = [None for _ in hist] + [float(r["y_pred"]) for r in fc]
    be = demand.get("be_orders_total_per_night")
    ref_lines = (
        [{"y": round(float(be), 1), "label": f"Break-Even ({be:.0f}/night)"}]
        if be is not None
        else []
    )
    return validate_chart_spec(ChartSpec(
        chart_id="chart_forecast_demand",
        chart_type="line",
        title=f"Historical vs. Projected Night Demand ({demand.get('city', 'All 4 Markets')})",
        subtitle=f"Historical-origin forecast from {demand.get('origin_date', '2026-11-22')} IST (not live feed)",
        unit="orders/night",
        scope=str(demand.get("city", "All 4 Markets")),
        period=f"Origin {demand.get('origin_date', '2026-11-22')} IST (+{demand.get('horizon_days', 7)}d)",
        scenario=f"Scenario {scenario}",
        y_label="Orders / night",
        categories=labels,
        series=[
            {"name": "Observed Orders", "data": obs, "color": "#101C2C"},
            {"name": "Forecast Point", "data": pts, "color": "#287D78", "dashed": True},
        ],
        reference_lines=ref_lines,
        table_data=[
            {
                "night_date": r["night_date"],
                "y_pred": r["y_pred"],
                "lo_80": r["lo_80"],
                "hi_80": r["hi_80"],
            }
            for r in fc
        ],
        evidence_ids=evidence_ids,
    ))


def refund_scenario_bar_chart(
    rows: list[dict[str, Any]],
    *,
    scope_label: str,
    evidence_ids: list[str],
) -> ChartSpec:
    return validate_chart_spec(ChartSpec(
        chart_id="chart_refund_scenarios",
        chart_type="bar_v",
        title="Refund Accounting Sensitivity — Post-Fixed CM (A / B / C)",
        subtitle="Ordering A >= B >= C; Scenario A does not guarantee B or C viability",
        unit="INR",
        scope=scope_label,
        period="2026-09-28 to 2026-11-22 IST",
        scenario="Scenarios A / B / C",
        y_label="Post-Fixed CM (INR)",
        categories=[str(r["scenario"]) for r in rows],
        series=[
            {
                "name": "Post-Fixed CM (INR)",
                "data": [round(float(r["total_cm_after_store"]), 2) for r in rows],
                "color_by_sign": True,
            }
        ],
        table_data=[
            {
                "scenario": r["scenario"],
                "net_revenue_inr": round(float(r["net_revenue"]), 2),
                "total_cm_after_inr": round(float(r["total_cm_after_store"]), 2),
                "cm_per_order_inr": round(float(r["cm_per_order_after_store"]), 2),
            }
            for r in rows
        ],
        evidence_ids=evidence_ids,
    ))


def hourly_cm_line_chart(
    hourly: list[dict[str, Any]],
    *,
    scope_label: str,
    scenario: str,
    evidence_ids: list[str],
) -> ChartSpec:
    return validate_chart_spec(ChartSpec(
        chart_id="chart_hourly_cm",
        chart_type="bar_v",
        title="Contribution Margin per Order by IST Hour (0–23)",
        subtitle="Night window: 00:00 inclusive to 04:00 exclusive IST",
        unit="INR/order",
        scope=scope_label,
        period="2026-09-28 to 2026-11-22 IST",
        scenario=f"Scenario {scenario}",
        x_label="IST Hour",
        y_label="CM / Order (INR)",
        categories=[f"{int(h['order_hour']):02d}:00" for h in hourly],
        series=[
            {
                "name": "CM / Order (INR)",
                "data": [round(float(h.get("cm_per_order") or 0.0), 2) for h in hourly],
                "color_by_sign": True,
            }
        ],
        table_data=[
            {
                "hour_ist": int(h["order_hour"]),
                "band": h["day_night_band"],
                "orders": h["orders"],
                "rider_cost_per_order": h["rider_cost_per_order"],
                "cm_per_order_inr": round(float(h.get("cm_per_order") or 0.0), 2),
            }
            for h in hourly
        ],
        evidence_ids=evidence_ids,
    ))

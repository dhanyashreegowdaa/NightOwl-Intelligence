"""City & store-level conditional action registers plus portfolio sensitivity sweeps.

All recommendations require HUMAN MANAGEMENT APPROVAL — this module never issues
automatic store-closure or expansion directives.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.decision_intelligence.financial_drivers import compute_city_store_diagnostics
from src.optimization.portfolio import evaluate_portfolio, run_preset_portfolios


def _city_action_label(row: dict[str, Any]) -> tuple[str, str]:
    cm_po = row["cm_per_order_inr"] or 0.0
    dens = row["density_per_sn"]
    be = row["be_orders_continuous"]
    gap = (be - dens) if be is not None else 999.0
    if row["cm_after_inr"] >= 0:
        return "MAINTAIN_AND_PILOT_GROWTH", "City is contribution-positive in this scenario; protect unit economics and test controlled density lifts."
    if cm_po >= -10.0 and gap <= 5.0:
        return "PILOT_PRICING_AND_DENSITY", "Near break-even per order; prioritize controlled pricing/MOV pilot and rider batching before footprint cuts."
    if cm_po >= -20.0:
        return "RESTRUCTURE_ECONOMICS", "Moderate per-order deficit; combine fee/MOV tests, rider efficiency, and store-level cost audit."
    return "DIAGNOSTIC_AND_SELECTIVE_REVIEW", "Severe per-order deficit; audit fixed-cost avoidability, catchment overlap, and night operating hours pending human approval."


def _store_action_label(row: dict[str, Any]) -> tuple[str, str]:
    cm = row["cm_after_inr"]
    cm_po = row["cm_per_order_inr"] or 0.0
    var_po = row["var_cm_per_order_inr"]
    if cm > 0:
        return "ANCHOR_RETAIN_AND_BENCHMARK", "Contribution-positive store; document operational practices as benchmark for peer hubs."
    if var_po > 0 and cm_po >= -10.0:
        return "OPTIMIZE_AND_PILOT", "Close to break-even; test MOV/fee pilot and batching efficiency."
    if var_po > 0 and cm_po >= -35.0:
        return "FIX_COST_AND_DENSITY_REVIEW", "Covers variable cost but under-absorbs ₹2,300/night fixed cost; review night staffing & density."
    return "CANDIDATE_FOR_HUMAN_REVIEW", "Deep post-fixed deficit; evaluate fixed-cost avoidability and same-city transfer before any pause decision."


def build_market_and_store_actions(
    panel: pd.DataFrame,
    refund_scenario: str = "A",
    avoidable_fixed_cost_pct: float = 70.0,
    demand_transfer_pct: float = 0.0,
) -> dict[str, Any]:
    """Build rule-based city/store action registers plus portfolio sensitivity grid."""
    diag = compute_city_store_diagnostics(panel, refund_scenario=refund_scenario)

    city_actions: list[dict[str, Any]] = []
    for r in diag["cities"]:
        tag, rationale = _city_action_label(r)
        city_actions.append({
            **r,
            "recommended_action": tag,
            "rationale": rationale,
            "approval_required": True,
        })

    store_actions: list[dict[str, Any]] = []
    for s in diag["stores"]:
        tag, rationale = _store_action_label(s)
        store_actions.append({
            **s,
            "recommended_action": tag,
            "rationale": rationale,
            "approval_required": True,
        })

    # Reused Phase 8B portfolio presets at active assumptions
    presets = run_preset_portfolios(
        panel=panel,
        avoidable_fixed_cost_pct=avoidable_fixed_cost_pct,
        demand_transfer_pct=demand_transfer_pct,
        refund_scenario=refund_scenario,
    )

    # Sensitivity sweep over avoidable fixed-cost % × same-city demand transfer %
    all_ids = sorted(panel["store_id"].unique().tolist())
    ben_ids = sorted(panel[panel["city"] == "Bengaluru"]["store_id"].unique().tolist())
    mum_ids = sorted(panel[panel["city"] == "Mumbai"]["store_id"].unique().tolist())
    gur_ids = sorted(panel[panel["city"] == "Gurugram"]["store_id"].unique().tolist())
    hyd_ids = sorted(panel[panel["city"] == "Hyderabad"]["store_id"].unique().tolist())

    sweep_configs = [
        ("Selective 10 Hubs (4 Cities)", ben_ids + mum_ids + gur_ids[:1] + hyd_ids[:1]),
        ("Core Metro 8 (Ben+Mum)", ben_ids + mum_ids),
        ("Bengaluru 4 Only", ben_ids),
    ]
    sweep_rows: list[dict[str, Any]] = []
    for av in (50.0, 70.0, 100.0):
        for tr in (0.0, 20.0, 40.0):
            for cname, sids in sweep_configs:
                ev = evaluate_portfolio(
                    panel=panel,
                    active_store_ids=sids,
                    avoidable_fixed_cost_pct=av,
                    demand_transfer_pct=tr,
                    refund_scenario=refund_scenario,
                    config_name=cname,
                )
                sweep_rows.append({
                    "config_name": cname,
                    "active_stores": ev["active_stores_count"],
                    "cities_covered": ev["cities_covered"],
                    "avoidable_fixed_cost_pct": av,
                    "demand_transfer_pct": tr,
                    "portfolio_cm_after_inr": ev["portfolio_cm_after_inr"],
                    "delta_cm_vs_all16_inr": ev["delta_cm_vs_all16_inr"],
                    "order_coverage_pct": ev["order_coverage_pct"],
                })

    return {
        "refund_scenario": refund_scenario,
        "avoidable_fixed_cost_pct": avoidable_fixed_cost_pct,
        "demand_transfer_pct": demand_transfer_pct,
        "worst_city_by_total_loss": diag["worst_city_by_total_loss"],
        "worst_city_by_cm_per_order": diag["worst_city_by_cm_per_order"],
        "profitable_stores_count": diag["profitable_stores_count"],
        "total_stores_count": diag["total_stores_count"],
        "city_actions": city_actions,
        "store_actions": store_actions,
        "portfolio_presets": presets,
        "portfolio_sensitivity_sweep": sweep_rows,
        "governance_note": (
            "All city and store classifications are diagnostic decision support — NOT automated closure or expansion "
            "orders. Store-level lease terms, avoidability, and catchment overlap require human management verification."
        ),
    }

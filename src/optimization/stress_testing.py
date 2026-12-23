"""Deterministic robustness & stress testing across refund, demand, basket, and cost shocks."""

from __future__ import annotations

from typing import Any

from src.dashboard.simulator import compute_scenario
from src.optimization.objectives import vector_to_inputs


def _apply_stress_spec(
    values: dict[str, float],
    spec: dict[str, Any],
    base_refund_scenario: str,
) -> tuple[dict[str, float], str]:
    mod = dict(values)
    mod["orders_per_store_night"] = max(0.0, mod["orders_per_store_night"] * spec.get("orders_mult", 1.0))
    mod["avg_basket_gmv"] = max(0.0, mod["avg_basket_gmv"] * spec.get("basket_mult", 1.0))
    mod["rider_cost_per_order"] = max(0.0, mod["rider_cost_per_order"] * spec.get("rider_mult", 1.0))
    mod["fixed_cost_per_store_night"] = max(0.0, mod["fixed_cost_per_store_night"] * spec.get("fixed_mult", 1.0))
    scen = spec.get("refund_scenario", base_refund_scenario)
    return mod, str(scen)


STRESS_SUITE: list[dict[str, Any]] = [
    {"id": "base_case", "label": "Base Case (Selected Scenario)", "core": True},
    {"id": "refund_a", "label": "Refund Scenario A (0% reversal)", "refund_scenario": "A", "core": False},
    {"id": "refund_b", "label": "Refund Scenario B (22% reversal)", "refund_scenario": "B", "core": True},
    {"id": "refund_c", "label": "Refund Scenario C (100% stress)", "refund_scenario": "C", "core": False},
    {"id": "demand_down_15", "label": "Demand Downside (−15% orders/sn)", "orders_mult": 0.85, "core": True},
    {"id": "demand_down_25", "label": "Severe Demand Shock (−25% orders/sn)", "orders_mult": 0.75, "core": False},
    {"id": "rider_up_15", "label": "Rider Cost Pressure (+15%)", "rider_mult": 1.15, "core": True},
    {"id": "basket_down_10", "label": "Basket Compression (−10%)", "basket_mult": 0.90, "core": True},
    {"id": "fixed_up_15", "label": "Fixed-Cost Inflation (+15%)", "fixed_mult": 1.15, "core": True},
    {
        "id": "combined_downside",
        "label": "Combined Downside (−10% vol, +10% rider, −5% basket, Scen B)",
        "orders_mult": 0.90,
        "rider_mult": 1.10,
        "basket_mult": 0.95,
        "refund_scenario": "B",
        "core": True,
    },
]


def evaluate_stress_suite(
    strategy_id: str,
    strategy_label: str,
    values: dict[str, float],
    refund_scenario: str = "A",
    gross_margin_rate: float = 0.22,
) -> dict[str, Any]:
    """Run deterministic stress suite on a candidate strategy.

    IMPORTANT: Scenario survival counts are descriptive stress results, NOT
    statistical probabilities of profitability.
    """
    rows: list[dict[str, Any]] = []
    base_cm = 0.0
    core_pass = True

    for spec in STRESS_SUITE:
        mod_vals, scen = _apply_stress_spec(values, spec, refund_scenario)
        fin = compute_scenario(vector_to_inputs(mod_vals, scen, gross_margin_rate))
        cm = float(fin["cm_after_store"])
        viable = bool(cm >= -0.05)  # INR 0.05 tolerance aligns with solver CONSTR_TOL
        if spec["id"] == "base_case":
            base_cm = cm
        if spec["core"] and not viable:
            core_pass = False
        cm_disp = 0.0 if abs(cm) < 0.005 else round(cm, 2)
        cmo = fin["cm_after_per_order"]
        cmo_disp = (0.0 if abs(cmo) < 0.005 else round(float(cmo), 2)) if cmo is not None else None
        rows.append({
            "stress_id": spec["id"],
            "label": spec["label"],
            "is_core": bool(spec["core"]),
            "refund_scenario": scen,
            "orders_total": round(float(fin["total_orders"]), 1),
            "cm_after_store": cm_disp,
            "cm_per_order": cmo_disp,
            "viable": viable,
        })

    n_viable = sum(1 for r in rows if r["viable"])
    if base_cm < -0.05:
        classification = "INFEASIBLE"
    elif core_pass:
        classification = "STRESS_TESTED_FEASIBLE"
    else:
        classification = "BASE_CASE_FEASIBLE"

    worst = min(rows, key=lambda r: r["cm_after_store"])
    return {
        "strategy_id": strategy_id,
        "label": strategy_label,
        "classification": classification,
        "scenarios_viable_count": n_viable,
        "scenarios_total": len(rows),
        "worst_case_label": worst["label"],
        "worst_case_cm_inr": worst["cm_after_store"],
        "disclaimer": (
            "Stress survival counts (e.g., X/10 viable) reflect deterministic assumption shocks — "
            "they are NOT statistical probabilities."
        ),
        "results": rows,
    }

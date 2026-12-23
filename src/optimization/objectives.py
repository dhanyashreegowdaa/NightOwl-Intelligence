"""Mathematical objectives & normalized intervention metrics (reusing simulator.compute_scenario)."""

from __future__ import annotations

import math
from typing import Any

from src.dashboard.simulator import SimulatorInputs, compute_scenario
from src.optimization.constraints import DEFAULT_VARIABLE_ORDER, VARIABLE_SPECS, VariableBound


OBJECTIVE_DEFINITIONS: dict[str, dict[str, str]] = {
    "break_even": {
        "label": "Achieve Break-Even (Min Intervention)",
        "math_formula": "min I(x; x0, w)  s.t.  CM_after(x) >= 0,  l <= x <= u,  N_sn in Z+",
        "description": "Find the smallest weighted normalized change from baseline achieving zero or positive post-fixed contribution.",
    },
    "max_contribution": {
        "label": "Maximize Conditional Contribution",
        "math_formula": "max CM_after(x)  s.t.  l <= x <= u,  N_sn in Z+",
        "description": "Maximize conditional post-fixed contribution within user-defined bounds (upper-bound stress/upside ceiling).",
    },
    "min_loss": {
        "label": "Minimize Operating Losses",
        "math_formula": "min max(0, -CM_after(x))  [ties broken by max CM_after(x)]  s.t.  l <= x <= u,  N_sn in Z+",
        "description": "Minimize night operating deficit within bounds; continues maximizing surplus when break-even is feasible.",
    },
    "min_intervention": {
        "label": "Minimum Operational Intervention",
        "math_formula": "min sqrt(sum_j w_j ((x_j - x0_j)/s_j)^2 / sum_j w_j)  s.t.  CM_after(x) >= 0",
        "description": "Weighted RMS normalized distance from baseline; weights reflect management preferences, not observed implementation costs.",
    },
    "target_contribution": {
        "label": "Achieve Target Contribution",
        "math_formula": "min I(x; x0, w)  s.t.  CM_after(x) >= T_target,  l <= x <= u,  N_sn in Z+",
        "description": "Find the smallest normalized change needed to reach a user-specified post-fixed contribution target (INR).",
    },
}


def vector_to_inputs(
    values: dict[str, float],
    refund_scenario: str = "A",
    gross_margin_rate: float = 0.22,
) -> SimulatorInputs:
    """Convert decision-variable dict to validated SimulatorInputs."""
    sn = max(1, int(round(values["operating_store_nights"])))
    return SimulatorInputs(
        orders_per_store_night=max(0.0, float(values["orders_per_store_night"])),
        avg_basket_gmv=max(0.0, float(values["avg_basket_gmv"])),
        avg_delivery_fee=max(0.0, float(values["avg_delivery_fee"])),
        avg_discount_per_order=max(0.0, float(values["avg_discount_per_order"])),
        rider_cost_per_order=max(0.0, float(values["rider_cost_per_order"])),
        packaging_cost_per_order=max(0.0, float(values["packaging_cost_per_order"])),
        fixed_cost_per_store_night=max(0.0, float(values["fixed_cost_per_store_night"])),
        operating_store_nights=sn,
        refund_rate_pct=min(100.0, max(0.0, float(values["refund_rate_pct"]))),
        refund_scenario=refund_scenario,
        gross_margin_rate=gross_margin_rate,
    )


def inputs_to_vector(inp: SimulatorInputs) -> dict[str, float]:
    return {
        "orders_per_store_night": float(inp.orders_per_store_night),
        "avg_basket_gmv": float(inp.avg_basket_gmv),
        "avg_delivery_fee": float(inp.avg_delivery_fee),
        "avg_discount_per_order": float(inp.avg_discount_per_order),
        "rider_cost_per_order": float(inp.rider_cost_per_order),
        "packaging_cost_per_order": float(inp.packaging_cost_per_order),
        "fixed_cost_per_store_night": float(inp.fixed_cost_per_store_night),
        "operating_store_nights": float(int(inp.operating_store_nights)),
        "refund_rate_pct": float(inp.refund_rate_pct),
    }


def compute_intervention_metrics(
    values: dict[str, float],
    bounds: dict[str, VariableBound],
) -> dict[str, Any]:
    """Compute weighted normalized RMS operational intervention score and per-lever deltas.

    Note: Intervention weights represent management preferences, NOT observed
    financial implementation costs.
    """
    num = 0.0
    den = 0.0
    changes: dict[str, dict[str, Any]] = {}

    for name in DEFAULT_VARIABLE_ORDER:
        b = bounds[name]
        spec = VARIABLE_SPECS[name]
        x = float(values[name])
        x0 = float(b.baseline)
        delta = x - x0
        pct = (100.0 * delta / x0) if abs(x0) > 1e-9 else None
        scale = max(abs(x0), spec.scale_floor)
        norm_delta = delta / scale

        if not b.locked and b.weight > 0.0:
            num += b.weight * (norm_delta ** 2)
            den += b.weight

        changes[name] = {
            "label": spec.label,
            "unit": spec.unit,
            "baseline": round(x0, 4),
            "value": round(x, 4),
            "abs_change": round(delta, 4),
            "pct_change": round(pct, 2) if pct is not None else None,
            "normalized_change": round(norm_delta, 4),
            "locked": b.locked,
            "weight": b.weight,
        }

    score = math.sqrt(num / den) if den > 0.0 else 0.0
    return {
        "intervention_score": score,
        "intervention_pct_rms": score * 100.0,
        "changes": changes,
    }


def evaluate_candidate(
    values: dict[str, float],
    bounds: dict[str, VariableBound],
    refund_scenario: str = "A",
    gross_margin_rate: float = 0.22,
) -> dict[str, Any]:
    """Evaluate a decision-variable candidate across official engine + intervention score."""
    inp = vector_to_inputs(values, refund_scenario=refund_scenario, gross_margin_rate=gross_margin_rate)
    fin = compute_scenario(inp)
    inter = compute_intervention_metrics(values, bounds)

    # Also compute Scenarios A/B/C for downside exposure visibility (zero duplicated math)
    fin_a = fin if refund_scenario == "A" else compute_scenario(vector_to_inputs(values, "A", gross_margin_rate))
    fin_b = fin if refund_scenario == "B" else compute_scenario(vector_to_inputs(values, "B", gross_margin_rate))
    fin_c = fin if refund_scenario == "C" else compute_scenario(vector_to_inputs(values, "C", gross_margin_rate))
    downside_exposure = max(0.0, float(fin_a["cm_after_store"]) - float(fin_c["cm_after_store"]))

    return {
        "values": {k: float(v) for k, v in values.items()},
        "financials": fin,
        "scenarios": {
            "A": float(fin_a["cm_after_store"]),
            "B": float(fin_b["cm_after_store"]),
            "C": float(fin_c["cm_after_store"]),
        },
        "downside_refund_exposure_inr": downside_exposure,
        "intervention_score": inter["intervention_score"],
        "intervention_pct_rms": inter["intervention_pct_rms"],
        "changes": inter["changes"],
    }

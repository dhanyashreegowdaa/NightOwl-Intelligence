"""Exact financial contribution attribution between two scenarios.

Provides TWO distinct, transparent methods (NOT ML SHAP):
  1. Exact Shapley-value coalition decomposition over 6 operational levers (2^6 = 64
     coalitions evaluated via `compute_scenario`) — completely order-independent and
     mathematically guaranteed to sum exactly to ΔCM_after.
  2. Sequential waterfall bridge — easy to read operationally, with explicit disclosure
     that cross-terms (volume × basket, volume × cost) make sequential bridges order-dependent.
"""

from __future__ import annotations

import math
from typing import Any

from src.dashboard.simulator import SimulatorInputs, compute_scenario


ATTRIBUTION_LEVERS: tuple[tuple[str, str], ...] = (
    ("orders_per_store_night", "Order Density"),
    ("avg_basket_gmv", "Average Basket GMV"),
    ("avg_delivery_fee", "Delivery Fee"),
    ("avg_discount_per_order", "Discount per Order"),
    ("rider_cost_per_order", "Rider Cost / Order"),
    ("fixed_cost_per_store_night", "Fixed Cost / Store-Night"),
)


def _eval_cm(base: SimulatorInputs, target: SimulatorInputs, mask: int) -> float:
    kwargs = dict(base.__dict__)
    for idx, (key, _) in enumerate(ATTRIBUTION_LEVERS):
        if mask & (1 << idx):
            kwargs[key] = getattr(target, key)
    # Sync store-nights / packaging / refund if changed in target
    kwargs["operating_store_nights"] = target.operating_store_nights
    kwargs["packaging_cost_per_order"] = target.packaging_cost_per_order
    kwargs["refund_rate_pct"] = target.refund_rate_pct
    kwargs["refund_scenario"] = target.refund_scenario
    return float(compute_scenario(SimulatorInputs(**kwargs))["cm_after_store"])


def exact_shapley_financial_bridge(
    baseline: SimulatorInputs,
    target: SimulatorInputs,
) -> dict[str, Any]:
    """Compute exact Shapley-value attribution of ΔCM_after across 6 financial levers.

    Because revenue and cost contain bilinear volume × price/cost interactions, exact
    Shapley attribution assigns interaction effects symmetrically with zero ordering bias.
    """
    n = len(ATTRIBUTION_LEVERS)
    base_cm = float(compute_scenario(baseline)["cm_after_store"])
    target_cm = float(compute_scenario(target)["cm_after_store"])
    total_delta = target_cm - base_cm

    # Cache all 2^n coalitions evaluated with target's fixed structural params
    # First measure any residual from structural fields (store-nights, refund, packaging)
    base_with_target_struct = SimulatorInputs(
        **{
            **baseline.__dict__,
            "operating_store_nights": target.operating_store_nights,
            "packaging_cost_per_order": target.packaging_cost_per_order,
            "refund_rate_pct": target.refund_rate_pct,
            "refund_scenario": target.refund_scenario,
        }
    )
    struct_delta = float(compute_scenario(base_with_target_struct)["cm_after_store"]) - base_cm

    values_cache: dict[int, float] = {}
    for mask in range(1 << n):
        values_cache[mask] = _eval_cm(baseline, target, mask)

    fact = [math.factorial(k) for k in range(n + 1)]
    components: list[dict[str, Any]] = []
    sum_phi = 0.0

    for i, (key, label) in enumerate(ATTRIBUTION_LEVERS):
        bit = 1 << i
        phi = 0.0
        for mask in range(1 << n):
            if mask & bit:
                continue
            s_size = mask.bit_count()
            weight = (fact[s_size] * fact[n - s_size - 1]) / fact[n]
            phi += weight * (values_cache[mask | bit] - values_cache[mask])
        sum_phi += phi
        components.append({
            "lever": key,
            "label": label,
            "baseline": round(float(getattr(baseline, key)), 4),
            "target": round(float(getattr(target, key)), 4),
            "contribution_inr": round(phi, 2),
            "share_of_delta_pct": round(100.0 * phi / total_delta, 2) if abs(total_delta) > 1e-6 else 0.0,
        })

    if abs(struct_delta) > 1e-6:
        components.append({
            "lever": "structural_params",
            "label": "Store-Nights / Packaging / Refund Scenario",
            "baseline": 0.0,
            "target": 0.0,
            "contribution_inr": round(struct_delta, 2),
            "share_of_delta_pct": round(100.0 * struct_delta / total_delta, 2) if abs(total_delta) > 1e-6 else 0.0,
        })

    reconciled_error = (sum_phi + struct_delta) - total_delta
    return {
        "method": "Exact Shapley-value financial decomposition (64 coalitions over compute_scenario)",
        "is_ml_shap": False,
        "disclaimer": (
            "Deterministic accounting decomposition of the financial formula — NOT machine-learning SHAP "
            "and NOT causal attribution of customer behavior."
        ),
        "baseline_cm_inr": round(base_cm, 2),
        "target_cm_inr": round(target_cm, 2),
        "total_delta_cm_inr": round(total_delta, 2),
        "reconciliation_error_inr": round(reconciled_error, 8),
        "components": components,
    }


def sequential_scenario_bridge(
    baseline: SimulatorInputs,
    target: SimulatorInputs,
) -> dict[str, Any]:
    """Readable step-by-step waterfall bridge (explicitly disclosing order dependence)."""
    current = dict(baseline.__dict__)
    prev_cm = float(compute_scenario(baseline)["cm_after_store"])
    steps: list[dict[str, Any]] = []
    for key, label in ATTRIBUTION_LEVERS:
        current[key] = getattr(target, key)
        next_cm = float(compute_scenario(SimulatorInputs(**current))["cm_after_store"])
        steps.append({
            "lever": key,
            "label": label,
            "delta_inr": round(next_cm - prev_cm, 2),
            "running_cm_inr": round(next_cm, 2),
        })
        prev_cm = next_cm
    return {
        "method": "Sequential lever-by-lever financial bridge",
        "order_dependent": True,
        "disclaimer": "Because volume multiplies basket, fees, discounts, and rider costs, sequential deltas depend on lever order. Use the exact Shapley decomposition for order-independent attribution.",
        "steps": steps,
    }

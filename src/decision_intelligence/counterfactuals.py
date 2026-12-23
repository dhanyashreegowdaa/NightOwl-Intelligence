"""Counterfactual break-even & experiment-constrained fee-restoration analysis.

Every calculation reuses `compute_scenario` and the Phase 8B solver.
Retention scenarios (100% / 95% / 90% / 80%) are ILLUSTRATIVE assumptions,
NOT empirical elasticity estimates or statistical probabilities.
"""

from __future__ import annotations

from typing import Any

from src.dashboard.simulator import REFUND_FACTORS, SimulatorInputs, compute_scenario
from src.optimization.constraints import VariableBound, build_default_bounds
from src.optimization.solver import solve_optimization


def compute_single_lever_counterfactuals(
    base_inputs: SimulatorInputs,
    target_cm: float = 0.0,
) -> list[dict[str, Any]]:
    """Closed-form single-lever requirement to reach target_cm (exact via cost formula)."""
    rf = REFUND_FACTORS[base_inputs.refund_scenario]
    base_fin = compute_scenario(base_inputs)
    orders_sn = float(base_inputs.orders_per_store_night)
    sn = int(base_inputs.operating_store_nights)
    total_orders = orders_sn * sn
    fixed_total = float(base_inputs.fixed_cost_per_store_night) * sn
    var_cm_po = float(base_fin["cm_before_per_order"])
    gap_inr = target_cm - float(base_fin["cm_after_store"])
    req_cm_before_total = target_cm + fixed_total

    rows: list[dict[str, Any]] = []

    def _add(lever: str, label: str, unit: str, base_v: float, req_v: float | None, feasible_note: str, assumption: str) -> None:
        if req_v is not None and req_v >= 0.0:
            delta = req_v - base_v
            pct = (100.0 * delta / base_v) if abs(base_v) > 1e-9 else None
            # Verify via compute_scenario
            check_in = SimulatorInputs(**{**base_inputs.__dict__, lever: req_v})
            check_cm = float(compute_scenario(check_in)["cm_after_store"])
            status = "COMPUTED"
        else:
            delta = None
            pct = None
            check_cm = None
            status = "UNATTAINABLE_OR_NEGATIVE"
        rows.append({
            "lever": lever,
            "label": label,
            "unit": unit,
            "baseline_value": round(base_v, 4),
            "required_value": round(req_v, 4) if (req_v is not None and req_v >= 0.0) else None,
            "abs_change": round(delta, 4) if delta is not None else None,
            "pct_change": round(pct, 2) if pct is not None else None,
            "verified_cm_after_inr": round(check_cm, 2) if check_cm is not None else None,
            "status": status,
            "feasibility_note": feasible_note,
            "assumption_disclosure": assumption,
        })

    # 1. Orders per store-night
    req_ord_sn = (req_cm_before_total / (sn * var_cm_po)) if (sn > 0 and var_cm_po > 0) else None
    _add(
        "orders_per_store_night",
        "Order Density Alone",
        "orders/sn",
        orders_sn,
        req_ord_sn,
        "Requires substantial organic demand lift if pricing & costs stay unchanged.",
        "Holds basket, fee, discount, rider cost, and fixed cost constant.",
    )

    # 2. Average basket GMV
    eff_margin = base_inputs.gross_margin_rate - rf * (base_inputs.refund_rate_pct / 100.0)
    req_basket = (base_inputs.avg_basket_gmv + (gap_inr / (total_orders * eff_margin))) if (total_orders > 0 and eff_margin > 0) else None
    _add(
        "avg_basket_gmv",
        "Average Basket GMV Alone",
        "INR/order",
        base_inputs.avg_basket_gmv,
        req_basket,
        "Tests minimum order value / bundling lever without losing order count.",
        "Assumes zero order-count drop when basket rises (unverified).",
    )

    # 3. Delivery fee
    req_fee = (base_inputs.avg_delivery_fee + gap_inr / total_orders) if total_orders > 0 else None
    _add(
        "avg_delivery_fee",
        "Delivery Fee Alone",
        "INR/order",
        base_inputs.avg_delivery_fee,
        req_fee,
        "Illustrative fee restoration; actual retention response is NOT observed above ₹25.",
        "Assumes 100% demand retention (unrealistic upper bound — see retention grid below).",
    )

    # 4. Rider cost per order
    req_rider = (base_inputs.rider_cost_per_order - gap_inr / total_orders) if total_orders > 0 else None
    _add(
        "rider_cost_per_order",
        "Rider Cost Alone",
        "INR/order",
        base_inputs.rider_cost_per_order,
        req_rider,
        "Requires batching / dispatch efficiency without hurting night SLA.",
        "Assumes rider SLA and delivery times remain unchanged.",
    )

    # 5. Fixed cost per store-night
    req_fixed = (base_inputs.fixed_cost_per_store_night - gap_inr / sn) if sn > 0 else None
    _add(
        "fixed_cost_per_store_night",
        "Fixed Store Cost Alone",
        "INR/sn",
        base_inputs.fixed_cost_per_store_night,
        req_fixed,
        "Tests dark-store night cost rationalization; contractual avoidability unverified.",
        "Assumes zero service degradation or capacity loss.",
    )

    return rows


def compute_locked_volume_counterfactual(
    base_inputs: SimulatorInputs,
    target_cm: float = 0.0,
) -> dict[str, Any]:
    """Solve multi-lever break-even strictly holding order volume flat (no growth assumed)."""
    bounds = build_default_bounds(base_inputs)
    locked_bounds = {
        n: VariableBound(
            name=b.name,
            baseline=b.baseline,
            lower=b.lower,
            upper=b.upper,
            locked=(b.locked or n == "orders_per_store_night"),
            weight=b.weight,
        )
        for n, b in bounds.items()
    }
    res = solve_optimization(
        objective="target_contribution",
        bounds=locked_bounds,
        refund_scenario=base_inputs.refund_scenario,
        target_contribution_inr=target_cm,
        gross_margin_rate=base_inputs.gross_margin_rate,
    )
    sol = res.get("best_solution")
    return {
        "status": res["status"],
        "volume_locked_at_orders_per_sn": round(float(base_inputs.orders_per_store_night), 4),
        "target_cm_inr": target_cm,
        "cm_after_store_inr": round(float(sol["financials"]["cm_after_store"]), 2) if sol else None,
        "intervention_pct_rms": round(float(sol["intervention_pct_rms"]), 2) if sol else None,
        "values": {k: round(float(v), 4) for k, v in sol["values"].items()} if sol else None,
        "changes": sol["changes"] if sol else None,
        "infeasibility_reason": res.get("infeasibility_reason"),
        "optimality_note": res.get("optimality_note"),
    }


def compute_fee_retention_grid(
    base_inputs: SimulatorInputs,
    fee_levels: list[float] | None = None,
    retention_pcts: list[float] | None = None,
) -> dict[str, Any]:
    """Illustrative sensitivity grid of delivery-fee restoration × assumed demand retention.

    IMPORTANT: Experiment tested ₹0 free delivery vs control (~₹23 avg baseline fee in
    control vs ~₹0 in free delivery). It did NOT isolate exact price elasticity across
    arbitrary fee hikes; retention % values are illustrative stress assumptions only.
    """
    fees = fee_levels if fee_levels is not None else [11.58, 15.0, 20.0, 25.0, 30.0]
    rets = retention_pcts if retention_pcts is not None else [100.0, 95.0, 90.0, 80.0]
    base_cm = float(compute_scenario(base_inputs)["cm_after_store"])
    rows: list[dict[str, Any]] = []
    for fee in fees:
        for ret in rets:
            mod = SimulatorInputs(
                **{
                    **base_inputs.__dict__,
                    "avg_delivery_fee": float(fee),
                    "orders_per_store_night": base_inputs.orders_per_store_night * (float(ret) / 100.0),
                }
            )
            fin = compute_scenario(mod)
            cm = float(fin["cm_after_store"])
            rows.append({
                "delivery_fee_inr": round(float(fee), 2),
                "retention_pct": round(float(ret), 1),
                "orders_total": round(float(fin["total_orders"]), 1),
                "orders_per_store_night": round(float(mod.orders_per_store_night), 2),
                "cm_after_store_inr": round(cm, 2),
                "delta_vs_baseline_inr": round(cm - base_cm, 2),
                "is_profitable": bool(cm >= -0.05),
            })
    return {
        "rows": rows,
        "fee_levels": fees,
        "retention_pcts": rets,
        "disclaimer": (
            "Retention percentages (100% / 95% / 90% / 80%) are ILLUSTRATIVE management stress assumptions — "
            "NOT empirical price elasticities or probabilities. Validate via a controlled pricing experiment before rollout."
        ),
    }

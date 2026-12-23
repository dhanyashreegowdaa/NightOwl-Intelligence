"""Pure deterministic Profitability Simulator & Break-Even Engine (Phase 6).

Reproduces Phase 3 official baseline economics within floating-point rounding
tolerance and evaluates what-if scenarios without any causal demand claims.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


REFUND_FACTORS: dict[str, float] = {
    "A": 0.0,   # Official pre-refund baseline (cost_sheet.json)
    "B": 0.22,  # Simplified goods-margin reversal assumption (-22% of refund GMV)
    "C": 1.0,   # Full refund-loss stress test (-100% of refund GMV)
}


@dataclass(frozen=True)
class SimulatorInputs:
    """User-adjustable deterministic profitability assumptions."""

    orders_per_store_night: float
    avg_basket_gmv: float
    avg_delivery_fee: float
    avg_discount_per_order: float
    rider_cost_per_order: float
    packaging_cost_per_order: float
    fixed_cost_per_store_night: float
    operating_store_nights: int
    refund_rate_pct: float = 0.0        # Refunded GMV as % of Gross GMV
    refund_scenario: str = "A"          # 'A', 'B', or 'C'
    gross_margin_rate: float = 0.22


def compute_scenario(inputs: SimulatorInputs) -> dict[str, Any]:
    """Calculate deterministic profitability & break-even metrics for one scenario."""
    if inputs.refund_scenario not in REFUND_FACTORS:
        raise ValueError(f"Unsupported refund scenario: {inputs.refund_scenario}")

    refund_factor = REFUND_FACTORS[inputs.refund_scenario]
    total_orders = float(inputs.orders_per_store_night) * int(inputs.operating_store_nights)
    gross_gmv = total_orders * float(inputs.avg_basket_gmv)
    refund_gmv = gross_gmv * (float(inputs.refund_rate_pct) / 100.0)
    total_discounts = total_orders * float(inputs.avg_discount_per_order)
    total_delivery_fees = total_orders * float(inputs.avg_delivery_fee)

    net_revenue_pre_refund = inputs.gross_margin_rate * (gross_gmv - total_discounts) + total_delivery_fees
    refund_deduction = refund_factor * refund_gmv
    net_revenue = net_revenue_pre_refund - refund_deduction

    rider_costs = total_orders * float(inputs.rider_cost_per_order)
    packaging_costs = total_orders * float(inputs.packaging_cost_per_order)
    variable_costs = rider_costs + packaging_costs
    fixed_costs = float(inputs.fixed_cost_per_store_night) * int(inputs.operating_store_nights)

    cm_before_store = net_revenue - variable_costs
    cm_after_store = cm_before_store - fixed_costs

    if total_orders > 0:
        cm_before_per_order = cm_before_store / total_orders
        cm_after_per_order = cm_after_store / total_orders
    else:
        cm_before_per_order = (
            inputs.gross_margin_rate * (inputs.avg_basket_gmv - inputs.avg_discount_per_order)
            + inputs.avg_delivery_fee
            - refund_factor * inputs.avg_basket_gmv * (inputs.refund_rate_pct / 100.0)
            - (inputs.rider_cost_per_order + inputs.packaging_cost_per_order)
        )
        cm_after_per_order = None

    cm_pct_net_rev = (cm_after_store / net_revenue * 100.0) if net_revenue != 0.0 else None

    # Break-even orders per store-night (continuous vs rounded operational target)
    if cm_before_per_order > 0.0:
        be_orders_continuous = inputs.fixed_cost_per_store_night / cm_before_per_order
        be_orders_rounded = int(math.ceil(be_orders_continuous))
        be_status = "ATTAINABLE"
    else:
        be_orders_continuous = None
        be_orders_rounded = None
        be_status = "UNATTAINABLE_NON_POSITIVE_CONTRIBUTION"

    # Effective margin rate on Gross GMV accounting for selected refund scenario
    effective_margin_rate = inputs.gross_margin_rate - refund_factor * (inputs.refund_rate_pct / 100.0)
    if inputs.orders_per_store_night > 0.0 and effective_margin_rate > 0.0:
        fixed_per_order = inputs.fixed_cost_per_store_night / inputs.orders_per_store_night
        var_per_order = inputs.rider_cost_per_order + inputs.packaging_cost_per_order
        req_basket_gmv = (
            fixed_per_order
            + var_per_order
            - inputs.avg_delivery_fee
            + inputs.gross_margin_rate * inputs.avg_discount_per_order
        ) / effective_margin_rate
    else:
        req_basket_gmv = None

    return {
        "total_orders": total_orders,
        "gross_gmv": gross_gmv,
        "refund_gmv": refund_gmv,
        "net_gmv": gross_gmv - refund_gmv,
        "discounts": total_discounts,
        "delivery_fees": total_delivery_fees,
        "net_revenue_pre_refund": net_revenue_pre_refund,
        "refund_deduction": refund_deduction,
        "net_revenue": net_revenue,
        "rider_costs": rider_costs,
        "packaging_costs": packaging_costs,
        "variable_costs": variable_costs,
        "fixed_costs": fixed_costs,
        "cm_before_store": cm_before_store,
        "cm_after_store": cm_after_store,
        "cm_before_per_order": cm_before_per_order,
        "cm_after_per_order": cm_after_per_order,
        "cm_pct_net_rev": cm_pct_net_rev,
        "break_even_orders_continuous": be_orders_continuous,
        "break_even_orders_rounded": be_orders_rounded,
        "break_even_status": be_status,
        "required_basket_gmv": req_basket_gmv,
        "is_profitable": bool(cm_after_store > 0.0),
    }


def build_sensitivity_heatmap_df(
    inputs: SimulatorInputs,
    orders_range: list[float],
    basket_range: list[float],
) -> pd.DataFrame:
    """Build 2D matrix of contribution margin after fixed costs (INR) for volume x basket."""
    rows: list[dict[str, float]] = []
    for o_val in orders_range:
        row: dict[str, float] = {"orders_per_store_night": float(o_val)}
        for b_val in basket_range:
            sim_in = SimulatorInputs(
                orders_per_store_night=float(o_val),
                avg_basket_gmv=float(b_val),
                avg_delivery_fee=inputs.avg_delivery_fee,
                avg_discount_per_order=inputs.avg_discount_per_order,
                rider_cost_per_order=inputs.rider_cost_per_order,
                packaging_cost_per_order=inputs.packaging_cost_per_order,
                fixed_cost_per_store_night=inputs.fixed_cost_per_store_night,
                operating_store_nights=inputs.operating_store_nights,
                refund_rate_pct=inputs.refund_rate_pct,
                refund_scenario=inputs.refund_scenario,
                gross_margin_rate=inputs.gross_margin_rate,
            )
            res = compute_scenario(sim_in)
            row[f"₹{b_val:.0f}"] = float(res["cm_after_store"])
        rows.append(row)
    return pd.DataFrame(rows).set_index("orders_per_store_night")


def build_presets(baseline: SimulatorInputs) -> dict[str, SimulatorInputs]:
    """Return clearly labeled static scenario presets (NOT causal forecasts)."""
    return {
        "Baseline (Actual Night — Scenario A)": baseline,
        "Density Boost (+45% Orders, Static)": SimulatorInputs(
            **{**baseline.__dict__, "orders_per_store_night": round(baseline.orders_per_store_night * 1.45, 2)}
        ),
        "Fee + Basket Test (₹20 Fee, ₹550 Basket)": SimulatorInputs(
            **{**baseline.__dict__, "avg_delivery_fee": 20.0, "avg_basket_gmv": 550.0}
        ),
        "Lean Night Ops (₹1,800 Store Cost, ₹50 Rider)": SimulatorInputs(
            **{**baseline.__dict__, "fixed_cost_per_store_night": 1800.0, "rider_cost_per_order": 50.0}
        ),
        "Stress Test (Scenario C Full Refund)": SimulatorInputs(
            **{**baseline.__dict__, "refund_scenario": "C"}
        ),
    }


def make_grid(center: float, step: float, count_each_side: int = 3, min_val: float = 1.0) -> list[float]:
    """Create a clean sorted axis grid centered near baseline."""
    vals = [round(max(min_val, center + i * step), 0) for i in range(-count_each_side, count_each_side + 1)]
    return sorted(set(vals))

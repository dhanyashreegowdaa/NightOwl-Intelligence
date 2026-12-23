"""Unit tests for Phase 6 Profitability Simulator & Indian currency formatters."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from src.dashboard.data import load_simulator_baseline_inputs
from src.dashboard.formatting import format_inr, format_inr_compact, format_p_value, status_badge_text
from src.dashboard.simulator import (
    SimulatorInputs,
    build_presets,
    build_sensitivity_heatmap_df,
    compute_scenario,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT_DIR / "reports"


def test_indian_currency_and_p_value_formatting() -> None:
    assert format_inr(1234567.89) == "₹12,34,567.89"
    assert format_inr(-21.52) == "-₹21.52"
    assert format_inr(48.71, show_sign=True) == "+₹48.71"
    assert format_inr_compact(32123771.74) == "₹3.21 Cr"
    assert format_inr_compact(-631513.43, show_sign=True) == "-₹6.32 L"
    assert format_inr_compact(475.08) == "₹475.08"
    assert format_p_value(0.0) == "< 1e-300"
    assert format_p_value(1.66e-10) == "1.66e-10"
    assert format_p_value(0.3389) == "0.3389"
    assert status_badge_text(10.0)[0] == "Profitable (+)"
    assert status_badge_text(-10.0)[0] == "Loss (−)"


def test_simulator_reproduces_exact_phase3_baseline() -> None:
    ue_sum = json.loads((REPORTS_DIR / "unit_economics_summary.json").read_text(encoding="utf-8"))
    p3_night = next(r for r in ue_sum["post_launch_day_vs_night"] if r["day_night_band"] == "night")

    base_in = load_simulator_baseline_inputs()
    res = compute_scenario(base_in)

    assert res["total_orders"] == pytest.approx(p3_night["delivered_orders"], abs=1e-6)
    assert res["gross_gmv"] == pytest.approx(p3_night["gross_gmv"], abs=0.05)
    assert res["net_revenue"] == pytest.approx(p3_night["net_revenue_a"], abs=0.05)
    assert res["variable_costs"] == pytest.approx(p3_night["variable_costs"], abs=0.05)
    assert res["fixed_costs"] == pytest.approx(p3_night["allocated_store_costs"], abs=0.05)
    assert res["cm_before_store"] == pytest.approx(p3_night["cm_before_store_a"], abs=0.05)
    assert res["cm_after_store"] == pytest.approx(p3_night["cm_after_store_a"], abs=0.05)
    assert res["break_even_orders_continuous"] == pytest.approx(47.218592, rel=1e-4)
    assert res["break_even_orders_rounded"] == 48

    # Also verify Scenarios B and C reproduce Phase 3 totals
    res_b = compute_scenario(SimulatorInputs(**{**base_in.__dict__, "refund_scenario": "B"}))
    res_c = compute_scenario(SimulatorInputs(**{**base_in.__dict__, "refund_scenario": "C"}))
    assert res_b["cm_after_store"] == pytest.approx(p3_night["cm_after_store_b"], abs=0.05)
    assert res_c["cm_after_store"] == pytest.approx(p3_night["cm_after_store_c"], abs=0.05)


def test_negative_and_zero_variable_contribution_unattainable() -> None:
    inp_neg = SimulatorInputs(
        orders_per_store_night=30.0,
        avg_basket_gmv=200.0,
        avg_delivery_fee=0.0,
        avg_discount_per_order=20.0,
        rider_cost_per_order=58.0,
        packaging_cost_per_order=7.0,
        fixed_cost_per_store_night=2300.0,
        operating_store_nights=10,
        refund_rate_pct=0.0,
        refund_scenario="A",
    )
    res_neg = compute_scenario(inp_neg)
    assert res_neg["cm_before_per_order"] < 0
    assert res_neg["break_even_orders_continuous"] is None
    assert res_neg["break_even_orders_rounded"] is None
    assert res_neg["break_even_status"] == "UNATTAINABLE_NON_POSITIVE_CONTRIBUTION"


def test_zero_order_store_nights_keep_fixed_costs() -> None:
    inp_zero = SimulatorInputs(
        orders_per_store_night=0.0,
        avg_basket_gmv=475.0,
        avg_delivery_fee=15.0,
        avg_discount_per_order=0.0,
        rider_cost_per_order=58.0,
        packaging_cost_per_order=7.0,
        fixed_cost_per_store_night=2300.0,
        operating_store_nights=16,
    )
    res = compute_scenario(inp_zero)
    assert res["total_orders"] == 0.0
    assert res["fixed_costs"] == 16 * 2300.0
    assert res["cm_after_store"] == -16 * 2300.0
    assert res["cm_after_per_order"] is None
    assert res["cm_pct_net_rev"] is None


def test_sensitivity_heatmap_and_presets() -> None:
    base_in = load_simulator_baseline_inputs()
    presets = build_presets(base_in)
    assert len(presets) >= 4
    hm = build_sensitivity_heatmap_df(base_in, [20.0, 40.0, 60.0], [400.0, 500.0, 600.0])
    assert hm.shape == (3, 3)
    # Higher orders and higher basket should strictly increase CM when variable CM > 0
    assert hm.iloc[2, 2] > hm.iloc[0, 0]

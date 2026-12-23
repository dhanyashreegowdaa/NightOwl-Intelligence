"""Page 5 — Interactive Profitability & Break-Even Simulator."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from src.dashboard.data import SCENARIO_LABELS, load_simulator_baseline_inputs
from src.dashboard.formatting import format_count, format_inr, format_inr_compact, format_pct
from src.dashboard.simulator import (
    SimulatorInputs,
    build_presets,
    build_sensitivity_heatmap_df,
    compute_scenario,
    make_grid,
)
from src.dashboard.theme import (
    ACCENT_NEG,
    ACCENT_NIGHT,
    ACCENT_POS,
    ACCENT_WARN,
    apply_plotly_theme,
    inject_theme_css,
    render_callout,
    render_kpi_card,
    render_page_header,
    render_section,
)


st.set_page_config(page_title="Profitability Simulator — NightOwl", page_icon="🎛️", layout="wide")
inject_theme_css()

baseline = load_simulator_baseline_inputs()
base_res = compute_scenario(baseline)
presets = build_presets(baseline)

render_page_header(
    "Profitability Simulator",
    "Deterministic Night-Delivery Scenario Calculator & 2D Sensitivity Heatmap",
    scope_text="Baseline defaults reproduce exact Phase 3 post-launch night totals (29,343 orders, 896 store-nights, Scenario A). Static assumptions — NOT causal forecasts.",
)

# Initialize session state cleanly for presets & reset
STATE_KEYS = {
    "sim_orders": baseline.orders_per_store_night,
    "sim_basket": baseline.avg_basket_gmv,
    "sim_fee": baseline.avg_delivery_fee,
    "sim_discount": baseline.avg_discount_per_order,
    "sim_rider": baseline.rider_cost_per_order,
    "sim_pkg": baseline.packaging_cost_per_order,
    "sim_fixed": baseline.fixed_cost_per_store_night,
    "sim_sn": baseline.operating_store_nights,
    "sim_refund_rate": baseline.refund_rate_pct,
    "sim_scenario": baseline.refund_scenario,
}
for k, v in STATE_KEYS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def _apply_inputs(inp: SimulatorInputs) -> None:
    st.session_state["sim_orders"] = float(inp.orders_per_store_night)
    st.session_state["sim_basket"] = float(inp.avg_basket_gmv)
    st.session_state["sim_fee"] = float(inp.avg_delivery_fee)
    st.session_state["sim_discount"] = float(inp.avg_discount_per_order)
    st.session_state["sim_rider"] = float(inp.rider_cost_per_order)
    st.session_state["sim_pkg"] = float(inp.packaging_cost_per_order)
    st.session_state["sim_fixed"] = float(inp.fixed_cost_per_store_night)
    st.session_state["sim_sn"] = int(inp.operating_store_nights)
    st.session_state["sim_refund_rate"] = float(inp.refund_rate_pct)
    st.session_state["sim_scenario"] = str(inp.refund_scenario)


with st.sidebar:
    st.markdown("### 🦉 Scenario Controls")
    preset_choice = st.selectbox("Load scenario preset", options=list(presets.keys()), index=0)
    b1, b2 = st.columns(2)
    if b1.button("Apply Preset", width="stretch"):
        _apply_inputs(presets[preset_choice])
        st.rerun()
    if b2.button("Reset Baseline", width="stretch"):
        _apply_inputs(baseline)
        st.rerun()
    st.divider()
    st.caption("Inputs represent static what-if assumptions. Fee or basket changes do NOT model customer demand elasticity.")

# Input controls panel
render_section("Assumptions (Static What-If Levers)")
col1, col2, col3 = st.columns(3)
with col1:
    o_sn = st.number_input("Orders per store-night", min_value=0.0, max_value=300.0, step=1.0, key="sim_orders", format="%.4f")
    basket = st.number_input("Avg basket GMV (INR)", min_value=50.0, max_value=2500.0, step=10.0, key="sim_basket", format="%.2f")
    fee = st.number_input("Avg delivery fee (INR)", min_value=0.0, max_value=100.0, step=1.0, key="sim_fee", format="%.2f")
with col2:
    disc = st.number_input("Avg discount / order (INR)", min_value=0.0, max_value=250.0, step=1.0, key="sim_discount", format="%.2f")
    rider = st.number_input("Rider cost / order (INR)", min_value=0.0, max_value=200.0, step=1.0, key="sim_rider", format="%.2f")
    pkg = st.number_input("Packaging cost / order (INR)", min_value=0.0, max_value=50.0, step=0.5, key="sim_pkg", format="%.2f")
with col3:
    fixed = st.number_input("Fixed cost / store-night (INR)", min_value=0.0, max_value=10000.0, step=100.0, key="sim_fixed", format="%.2f")
    sn = st.number_input("Operating store-nights", min_value=1, max_value=5000, step=16, key="sim_sn")
    scen = st.selectbox("Refund scenario", options=["A", "B", "C"], format_func=lambda k: SCENARIO_LABELS[k], key="sim_scenario")
    ref_rate = st.number_input("Refund rate (% of Gross GMV)", min_value=0.0, max_value=50.0, step=0.1, key="sim_refund_rate", format="%.4f")

cur_in = SimulatorInputs(
    orders_per_store_night=o_sn,
    avg_basket_gmv=basket,
    avg_delivery_fee=fee,
    avg_discount_per_order=disc,
    rider_cost_per_order=rider,
    packaging_cost_per_order=pkg,
    fixed_cost_per_store_night=fixed,
    operating_store_nights=int(sn),
    refund_rate_pct=ref_rate,
    refund_scenario=scen,
    gross_margin_rate=baseline.gross_margin_rate,
)
res = compute_scenario(cur_in)
delta_cm = res["cm_after_store"] - base_res["cm_after_store"]

# Non-positive variable contribution warning!
if res["break_even_status"] != "ATTAINABLE":
    render_callout(
        f"Variable contribution per order is non-positive ({format_inr(res['cm_before_per_order'], show_sign=True)}). "
        "No finite volume-based break-even exists under these assumptions — raising order volume would INCREASE total losses!",
        tone="red",
        title="Volume Break-Even Unattainable",
    )

# KPI outputs
render_section("Projected Scenario Economics")
k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    render_kpi_card("Projected Orders", format_count(res["total_orders"]), f"Gross GMV {format_inr_compact(res['gross_gmv'])}", "blue")
with k2:
    render_kpi_card(f"Net Revenue ({scen})", format_inr_compact(res["net_revenue"]), f"Refund ded: {format_inr_compact(res['refund_deduction'])}", "purple")
with k3:
    render_kpi_card("CM Before Fixed", format_inr_compact(res["cm_before_store"], show_sign=True), f"{format_inr(res['cm_before_per_order'], show_sign=True)} / order", "green" if res["cm_before_store"] > 0 else "red")
with k4:
    render_kpi_card("CM After Fixed", format_inr_compact(res["cm_after_store"], show_sign=True), f"Δ vs base: {format_inr_compact(delta_cm, show_sign=True)}", "green" if res["cm_after_store"] > 0 else "red")
with k5:
    be_val = (
        f"{res['break_even_orders_continuous']:.2f} / {res['break_even_orders_rounded']}"
        if res["break_even_orders_continuous"] is not None
        else "Unattainable"
    )
    req_b = format_inr(res["required_basket_gmv"]) if res["required_basket_gmv"] is not None else "N/A"
    render_kpi_card("BE Orders (Cont. / Target)", be_val, f"Req. basket GMV: {req_b}", "amber")

# Waterfall + 2D Sensitivity Heatmap
c1, c2 = st.columns([1, 1.35])
with c1:
    fig_wf = go.Figure(
        go.Waterfall(
            x=["Net Rev", "Variable", "Pre-Store CM", "Fixed Store", "Post-Store CM"],
            measure=["absolute", "relative", "total", "relative", "total"],
            y=[res["net_revenue"], -res["variable_costs"], res["cm_before_store"], -res["fixed_costs"], res["cm_after_store"]],
            text=[format_inr_compact(v, show_sign=i in (1, 3)) for i, v in enumerate([res["net_revenue"], -res["variable_costs"], res["cm_before_store"], -res["fixed_costs"], res["cm_after_store"]])],
            textposition="outside",
            increasing={"marker": {"color": ACCENT_POS}},
            decreasing={"marker": {"color": ACCENT_NEG}},
            totals={"marker": {"color": ACCENT_NIGHT}},
        )
    )
    apply_plotly_theme(fig_wf, f"Simulated Contribution Bridge (CM % Rev: {format_pct(res['cm_pct_net_rev'])})", height=390)
    st.plotly_chart(fig_wf, width="stretch")

with c2:
    o_grid = make_grid(max(o_sn, 30.0), step=8.0, count_each_side=3, min_val=10.0)
    b_grid = make_grid(max(basket, 450.0), step=50.0, count_each_side=3, min_val=200.0)
    hm_df = build_sensitivity_heatmap_df(cur_in, o_grid, b_grid)
    fig_hm = go.Figure(
        go.Heatmap(
            z=hm_df.values,
            x=hm_df.columns.tolist(),
            y=[f"{int(y)} ord" for y in hm_df.index],
            colorscale=[[0.0, "#B91C1C"], [0.5, "#1E293B"], [1.0, "#16A34A"]],
            zmid=0.0,
            text=[[format_inr_compact(v, show_sign=True) for v in row] for row in hm_df.values],
            texttemplate="%{text}",
            textfont={"size": 10},
            colorbar={"title": "CM (INR)"},
            hovertemplate="Orders/Night: %{y}<br>Basket: %{x}<br>CM After Fixed: ₹%{z:,.0f}<extra></extra>",
        )
    )
    fig_hm.update_layout(xaxis_title="Average Basket GMV", yaxis_title="Orders / Store-Night")
    apply_plotly_theme(fig_hm, "2D Sensitivity: Volume × Basket → CM After Fixed Costs", height=390)
    st.plotly_chart(fig_hm, width="stretch")

render_callout(
    "Static assumption notice: These projections assume changing delivery fees, discounts, or basket size does NOT alter customer order demand, refund rates, or rider availability. "
    "Contribution margin excludes corporate overhead, marketing, and taxes (not company-wide net profit).",
    tone="amber",
    title="Non-Causal Scenario Disclaimer",
)

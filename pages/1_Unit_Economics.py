"""Page 1 — Unit Economics & Financial Analysis."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dashboard.data import (
    SCENARIO_LABELS,
    filter_calendar_df,
    filter_orders_df,
    load_csv_report,
    load_order_unit_economics,
    load_store_night_calendar,
    render_sidebar_filters,
    summarize_slice,
)
from src.dashboard.formatting import format_count, format_inr, format_inr_compact, format_pct
from src.dashboard.theme import (
    ACCENT_DAY,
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


st.set_page_config(page_title="Unit Economics — NightOwl", page_icon="💹", layout="wide")
inject_theme_css()

filters = render_sidebar_filters(show_band=True, show_scenario=True, show_store=True, default_post_launch=True)

ue_all = load_order_unit_economics()
cal_all = load_store_night_calendar()
orders = filter_orders_df(ue_all, filters)
cal = filter_calendar_df(cal_all, filters)

render_page_header(
    "Unit Economics",
    "Order-level Revenue, Variable Costs, Fixed Store Costs & Refund Sensitivity",
    scope_text=f"{filters.start_date} to {filters.end_date} IST · Band: {filters.day_night_band} · {SCENARIO_LABELS[filters.refund_scenario]}",
)

if orders.empty and cal.empty:
    render_callout("No records match the current filter selection.", tone="amber", title="Empty Selection")
    st.stop()

cur = summarize_slice(orders, cal, refund_scenario=filters.refund_scenario)
night_only = orders.loc[orders["is_night"]]
day_only = orders.loc[~orders["is_night"]]
n_sum = summarize_slice(night_only, cal, refund_scenario=filters.refund_scenario)
d_sum = summarize_slice(day_only, cal.iloc[0:0], refund_scenario=filters.refund_scenario)

# KPI row
k = st.columns(5)
with k[0]:
    render_kpi_card("AOV (Gross GMV)", format_inr(cur["aov_gross_gmv"]), f"{format_count(cur['orders'])} orders", "blue")
with k[1]:
    render_kpi_card(f"Net Revenue ({filters.refund_scenario})", format_inr_compact(cur["net_revenue"]), f"Disc {format_inr_compact(cur['discounts'])} · Fee {format_inr_compact(cur['delivery_fees'])}", "purple")
with k[2]:
    render_kpi_card("Variable Costs", format_inr_compact(cur["variable_costs"]), f"Rider {format_inr_compact(cur['rider_costs'])} + Pkg {format_inr_compact(cur['packaging_costs'])}", "amber")
with k[3]:
    render_kpi_card("CM Before Fixed", format_inr_compact(cur["cm_before_store"], show_sign=True), f"{format_inr(cur['cm_before_per_order'], show_sign=True)} / order", "green" if cur["cm_before_store"] > 0 else "red")
with k[4]:
    render_kpi_card("CM After Fixed", format_inr_compact(cur["cm_after_store"], show_sign=True), f"{format_inr(cur['cm_after_per_order'], show_sign=True)} / order ({format_pct(cur['cm_pct_net_rev'])})", "green" if cur["cm_after_store"] > 0 else "red")

# Day vs Night detailed financial table
render_section("Day vs. Night Financial Comparison (Selected Scope)")
comp_df = pd.DataFrame([
    {"Metric": "Delivered Orders", "Night": format_count(n_sum["orders"]), "Day": format_count(d_sum["orders"]), "Selected Total": format_count(cur["orders"])},
    {"Metric": "Gross GMV", "Night": format_inr(n_sum["gross_gmv"]), "Day": format_inr(d_sum["gross_gmv"]), "Selected Total": format_inr(cur["gross_gmv"])},
    {"Metric": "Average Order Value (Order-Weighted)", "Night": format_inr(n_sum["aov_gross_gmv"]), "Day": format_inr(d_sum["aov_gross_gmv"]), "Selected Total": format_inr(cur["aov_gross_gmv"])},
    {"Metric": "Discounts", "Night": format_inr(n_sum["discounts"]), "Day": format_inr(d_sum["discounts"]), "Selected Total": format_inr(cur["discounts"])},
    {"Metric": "Delivery Fees", "Night": format_inr(n_sum["delivery_fees"]), "Day": format_inr(d_sum["delivery_fees"]), "Selected Total": format_inr(cur["delivery_fees"])},
    {"Metric": "Linked Refunds", "Night": format_inr(n_sum["refund_amount"]), "Day": format_inr(d_sum["refund_amount"]), "Selected Total": format_inr(cur["refund_amount"])},
    {"Metric": f"Net Revenue (Scenario {filters.refund_scenario})", "Night": format_inr(n_sum["net_revenue"]), "Day": format_inr(d_sum["net_revenue"]), "Selected Total": format_inr(cur["net_revenue"])},
    {"Metric": "Rider Costs", "Night": format_inr(n_sum["rider_costs"]), "Day": format_inr(d_sum["rider_costs"]), "Selected Total": format_inr(cur["rider_costs"])},
    {"Metric": "Packaging Costs (₹7/order)", "Night": format_inr(n_sum["packaging_costs"]), "Day": format_inr(d_sum["packaging_costs"]), "Selected Total": format_inr(cur["packaging_costs"])},
    {"Metric": "CM Before Fixed Store Costs", "Night": format_inr(n_sum["cm_before_store"], show_sign=True), "Day": format_inr(d_sum["cm_before_store"], show_sign=True), "Selected Total": format_inr(cur["cm_before_store"], show_sign=True)},
    {"Metric": "Fixed Night Store Costs (Calendar)", "Night": format_inr(n_sum["fixed_store_costs"]), "Day": format_inr(0.0), "Selected Total": format_inr(cur["fixed_store_costs"])},
    {"Metric": "CM After Fixed Costs", "Night": format_inr(n_sum["cm_after_store"], show_sign=True), "Day": format_inr(d_sum["cm_after_store"], show_sign=True), "Selected Total": format_inr(cur["cm_after_store"], show_sign=True)},
    {"Metric": "CM / Order After Fixed Costs", "Night": format_inr(n_sum["cm_after_per_order"], show_sign=True), "Day": format_inr(d_sum["cm_after_per_order"], show_sign=True), "Selected Total": format_inr(cur["cm_after_per_order"], show_sign=True)},
    {"Metric": "CM % of Net Revenue", "Night": format_pct(n_sum["cm_pct_net_rev"]), "Day": format_pct(d_sum["cm_pct_net_rev"]), "Selected Total": format_pct(cur["cm_pct_net_rev"])},
])
st.dataframe(comp_df, width="stretch", hide_index=True)

# Waterfall & Hourly Contribution
c1, c2 = st.columns(2)
with c1:
    fig_wf = go.Figure(
        go.Waterfall(
            x=["Net Rev (A)", "Refund Adj.", "Rider", "Packaging", "Pre-Store CM", "Fixed Store", "Post-Store CM"],
            measure=["absolute", "relative", "relative", "relative", "total", "relative", "total"],
            y=[cur["net_revenue_a"], -cur["refund_deduction"], -cur["rider_costs"], -cur["packaging_costs"], cur["cm_before_store"], -cur["fixed_store_costs"], cur["cm_after_store"]],
            text=[format_inr_compact(v, show_sign=i in (1, 2, 3, 5)) for i, v in enumerate([cur["net_revenue_a"], -cur["refund_deduction"], -cur["rider_costs"], -cur["packaging_costs"], cur["cm_before_store"], -cur["fixed_store_costs"], cur["cm_after_store"]])],
            textposition="outside",
            increasing={"marker": {"color": ACCENT_POS}},
            decreasing={"marker": {"color": ACCENT_NEG}},
            totals={"marker": {"color": ACCENT_NIGHT}},
        )
    )
    apply_plotly_theme(fig_wf, f"Revenue-to-Contribution Waterfall (Scenario {filters.refund_scenario})", height=360)
    st.plotly_chart(fig_wf, width="stretch")

with c2:
    hr_df = load_csv_report("hourly_profitability.csv")
    col_cm = {"A": "cm_per_order_after_store_a", "B": "cm_per_order_after_store_b", "C": "cm_per_order_after_store_c"}[filters.refund_scenario]
    hr_active = hr_df.loc[hr_df["delivered_orders"] > 0]
    fig_hr = go.Figure(
        go.Bar(
            x=hr_active["order_hour"],
            y=hr_active[col_cm],
            marker_color=[ACCENT_NIGHT if b == "night" else ACCENT_DAY for b in hr_active["day_night_band"]],
            hovertemplate="Hour %{x}:00 IST<br>CM/Order: ₹%{y:.2f}<br>Orders: %{customdata:,}<extra></extra>",
            customdata=hr_active["delivered_orders"],
        )
    )
    fig_hr.add_hline(y=0, line_color="#94A3B8", line_width=1)
    fig_hr.update_layout(xaxis_title="IST Hour (Hours 4–5 have 0 orders)", yaxis_title="CM / Order (INR)", xaxis=dict(dtick=1))
    apply_plotly_theme(fig_hr, f"Post-Launch Hourly CM / Order (All Cities, Scenario {filters.refund_scenario})", height=360)
    st.plotly_chart(fig_hr, width="stretch")

# Break-even vs Actual + Refund Sensitivity
render_section("Break-Even Orders & Refund Sensitivity (Official Post-Launch Scope)")
c3, c4 = st.columns(2)
with c3:
    be_df = load_csv_report("break_even_analysis.csv")
    be_sub = be_df.loc[be_df["level_type"].isin(["OVERALL", "CITY"])].copy()
    be_sub["label"] = be_sub["entity_id"].replace("ALL_NIGHT_ENABLED", "Overall Night")
    fig_be = go.Figure()
    fig_be.add_trace(go.Bar(x=be_sub["label"], y=be_sub["avg_orders_per_store_night"], name="Actual Orders/Store-Night", marker_color=ACCENT_NIGHT))
    fig_be.add_trace(go.Bar(x=be_sub["label"], y=be_sub["break_even_orders_continuous"], name="Continuous Break-Even", marker_color=ACCENT_WARN))
    fig_be.add_trace(go.Bar(x=be_sub["label"], y=be_sub["break_even_orders_per_store_night"], name="Rounded Target (ceil)", marker_color=ACCENT_POS))
    fig_be.update_layout(barmode="group", yaxis_title="Orders per Store-Night")
    apply_plotly_theme(fig_be, "Actual vs. Break-Even Night Orders (Continuous & Rounded)", height=350)
    st.plotly_chart(fig_be, width="stretch")

with c4:
    ref_df = load_csv_report("refund_sensitivity_analysis.csv")
    ref_n = ref_df.loc[ref_df["segment"].isin(["POST_LAUNCH_NIGHT", "CITY_NIGHT_BENGALURU", "CITY_NIGHT_MUMBAI", "CITY_NIGHT_GURUGRAM", "CITY_NIGHT_HYDERABAD"])].copy()
    ref_n["seg_label"] = ref_n["segment"].replace({
        "POST_LAUNCH_NIGHT": "Overall Night",
        "CITY_NIGHT_BENGALURU": "Bengaluru",
        "CITY_NIGHT_MUMBAI": "Mumbai",
        "CITY_NIGHT_GURUGRAM": "Gurugram",
        "CITY_NIGHT_HYDERABAD": "Hyderabad",
    })
    fig_rf = go.Figure()
    for sc, lbl, col in [
        ("A_OFFICIAL_PRE_REFUND", "Scenario A (Official)", ACCENT_DAY),
        ("B_MARGIN_REVERSAL_22PCT", "Scenario B (−22% Ref)", ACCENT_WARN),
        ("C_FULL_REFUND_LOSS_100PCT", "Scenario C (−100% Ref)", ACCENT_NEG),
    ]:
        sub = ref_n.loc[ref_n["scenario"] == sc]
        fig_rf.add_trace(go.Bar(x=sub["seg_label"], y=sub["cm_per_order_after_store"], name=lbl, marker_color=col))
    fig_rf.add_hline(y=0, line_color="#94A3B8", line_width=1)
    fig_rf.update_layout(barmode="group", yaxis_title="Night CM / Order After Fixed (INR)")
    apply_plotly_theme(fig_rf, "Refund Sensitivity Across Scenarios A, B & C", height=350)
    st.plotly_chart(fig_rf, width="stretch")

render_callout(
    "On average, post-launch night orders contribute +₹48.71/order before fixed store costs, but only 86.40% of night orders individually cover their ₹65 variable cost. "
    "Contribution margin reflects direct order and store-night economics only — NOT company-wide net profit. Scenarios B and C are simplified sensitivity assumptions.",
    tone="amber",
    title="Analytical Caution",
)

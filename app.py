"""NightOwl Intelligence — Executive Overview (Streamlit Entry Point).

Run from repository root:
    .\\.venv\\Scripts\\streamlit.exe run app.py
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dashboard.data import (
    SCENARIO_LABELS,
    filter_calendar_df,
    filter_orders_df,
    load_order_unit_economics,
    load_store_night_calendar,
    render_sidebar_filters,
    summarize_slice,
)
from src.dashboard.formatting import (
    format_count,
    format_inr,
    format_inr_compact,
    format_pct,
    status_badge_text,
)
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


st.set_page_config(
    page_title="NightOwl Intelligence",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme_css()

filters = render_sidebar_filters(
    show_band=False,
    show_scenario=True,
    show_store=False,
    default_post_launch=True,
    note="Executive Overview anchors headline night/day KPIs to the selected date range, cities, and refund scenario.",
)

ue_all = load_order_unit_economics()
cal_all = load_store_night_calendar()

# Filtered city slice across FULL 16 weeks (for pre vs post launch trend chart)
city_all_df = ue_all.loc[ue_all["city"].isin(filters.cities)].copy()
# Filtered selected window slice
sel_orders = filter_orders_df(ue_all, filters)
sel_cal = filter_calendar_df(cal_all, filters)

render_page_header(
    "NightOwl Intelligence",
    "Night Delivery Profitability & Decision Intelligence",
    scope_text=(
        f"Scope: {filters.start_date} to {filters.end_date} IST  ·  "
        f"Cities: {', '.join(filters.cities)}  ·  "
        f"{SCENARIO_LABELS[filters.refund_scenario]}  ·  "
        "Metric basis: Contribution Margin (NOT company-wide net profit)"
    ),
)

if sel_orders.empty and sel_cal.empty:
    render_callout("No delivered orders or operating store-nights match the selected filters. Adjust date range or cities.", tone="amber", title="Empty Selection")
    st.stop()

# Compute official-context KPIs respecting active filters
all_16wk_delivered = int(len(city_all_df))
night_orders_df = sel_orders.loc[sel_orders["is_night"]]
day_orders_df = sel_orders.loc[~sel_orders["is_night"]]

sel_sum = summarize_slice(sel_orders, sel_cal, refund_scenario=filters.refund_scenario)
night_sum = summarize_slice(night_orders_df, sel_cal, refund_scenario=filters.refund_scenario)
day_sum = summarize_slice(day_orders_df, sel_cal.iloc[0:0], refund_scenario=filters.refund_scenario)

night_share = (night_sum["orders"] / sel_sum["orders"] * 100.0) if sel_sum["orders"] > 0 else None
cust_night_counts = night_orders_df.groupby("customer_id").size()
night_repeat_rate = (
    float((cust_night_counts >= 2).mean() * 100.0) if len(cust_night_counts) > 0 else None
)
cm_label, cm_tone = status_badge_text(night_sum["cm_after_store"])

# --- 8 KPI Cards (2 clean rows of 4) ---
r1 = st.columns(4)
with r1[0]:
    render_kpi_card(
        "Cleaned Delivered (16 Wks)",
        format_count(all_16wk_delivered),
        "Selected cities · pre + post launch",
        tone="blue",
    )
with r1[1]:
    render_kpi_card(
        "Selected-Window Orders",
        format_count(sel_sum["orders"]),
        f"{filters.start_date} → {filters.end_date}",
        tone="blue",
    )
with r1[2]:
    render_kpi_card(
        "Net GMV (After Refunds)",
        format_inr_compact(sel_sum["net_gmv"]),
        f"Gross {format_inr_compact(sel_sum['gross_gmv'])} − Ref {format_inr_compact(sel_sum['refund_amount'])}",
        tone="purple",
    )
with r1[3]:
    render_kpi_card(
        "Night Delivered Orders",
        format_count(night_sum["orders"]),
        f"00:00–03:59 IST · {format_count(night_sum['store_nights'])} store-nights",
        tone="purple",
    )

st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)

r2 = st.columns(4)
with r2[0]:
    render_kpi_card(
        "Night Order Share",
        format_pct(night_share),
        f"Day: {format_count(day_sum['orders'])} · Night: {format_count(night_sum['orders'])}",
        tone="purple",
    )
with r2[1]:
    render_kpi_card(
        f"Night CM After Fixed ({filters.refund_scenario})",
        format_inr_compact(night_sum["cm_after_store"], show_sign=True),
        f"{cm_label} · Fixed {format_inr_compact(night_sum['fixed_store_costs'])}",
        tone=cm_tone,
    )
with r2[2]:
    render_kpi_card(
        f"Night CM / Order ({filters.refund_scenario})",
        format_inr(night_sum["cm_after_per_order"], show_sign=True),
        f"Pre-store avg: {format_inr(night_sum['cm_before_per_order'], show_sign=True)}",
        tone=cm_tone,
    )
with r2[3]:
    render_kpi_card(
        "Night Repeat Rate",
        format_pct(night_repeat_rate),
        f"≥2 orders of {format_count(len(cust_night_counts))} night buyers (8-wk window)",
        tone="amber",
    )

# Dynamic management insight derived purely from data
if night_sum["orders"] > 0:
    render_callout(
        f"In the selected window ({filters.refund_scenario}), night orders earn {format_inr(night_sum['cm_before_per_order'], show_sign=True)}/order on average "
        f"before fixed dark-store costs, but after charging {format_inr(night_sum['fixed_store_costs'], 0)} across {format_count(night_sum['store_nights'])} "
        f"eligible store-nights ({format_count(night_sum['zero_order_nights'])} zero-order), night delivery delivers "
        f"{format_inr(night_sum['cm_after_store'], 0, show_sign=True)} ({format_inr(night_sum['cm_after_per_order'], show_sign=True)}/order). "
        f"Daytime orders contribute {format_inr_compact(day_sum['cm_after_store'], show_sign=True)} ({format_inr(day_sum['cm_after_per_order'], show_sign=True)}/order).",
        tone="red" if (night_sum["cm_after_store"] < 0) else "green",
        title="Executive Takeaway",
    )

# --- Row 1 Charts: Weekly Trend (full 16 wks) + Day/Night Distribution ---
render_section("Demand Trends & Launch Impact")
c1, c2 = st.columns([2, 1])

with c1:
    wk = (
        city_all_df.groupby(["week_number", "day_night_band"], as_index=False)
        .agg(orders=("order_id", "count"))
    )
    fig_wk = go.Figure()
    for band, color, name in [("day", ACCENT_DAY, "Day (04:00–23:59)"), ("night", ACCENT_NIGHT, "Night (00:00–03:59)")]:
        sub = wk.loc[wk["day_night_band"] == band].sort_values("week_number")
        fig_wk.add_trace(
            go.Bar(
                x=sub["week_number"],
                y=sub["orders"],
                name=name,
                marker_color=color,
                hovertemplate="Week %{x}<br>" + name + ": %{y:,} orders<extra></extra>",
            )
        )
    fig_wk.add_vline(
        x=8.5,
        line_dash="dash",
        line_color=ACCENT_WARN,
        annotation_text="Night Launch (28 Sep 2026, Wk 9)",
        annotation_position="top right",
        annotation_font_color=ACCENT_WARN,
    )
    fig_wk.update_layout(barmode="stack", xaxis_title="Week Number (1 = 3 Aug 2026)", yaxis_title="Delivered Orders")
    apply_plotly_theme(fig_wk, "Weekly Delivered Orders — Pre-Launch vs. Post-Launch (All 16 Weeks)", height=360)
    st.plotly_chart(fig_wk, width="stretch")

with c2:
    fig_dn = go.Figure(
        data=[
            go.Pie(
                labels=["Day (04:00–23:59)", "Night (00:00–03:59)"],
                values=[day_sum["orders"], night_sum["orders"]],
                hole=0.58,
                marker_colors=[ACCENT_DAY, ACCENT_NIGHT],
                textinfo="label+percent",
                hovertemplate="%{label}: %{value:,} orders (%{percent})<extra></extra>",
            )
        ]
    )
    apply_plotly_theme(fig_dn, "Selected-Window Order Mix", height=360)
    fig_dn.update_layout(showlegend=False)
    st.plotly_chart(fig_dn, width="stretch")

# --- Row 2 Charts: City Net GMV + City Night CM ---
render_section("City Performance Rankings")
c3, c4 = st.columns(2)

with c3:
    cgmv = (
        sel_orders.groupby("city", as_index=False)
        .agg(net_gmv=("net_gmv", "sum"), orders=("order_id", "count"))
        .sort_values("net_gmv", ascending=True)
    )
    fig_cg = go.Figure(
        go.Bar(
            x=cgmv["net_gmv"],
            y=cgmv["city"],
            orientation="h",
            marker_color=ACCENT_DAY,
            text=[format_inr_compact(v) for v in cgmv["net_gmv"]],
            textposition="outside",
            hovertemplate="%{y}<br>Net GMV: ₹%{x:,.2f}<extra></extra>",
        )
    )
    fig_cg.update_layout(xaxis_title="Net GMV (INR)", yaxis_title="")
    apply_plotly_theme(fig_cg, "Net GMV by City (Selected Window)", height=330)
    st.plotly_chart(fig_cg, width="stretch")

with c4:
    city_rows = []
    for city in sorted(set(filters.cities)):
        cn_ord = night_orders_df.loc[night_orders_df["city"] == city]
        cn_cal = sel_cal.loc[sel_cal["city"] == city]
        cs = summarize_slice(cn_ord, cn_cal, refund_scenario=filters.refund_scenario)
        city_rows.append({"city": city, "cm_after": cs["cm_after_store"], "cm_per_order": cs["cm_after_per_order"] or 0.0})
    cn_df = pd.DataFrame(city_rows).sort_values("cm_per_order", ascending=True)
    colors = [ACCENT_POS if v > 0 else ACCENT_NEG for v in cn_df["cm_per_order"]]
    fig_cc = go.Figure(
        go.Bar(
            x=cn_df["cm_per_order"],
            y=cn_df["city"],
            orientation="h",
            marker_color=colors,
            text=[format_inr(v, show_sign=True) for v in cn_df["cm_per_order"]],
            textposition="outside",
            hovertemplate="%{y}<br>Night CM/Order: ₹%{x:,.2f}<extra></extra>",
        )
    )
    fig_cc.add_vline(x=0, line_color="#94A3B8", line_width=1)
    fig_cc.update_layout(xaxis_title="Night CM per Order After Fixed Costs (INR)", yaxis_title="")
    apply_plotly_theme(fig_cc, f"City Night CM / Order (Scenario {filters.refund_scenario})", height=330)
    st.plotly_chart(fig_cc, width="stretch")

# --- Row 3 Chart: Night Financial Waterfall ---
render_section(f"Night Contribution Bridge (Scenario {filters.refund_scenario})")
wf_labels = ["Net Revenue (Pre-Ref)", "Refund Adj.", "Rider Costs", "Packaging Costs", "CM Before Fixed", "Fixed Store Costs", "Night CM After Fixed"]
wf_measures = ["absolute", "relative", "relative", "relative", "total", "relative", "total"]
wf_values = [
    night_sum["net_revenue_a"],
    -night_sum["refund_deduction"],
    -night_sum["rider_costs"],
    -night_sum["packaging_costs"],
    night_sum["cm_before_store"],
    -night_sum["fixed_store_costs"],
    night_sum["cm_after_store"],
]
fig_wf = go.Figure(
    go.Waterfall(
        orientation="v",
        measure=wf_measures,
        x=wf_labels,
        y=wf_values,
        text=[format_inr_compact(v, show_sign=(m == "relative")) for v, m in zip(wf_values, wf_measures)],
        textposition="outside",
        increasing={"marker": {"color": ACCENT_POS}},
        decreasing={"marker": {"color": ACCENT_NEG}},
        totals={"marker": {"color": ACCENT_NIGHT}},
        connector={"line": {"color": "#475569", "width": 1}},
    )
)
fig_wf.update_layout(yaxis_title="INR", xaxis_title="")
apply_plotly_theme(fig_wf, f"Night Revenue-to-Contribution Waterfall — Scenario {filters.refund_scenario} ({format_count(night_sum['orders'])} Orders, {format_count(night_sum['store_nights'])} Store-Nights)", height=380)
st.plotly_chart(fig_wf, width="stretch")

render_callout(
    "Scenario A follows the explicit formula in data/raw/cost_sheet.json: 0.22 × (Gross GMV − discount) + delivery fee. "
    "Scenarios B (−22% of refund GMV) and C (−100% of refund GMV) are sensitivity assumptions, not verified real-world accounting rules. "
    "Contribution margin excludes corporate overhead, marketing, technology, and taxes (not company-wide net profit).",
    tone="amber",
    title="Definitions & Scope Note",
)

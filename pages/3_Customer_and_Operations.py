"""Page 3 — Customer Behavior & Operations Intelligence."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dashboard.data import (
    filter_orders_df,
    load_order_unit_economics,
    render_sidebar_filters,
)
from src.dashboard.formatting import format_count, format_inr, format_pct
from src.dashboard.theme import (
    ACCENT_DAY,
    ACCENT_NEG,
    ACCENT_NIGHT,
    ACCENT_WARN,
    apply_plotly_theme,
    inject_theme_css,
    render_callout,
    render_kpi_card,
    render_page_header,
    render_section,
)


st.set_page_config(page_title="Customer & Operations — NightOwl", page_icon="⏱️", layout="wide")
inject_theme_css()

filters = render_sidebar_filters(show_band=False, show_scenario=False, show_store=True, default_post_launch=True)
orders = filter_orders_df(load_order_unit_economics(), filters)

render_page_header(
    "Customer & Operations",
    "Repeat Ordering, Delivery Speed vs. SLA Targets, Refund Metrics & Hourly Demand",
    scope_text=f"Scope: {filters.start_date} to {filters.end_date} IST · Cities: {', '.join(filters.cities)}",
)

if orders.empty:
    render_callout("No delivered orders match the selected filters.", tone="amber", title="Empty Selection")
    st.stop()

night = orders.loc[orders["is_night"]]
day = orders.loc[~orders["is_night"]]

# Customer repeat metrics (selected window night orders)
cust_freq = night.groupby("customer_id").size()
n_unique_cust = int(len(cust_freq))
n_repeat_cust = int((cust_freq >= 2).sum())
n_onetime_cust = int((cust_freq == 1).sum())
repeat_pct = (n_repeat_cust / n_unique_cust * 100.0) if n_unique_cust > 0 else None

# SLA & duration metrics (separate SLA targets: 15m night vs 10m day!)
n_ot = float(night["is_on_time"].mean() * 100.0) if len(night) else None
d_ot = float(day["is_on_time"].mean() * 100.0) if len(day) else None
n_dur = float(night["delivered_minutes"].mean()) if len(night) else None
d_dur = float(day["delivered_minutes"].mean()) if len(day) else None

# Refunded GMV % vs Refunded-Order Incidence % (two distinct metrics!)
n_ref_gmv = (float(night["refund_amount"].sum()) / float(night["gross_gmv"].sum()) * 100.0) if float(night["gross_gmv"].sum()) > 0 else None
n_ref_inc = float(night["has_refund"].mean() * 100.0) if len(night) else None
d_ref_gmv = (float(day["refund_amount"].sum()) / float(day["gross_gmv"].sum()) * 100.0) if float(day["gross_gmv"].sum()) > 0 else None
d_ref_inc = float(day["has_refund"].mean() * 100.0) if len(day) else None

k = st.columns(5)
with k[0]:
    render_kpi_card("Unique Night Customers", format_count(n_unique_cust), f"1-time: {format_count(n_onetime_cust)} · Repeat: {format_count(n_repeat_cust)}", "purple")
with k[1]:
    render_kpi_card("Night Repeat Rate", format_pct(repeat_pct), "≥2 orders within selected window", "purple")
with k[2]:
    render_kpi_card("On-Time % (N vs D)", f"{format_pct(n_ot, 1)} / {format_pct(d_ot, 1)}", "Targets differ: 15m night vs 10m day", "blue")
with k[3]:
    render_kpi_card("Avg Duration (N vs D)", f"{n_dur:.2f}m / {d_dur:.2f}m" if (n_dur and d_dur) else "N/A", "Actual delivered minutes", "amber")
with k[4]:
    render_kpi_card("Night Refund GMV %", format_pct(n_ref_gmv), f"Order incidence: {format_pct(n_ref_inc)}", "red")

render_callout(
    "Two critical interpretation notes: (1) Night repeat rate reflects repeat ordering within the observed 8-week post-launch window—it is NOT a measure of long-term retention. "
    "(2) Night on-time % (80.31% overall) is higher than daytime (66.58%) because the promised SLA target is 15 minutes at night vs. 10 minutes during the day; in actual delivery minutes, night deliveries are slower.",
    tone="amber",
    title="SLA & Repeat-Rate Caveats",
)

# Row 1: One-time vs repeat & frequency histogram
render_section("Night Customer Order Frequency")
c1, c2 = st.columns([1, 2])
with c1:
    fig_rep = go.Figure(
        go.Pie(
            labels=["Repeat (≥2 night orders)", "One-time (1 night order)"],
            values=[n_repeat_cust, n_onetime_cust],
            hole=0.55,
            marker_colors=[ACCENT_NIGHT, "#475569"],
            textinfo="label+percent",
        )
    )
    apply_plotly_theme(fig_rep, "One-Time vs. Repeat Night Customers", height=320)
    fig_rep.update_layout(showlegend=False)
    st.plotly_chart(fig_rep, width="stretch")

with c2:
    freq_bins = cust_freq.clip(upper=10).value_counts().sort_index()
    fig_fq = go.Figure(
        go.Bar(
            x=[f"{k}" if k < 10 else "10+" for k in freq_bins.index],
            y=freq_bins.values,
            marker_color=ACCENT_NIGHT,
            hovertemplate="Orders: %{x}<br>Customers: %{y:,}<extra></extra>",
        )
    )
    fig_fq.update_layout(xaxis_title="Night Delivered Orders per Customer (Selected Window)", yaxis_title="Customers")
    apply_plotly_theme(fig_fq, "Night Customer Order-Frequency Distribution (10+ Grouped)", height=320)
    st.plotly_chart(fig_fq, width="stretch")

# Row 2: SLA vs Actual Duration & Refund GMV % vs Incidence %
render_section("Operations: SLA vs. Speed & Refund Metrics")
c3, c4 = st.columns(2)
with c3:
    fig_spd = go.Figure()
    fig_spd.add_trace(go.Bar(name="Avg Promised SLA (min)", x=["Night", "Day"], y=[night["promised_minutes"].mean() if len(night) else 0, day["promised_minutes"].mean() if len(day) else 0], marker_color="#64748B"))
    fig_spd.add_trace(go.Bar(name="Avg Delivered Time (min)", x=["Night", "Day"], y=[n_dur or 0, d_dur or 0], marker_color=[ACCENT_NIGHT, ACCENT_DAY]))
    fig_spd.update_layout(barmode="group", yaxis_title="Minutes")
    apply_plotly_theme(fig_spd, "Promised SLA Target vs. Actual Delivery Duration", height=320)
    st.plotly_chart(fig_spd, width="stretch")

with c4:
    fig_rf = go.Figure()
    fig_rf.add_trace(go.Bar(name="Refunded GMV % (Value)", x=["Night", "Day"], y=[n_ref_gmv or 0, d_ref_gmv or 0], marker_color=ACCENT_NEG))
    fig_rf.add_trace(go.Bar(name="Refunded-Order Incidence % (Count)", x=["Night", "Day"], y=[n_ref_inc or 0, d_ref_inc or 0], marker_color=ACCENT_WARN))
    fig_rf.update_layout(barmode="group", yaxis_title="Percent (%)")
    apply_plotly_theme(fig_rf, "Refunded GMV % vs. Refunded-Order Incidence %", height=320)
    st.plotly_chart(fig_rf, width="stretch")

# Row 3: Hourly demand & city operational table
render_section("Hourly Demand & City Operational Breakdown")
hr = orders.groupby(["order_hour", "day_night_band"], as_index=False).agg(orders=("order_id", "count"))
fig_hr = go.Figure(
    go.Bar(
        x=hr["order_hour"], y=hr["orders"],
        marker_color=[ACCENT_NIGHT if b == "night" else ACCENT_DAY for b in hr["day_night_band"]],
        hovertemplate="Hour %{x}:00 IST<br>Orders: %{y:,}<extra></extra>",
    )
)
fig_hr.update_layout(xaxis=dict(dtick=1), xaxis_title="IST Hour of Day", yaxis_title="Delivered Orders")
apply_plotly_theme(fig_hr, "Delivered Order Volume by IST Hour", height=320)
st.plotly_chart(fig_hr, width="stretch")

city_ops = []
for city in sorted(orders["city"].unique()):
    for band, sub in [("Night", night.loc[night["city"] == city]), ("Day", day.loc[day["city"] == city])]:
        if len(sub) == 0:
            continue
        city_ops.append({
            "City": city,
            "Band": band,
            "Orders": format_count(len(sub)),
            "Avg Promised (m)": round(float(sub["promised_minutes"].mean()), 2),
            "Avg Delivered (m)": round(float(sub["delivered_minutes"].mean()), 2),
            "On-Time %": format_pct(float(sub["is_on_time"].mean() * 100.0)),
            "Refund GMV %": format_pct(float(sub["refund_amount"].sum() / sub["gross_gmv"].sum() * 100.0)),
            "Refund Incidence %": format_pct(float(sub["has_refund"].mean() * 100.0)),
        })
st.dataframe(pd.DataFrame(city_ops), width="stretch", hide_index=True)

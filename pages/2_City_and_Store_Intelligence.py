"""Page 2 — City & Store Intelligence."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dashboard.data import (
    SCENARIO_LABELS,
    filter_calendar_df,
    load_csv_report,
    load_store_night_profitability,
    render_sidebar_filters,
)
from src.dashboard.formatting import format_count, format_inr, format_inr_compact, format_pct
from src.dashboard.theme import (
    ACCENT_NEG,
    ACCENT_NIGHT,
    ACCENT_POS,
    ACCENT_WARN,
    CARD_SLATE,
    apply_plotly_theme,
    inject_theme_css,
    render_callout,
    render_kpi_card,
    render_page_header,
    render_section,
)


st.set_page_config(page_title="City & Store Intelligence — NightOwl", page_icon="🏙️", layout="wide")
inject_theme_css()

filters = render_sidebar_filters(
    show_band=False,
    show_scenario=True,
    show_store=True,
    default_post_launch=True,
    note="Shows all night-enabled stores and eligible operating store-nights (including zero-order store-nights if present).",
)

snp_all = load_store_night_profitability()
be_df = load_csv_report("break_even_analysis.csv")

# Filter store-night profitability by date, city, and store (preserves zero-order nights!)
nd = pd.to_datetime(snp_all["night_date"]).dt.date
mask = (nd >= filters.start_date) & (nd <= filters.end_date) & snp_all["city"].isin(filters.cities)
if filters.stores:
    mask &= snp_all["store_id"].isin(filters.stores)
snp = snp_all.loc[mask].copy()

cm_col = {"A": "contribution_after_store_a", "B": "contribution_after_store_b", "C": "contribution_after_store_c"}[filters.refund_scenario]
prof_col = {"A": "is_profitable_after_store_a", "B": "is_profitable_after_store_b", "C": "is_profitable_after_store_c"}[filters.refund_scenario]

render_page_header(
    "City & Store Intelligence",
    "Dark-Store Density, Fixed-Cost Absorption, Store-Night Heatmap & Drill-Downs",
    scope_text=f"Night-enabled stores (00:00–03:59 IST) · {filters.start_date} to {filters.end_date} · {SCENARIO_LABELS[filters.refund_scenario]}",
)

if snp.empty:
    render_callout("No night-enabled store-nights match the selected filters.", tone="amber", title="Empty Selection")
    st.stop()

# City rollup
city_agg = (
    snp.groupby("city", as_index=False)
    .agg(
        store_nights=("night_date", "count"),
        zero_order_nights=("has_zero_orders", "sum"),
        orders=("delivered_orders", "sum"),
        gross_gmv=("gross_gmv", "sum"),
        net_revenue_a=("net_revenue_a", "sum"),
        cm_before_a=("contribution_before_store_a", "sum"),
        fixed_cost=("fixed_store_cost", "sum"),
        cm_after=(cm_col, "sum"),
        profitable_nights=(prof_col, "sum"),
    )
)
city_agg["orders_per_sn"] = city_agg["orders"] / city_agg["store_nights"]
city_agg["cm_per_order"] = city_agg.apply(lambda r: r["cm_after"] / r["orders"] if r["orders"] > 0 else None, axis=1)
city_agg["profitable_nights_pct"] = city_agg["profitable_nights"] / city_agg["store_nights"] * 100.0

worst_per_order = city_agg.dropna(subset=["cm_per_order"]).sort_values("cm_per_order").iloc[0]
worst_total = city_agg.sort_values("cm_after").iloc[0]
best_city = city_agg.dropna(subset=["cm_per_order"]).sort_values("cm_per_order", ascending=False).iloc[0]

k = st.columns(4)
with k[0]:
    render_kpi_card("Best City (CM / Order)", best_city["city"], f"{format_inr(best_city['cm_per_order'], show_sign=True)}/order · {best_city['orders_per_sn']:.1f} ord/night", "green" if best_city["cm_per_order"] > 0 else "amber")
with k[1]:
    render_kpi_card("Worst City (CM / Order)", worst_per_order["city"], f"{format_inr(worst_per_order['cm_per_order'], show_sign=True)}/order (lowest density)", "red")
with k[2]:
    render_kpi_card("Largest Total Loss City", worst_total["city"], f"{format_inr_compact(worst_total['cm_after'], show_sign=True)} total ({format_count(worst_total['orders'])} ord)", "red")
with k[3]:
    render_kpi_card("Eligible Store-Nights", format_count(len(snp)), f"{format_count(int(snp['has_zero_orders'].sum()))} zero-order · {format_pct(snp[prof_col].mean() * 100)} profitable", "purple")

render_callout(
    "Important distinction: Hyderabad has the most negative contribution margin per night order (official Q7 answer under Scenario A: −₹52.14/order), "
    "whereas Gurugram has the slightly larger total contribution loss (−₹265,380 vs. −₹263,896) because Gurugram had more delivered night orders (5,239 vs. 5,061) at lower AOV.",
    tone="amber",
    title="Per-Order Loss vs. Total Loss",
)

# City comparison charts
c1, c2 = st.columns(2)
with c1:
    cs = city_agg.sort_values("cm_per_order", ascending=True)
    fig_cp = go.Figure(
        go.Bar(
            x=cs["cm_per_order"], y=cs["city"], orientation="h",
            marker_color=[ACCENT_POS if v > 0 else ACCENT_NEG for v in cs["cm_per_order"]],
            text=[format_inr(v, show_sign=True) for v in cs["cm_per_order"]],
            textposition="outside",
        )
    )
    fig_cp.add_vline(x=0, line_color="#94A3B8")
    fig_cp.update_layout(xaxis_title="CM / Night Order After Fixed (INR)")
    apply_plotly_theme(fig_cp, f"City Night CM / Order (Scenario {filters.refund_scenario})", height=320)
    st.plotly_chart(fig_cp, width="stretch")

with c2:
    ct = city_agg.sort_values("cm_after", ascending=True)
    fig_ct = go.Figure(
        go.Bar(
            x=ct["cm_after"], y=ct["city"], orientation="h",
            marker_color=[ACCENT_POS if v > 0 else ACCENT_NEG for v in ct["cm_after"]],
            text=[format_inr_compact(v, show_sign=True) for v in ct["cm_after"]],
            textposition="outside",
        )
    )
    fig_ct.add_vline(x=0, line_color="#94A3B8")
    fig_ct.update_layout(xaxis_title="Total Night CM After Fixed (INR)")
    apply_plotly_theme(fig_ct, f"City Total Night Contribution Loss (Scenario {filters.refund_scenario})", height=320)
    st.plotly_chart(fig_ct, width="stretch")

# Store-level profitability table
render_section("Store-Level Night Profitability & Break-Even")
store_agg = (
    snp.groupby(["store_id", "city"], as_index=False)
    .agg(
        store_nights=("night_date", "count"),
        zero_order_nights=("has_zero_orders", "sum"),
        total_orders=("delivered_orders", "sum"),
        cm_before_a=("contribution_before_store_a", "sum"),
        fixed_cost=("fixed_store_cost", "sum"),
        cm_after=(cm_col, "sum"),
        profitable_nights=(prof_col, "sum"),
    )
)
store_agg["orders_per_sn"] = store_agg["total_orders"] / store_agg["store_nights"]
store_agg["cm_per_order_after"] = store_agg.apply(lambda r: r["cm_after"] / r["total_orders"] if r["total_orders"] > 0 else None, axis=1)
store_agg["profitable_nights_pct"] = store_agg["profitable_nights"] / store_agg["store_nights"] * 100.0

be_store = be_df.loc[be_df["level_type"] == "STORE", ["entity_id", "break_even_orders_continuous", "break_even_orders_per_store_night"]].rename(columns={"entity_id": "store_id"})
store_tbl = store_agg.merge(be_store, on="store_id", how="left").sort_values("cm_per_order_after", ascending=False)

disp = pd.DataFrame({
    "Store": store_tbl["store_id"],
    "City": store_tbl["city"],
    "Store-Nights": store_tbl["store_nights"],
    "Zero-Order Nights": store_tbl["zero_order_nights"],
    "Orders": store_tbl["total_orders"].map(format_count),
    "Orders / Night": store_tbl["orders_per_sn"].round(2),
    "BE Cont. (A)": store_tbl["break_even_orders_continuous"].round(2),
    "BE Target (A)": store_tbl["break_even_orders_per_store_night"],
    "CM Before Fixed (A)": store_tbl["cm_before_a"].map(lambda x: format_inr(x, 0, True)),
    "Fixed Cost": store_tbl["fixed_cost"].map(lambda x: format_inr(x, 0)),
    f"CM After Fixed ({filters.refund_scenario})": store_tbl["cm_after"].map(lambda x: format_inr(x, 0, True)),
    "CM / Order": store_tbl["cm_per_order_after"].map(lambda x: format_inr(x, 2, True)),
    "Profitable Nights %": store_tbl["profitable_nights_pct"].map(lambda x: format_pct(x, 1)),
})
st.dataframe(disp, width="stretch", hide_index=True)

# Store-night profitability heatmap
render_section(f"Store-Night Contribution Heatmap (Scenario {filters.refund_scenario})")
piv = snp.pivot(index="store_id", columns="night_date", values=cm_col).sort_index()
fig_hm = go.Figure(
    data=go.Heatmap(
        z=piv.values,
        x=[str(c)[:10] for c in piv.columns],
        y=piv.index.tolist(),
        colorscale=[[0.0, "#B91C1C"], [0.48, "#1E293B"], [1.0, "#16A34A"]],
        zmid=0.0,
        colorbar={"title": "INR"},
        hovertemplate="Store %{y}<br>Night %{x}<br>CM After Fixed: ₹%{z:,.0f}<extra></extra>",
    )
)
fig_hm.update_layout(xaxis_title="Operating Night Date (IST)", yaxis_title="Night-Enabled Store")
apply_plotly_theme(fig_hm, f"Daily Night Contribution per Store (Green = Profitable, Red = Loss)", height=440)
st.plotly_chart(fig_hm, width="stretch")

# Interactive single-store drill-down
render_section("Store Drill-Down")
sel_store_dd = st.selectbox("Inspect individual store daily trend", options=sorted(snp["store_id"].unique().tolist()))
dd = snp.loc[snp["store_id"] == sel_store_dd].sort_values("night_date")
fig_dd = go.Figure()
fig_dd.add_trace(go.Bar(x=[str(d)[:10] for d in dd["night_date"]], y=dd[cm_col], name="CM After Fixed (INR)", marker_color=[ACCENT_POS if v > 0 else ACCENT_NEG for v in dd[cm_col]]))
fig_dd.add_hline(y=0, line_color="#94A3B8")
fig_dd.update_layout(yaxis_title="CM After Fixed (INR)", xaxis_title="Operating Night Date")
apply_plotly_theme(fig_dd, f"{sel_store_dd} ({dd['city'].iloc[0]}) — Night-by-Night Contribution ({filters.refund_scenario})", height=310)
st.plotly_chart(fig_dd, width="stretch")

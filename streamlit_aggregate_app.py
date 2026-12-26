"""NightOwl Intelligence — Aggregate-Only Streamlit Fallback.

Standalone fallback dashboard using ONLY the privacy-safe pre-aggregated snapshot
(`data/aggregate/nightowl_aggregate_snapshot.json`) plus validated summary reports.
Never loads `data/raw/`, `nightowl.duckdb`, or individual order/customer records.

Run locally:
    .\\.venv\\Scripts\\streamlit.exe run streamlit_aggregate_app.py
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from api.services import aggregate_store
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


ROOT_DIR = Path(__file__).resolve().parent
REPORTS_DIR = ROOT_DIR / "reports"

st.set_page_config(
    page_title="NightOwl Intelligence (Aggregate Fallback)",
    page_icon="O",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme_css()

snap_path = aggregate_store.resolve_snapshot_path()
if snap_path is None:
    st.error("Aggregate snapshot not found. Run `python -m src.export_aggregate_snapshot` first.")
    st.stop()

snap = aggregate_store.load_snapshot()
meta = snap["meta"]

with st.sidebar:
    st.markdown("### NightOwl Intelligence")
    st.caption("Aggregate-Only Fallback Mode (Streamlit)")
    st.divider()
    week_opts = {"All Post-Launch (Wk 9-16)": ("2026-09-28", "2026-11-22")}
    for w in meta["weeks"]:
        if w["launch_period"] == "post_launch":
            lbl = f"Wk {int(w['week_number'])} ({str(w['start_date'])[:10]} to {str(w['end_date'])[:10]})"
            week_opts[lbl] = (str(w["start_date"])[:10], str(w["end_date"])[:10])
    sel_wk_label = st.selectbox("Week Window (IST)", list(week_opts.keys()), index=0)
    s_iso, e_iso = week_opts[sel_wk_label]
    s_dt, e_dt = date.fromisoformat(s_iso), date.fromisoformat(e_iso)

    sel_cities = st.multiselect("Cities", options=meta["cities"], default=meta["cities"])
    if not sel_cities:
        sel_cities = list(meta["cities"])

    band = st.radio("Hour Band", options=["all", "night", "day"], index=0)
    exp_arm = st.selectbox(
        "Experiment Group",
        options=["all", "control", "free_delivery"],
        format_func=lambda k: {"all": "All Arms", "control": "Control (INR 25)", "free_delivery": "Free Delivery (INR 0)"}[k],
    )
    scenario = st.selectbox("Refund Scenario", options=["A", "B", "C"], index=0)
    st.divider()
    st.caption("Privacy-safe pre-aggregated snapshot only. No raw CSV, customer IDs, or nightowl.duckdb loaded.")

ov = aggregate_store.get_overview(s_dt, e_dt, sel_cities, scenario, exp_arm)
fin = aggregate_store.get_financials(s_dt, e_dt, sel_cities, None, band, scenario, exp_arm)
k = ov["kpis"]

render_page_header(
    "NightOwl Intelligence — Aggregate Fallback",
    "Verified Read-Only Competition Dashboard (Streamlit)",
    scope_text=(
        f"Scope: {s_iso} to {e_iso} IST  ·  Cities: {', '.join(sel_cities)}  ·  "
        f"Arm: {exp_arm}  ·  Scenario {scenario}  ·  Mode: aggregate_snapshot (CM != net profit)"
    ),
)

render_callout(
    "This Streamlit fallback reads strictly from the pre-aggregated snapshot "
    "(zero customer/order rows; every cell >= 10). Arbitrary custom multi-city repeat rates "
    "and single-arm store-night heatmaps are marked unavailable instead of approximated.",
    tone="amber",
    title="Aggregate-Snapshot Privacy & Mode Notice",
)

if exp_arm != "all":
    render_callout(
        "Single-arm filter active: store-nights are shared across both arms. Fixed night store costs "
        "reflect pro-rata allocated_store_cost (sums to INR 20,60,800). Density and break-even metrics "
        "are shown as unavailable (N/A).",
        tone="amber",
        title="Fixed-Cost Attribution Note",
    )

tabs = st.tabs([
    "Overview & Filters",
    "City & Hour Economics",
    "12 Business Questions",
    "Experiment Results",
    "28-Day Forecast & CFO Summary",
])

with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Delivered Orders (16 Wk)", format_count(k["delivered_orders_16wk"]), "Selected cities & arm", tone="blue")
    with c2:
        render_kpi_card("Selected Net GMV", format_inr_compact(k["post_launch_net_gmv"]), f"Orders: {format_count(k['selected_orders'])}", tone="purple")
    with c3:
        render_kpi_card(
            f"Night CM After Fixed ({scenario})",
            format_inr_compact(k["night_cm_after_store"], show_sign=True),
            f"CM/order: {format_inr(k['night_cm_per_order'], show_sign=True)}",
            tone="green" if (k["night_cm_after_store"] or 0) >= 0 else "red",
        )
    with c4:
        render_kpi_card(
            "Night Repeat Rate",
            format_pct(k["night_repeat_rate_pct"]) if k["night_repeat_rate_pct"] is not None else "N/A",
            "Precomputed exact grain only",
            tone="amber",
        )

    r2a, r2b, r2c, r2d = st.columns(4)
    with r2a:
        render_kpi_card("Night Orders", format_count(k["night_orders"]), f"Share: {format_pct(k['night_order_share_pct'])}", tone="purple")
    with r2b:
        render_kpi_card("Night AOV (Gross GMV)", format_inr(fin["night"]["aov_gross_gmv"]), "Order-weighted", tone="purple")
    with r2c:
        render_kpi_card("On-Time % (Night)", format_pct(fin["night"]["on_time_pct"]), "Different SLA targets vs day", tone="blue")
    with r2d:
        render_kpi_card(
            "Orders / Store-Night",
            f"{k['orders_per_store_night']:.2f}" if k["orders_per_store_night"] is not None else "N/A",
            f"BE: {k['break_even_orders_rounded'] or 'N/A'} target",
            tone="amber",
        )

    wk_df = pd.DataFrame(ov["weekly_trend"])
    if not wk_df.empty:
        fig_wk = go.Figure()
        for bname, col, lbl in [("day", ACCENT_DAY, "Day"), ("night", ACCENT_NIGHT, "Night")]:
            sub = wk_df.loc[wk_df["day_night_band"] == bname].sort_values("week_number")
            fig_wk.add_trace(go.Bar(x=sub["week_number"], y=sub["orders"], name=lbl, marker_color=col))
        fig_wk.update_layout(barmode="stack", xaxis_title="Week Number", yaxis_title="Orders")
        apply_plotly_theme(fig_wk, "Weekly Delivered Orders (16 Weeks)", height=340)
        st.plotly_chart(fig_wk, width="stretch")

with tabs[1]:
    render_section("City Night Profitability")
    st.dataframe(pd.DataFrame(ov["city_comparison"]), width="stretch", hide_index=True)

    render_section(f"Hourly Profitability ({band.title()} Filter · Scenario {scenario})")
    hdf = pd.DataFrame(fin["hourly"])
    if not hdf.empty:
        fig_h = go.Figure(
            go.Bar(
                x=hdf["order_hour"],
                y=hdf["cm_per_order"].fillna(0.0),
                marker_color=[ACCENT_NIGHT if b == "night" else ACCENT_DAY for b in hdf["day_night_band"]],
            )
        )
        fig_h.add_hline(y=0, line_color=ACCENT_WARN, line_dash="dash")
        fig_h.update_layout(xaxis_title="IST Hour", yaxis_title="CM / Order (INR)")
        apply_plotly_theme(fig_h, "Contribution Margin per Order by IST Hour", height=330)
        st.plotly_chart(fig_h, width="stretch")
        st.dataframe(hdf, width="stretch", hide_index=True)

with tabs[2]:
    render_section("Official 12 Business Questions & SQL")
    bqa = pd.DataFrame(aggregate_store.get_business_answers()["answers"])
    st.dataframe(
        bqa[["question_id", "official_question", "final_answer", "unit", "validation_status"]],
        width="stretch",
        hide_index=True,
    )
    with st.expander("View Executable SQL Queries"):
        for _, row in bqa.iterrows():
            st.markdown(f"**{row['question_id']}:** {row['official_question']}")
            st.code(str(row["sql_query"]), language="sql")

with tabs[3]:
    render_section("42,000-Customer ITT Experiment Summary")
    exp_tests = REPORTS_DIR / "experiment_hypothesis_tests.csv"
    if exp_tests.exists():
        st.dataframe(pd.read_csv(exp_tests), width="stretch", hide_index=True)
    st.caption("Weekly novelty decay shows an overall downward trend (Wk 1 +36.57% to Wk 8 -0.03%). Unadjusted 95% CIs are distinct from Holm-Bonferroni adjusted significance.")

with tabs[4]:
    render_section("28-Day Forecast Summary & CFO Recommendation")
    f28 = REPORTS_DIR / "forecast_28d_summary.json"
    if f28.exists():
        f28_json = json.loads(f28.read_text(encoding="utf-8"))
        st.json(f28_json.get("headline", f28_json))
    cfo_sum = REPORTS_DIR / "cfo_memo_summary.json"
    if cfo_sum.exists():
        cs = json.loads(cfo_sum.read_text(encoding="utf-8"))
        render_callout(
            str(cs.get("decision", {}).get("headline", "Selectively continue and restructure night delivery.")),
            tone="amber",
            title="CFO Strategic Decision",
        )
    st.caption("Contribution margin excludes corporate overhead, marketing, technology, and taxes (not company-wide net profit). AI assistance disclosure is documented in submission/ai_usage_disclosure.md and reports/ai_usage_log.md.")

"""Page 4 — A/B Experiment Intelligence (Causal ITT Analysis)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dashboard.data import (
    load_csv_report,
    load_json_report,
)
from src.dashboard.formatting import format_count, format_inr, format_p_value, format_pct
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


st.set_page_config(page_title="Experiment Intelligence — NightOwl", page_icon="🧪", layout="wide")
inject_theme_css()

with st.sidebar:
    st.markdown("### 🦉 NightOwl Intelligence")
    st.caption("Experiment Cohort — Fixed ITT Scope")
    st.divider()
    city_view = st.selectbox(
        "View scope",
        options=["All Cities (Full ITT: 42,000)", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"],
        help="Keeps full assigned-customer ITT denominators intact. Never drops zero-order users.",
    )
    st.info("Global order-only date/store filters are intentionally disabled here so zero-order assigned customers are never excluded from causal ITT denominators.")

exp_sum = load_json_report("experiment_summary.json")
hyp_df = load_csv_report("experiment_hypothesis_tests.csv")
int_df = load_csv_report("experiment_integrity_checks.csv")
city_df = load_csv_report("experiment_city_analysis.csv")
inc_df = load_csv_report("experiment_incremental_economics.csv")

render_page_header(
    "Experiment Intelligence",
    "Night Free-Delivery A/B Experiment — Intent-to-Treat (ITT) Causal Evaluation",
    scope_text=(
        "Fixed Validated Cohort: 2026-09-28 to 2026-11-22 IST  ·  "
        "Control: ₹25 night fee vs. Treatment: ₹0 night fee  ·  "
        "All 42,000 assigned customers retained (10,000-iter bootstrap CIs)"
    ),
)

pop = exp_sum["population"]
by_m = {r["metric"]: r for r in hyp_df.to_dict(orient="records")}

if city_view == "All Cities (Full ITT: 42,000)":
    ord_r = by_m["post_night_orders"]
    conv_r = by_m["night_converted"]
    cm_r = by_m["post_night_cm_before_store_a"]
    gmv_r = by_m["post_night_gmv"]
    rev_r = by_m["post_night_net_revenue_a"]
    fee_r = by_m["post_night_delivery_fees"]
    post_cm_r = by_m["post_night_cm_after_store_a"]
    z_ctrl, z_trt = pop["zero_night_control"], pop["zero_night_free_delivery"]
else:
    csub = {r["metric"]: r for r in city_df.loc[city_df["city"] == city_view].to_dict(orient="records")}
    ord_r = csub["post_night_orders"]
    conv_r = csub["night_converted"]
    cm_r = csub["post_night_cm_before_store_a"]
    gmv_r = rev_r = fee_r = post_cm_r = None
    z_ctrl = z_trt = None

# KPI cards
k = st.columns(4)
with k[0]:
    render_kpi_card(
        "Assigned Users (ITT)",
        f"{format_count(ord_r['n_control'])} / {format_count(ord_r['n_treatment'])}",
        f"Ctrl / Free delivery" + (f" · Zero-night: {format_count(z_ctrl)} / {format_count(z_trt)}" if z_ctrl is not None else " (exploratory city slice)"),
        "blue",
    )
with k[1]:
    render_kpi_card(
        "Night Orders / User Lift",
        f"+{ord_r['rel_lift_pct']:.2f}%" if ord_r["rel_lift_pct"] >= 0 else f"{ord_r['rel_lift_pct']:.2f}%",
        f"{ord_r['control_mean']:.4f} → {ord_r['treatment_mean']:.4f} (p={ord_r['raw_p_display']})",
        "green" if ord_r["statistically_significant_0_05"] else "amber",
    )
with k[2]:
    render_kpi_card(
        "Night Conversion Diff",
        f"{conv_r['abs_diff'] * 100:+.2f} pp",
        f"{conv_r['control_mean'] * 100:.2f}% → {conv_r['treatment_mean'] * 100:.2f}% (Holm p={conv_r['adj_p_display']})",
        "amber",
    )
with k[3]:
    render_kpi_card(
        "Night Variable CM Diff (A)",
        format_inr(cm_r["abs_diff"], 2, show_sign=True),
        f"{format_inr(cm_r['control_mean'])} → {format_inr(cm_r['treatment_mean'])} / user (p={cm_r['adj_p_display']})",
        "red" if cm_r["abs_diff"] < 0 else "green",
    )

render_callout(
    "Statistically significant demand lift (+14.85%, p = 1.66e-10) does NOT equal business profitability: "
    "the unconditional ₹0 free-delivery offer reduces variable contribution by ₹12.48 per assigned customer (p = 5.50e-48), "
    "with ₹168.29 in foregone delivery fees per incremental night order. No statistically significant conversion increase was detected "
    "(Holm p = 0.550); results are consistent with increased ordering frequency among night-ordering customers. "
    "Causal interpretation depends on customer assignment validity (exact randomization mechanism is undocumented).",
    tone="red",
    title="Statistical vs. Business Significance",
)

# Primary & Secondary Treatment vs Control bar charts (All Cities)
render_section("Treatment vs. Control Means & 95% Confidence Intervals")
c1, c2 = st.columns(2)
with c1:
    plot_metrics = [
        ("post_night_orders", "Night Orders / User"),
        ("night_converted", "Night Conversion"),
        ("post_night_cm_before_store_a", "Night CM Pre-Store A (₹)"),
        ("post_night_delivery_fees", "Night Delivery Fee (₹)"),
    ]
    labels = [lbl for _, lbl in plot_metrics]
    fig_tc = go.Figure()
    fig_tc.add_trace(go.Bar(name="Control (₹25)", x=labels, y=[by_m[m]["control_mean"] for m, _ in plot_metrics], marker_color=ACCENT_DAY))
    fig_tc.add_trace(go.Bar(name="Free Delivery (₹0)", x=labels, y=[by_m[m]["treatment_mean"] for m, _ in plot_metrics], marker_color=ACCENT_NIGHT))
    fig_tc.update_layout(barmode="group", yaxis_title="Mean per Assigned Customer")
    apply_plotly_theme(fig_tc, "Full ITT Comparison — Key Per-Assigned-User Outcomes", height=350)
    st.plotly_chart(fig_tc, width="stretch")

with c2:
    # Forest plot of normalized monetary & order CI around zero
    ci_specs = [
        ("post_night_cm_before_store_c", "CM Pre-Store C (₹)"),
        ("post_night_cm_before_store_b", "CM Pre-Store B (₹)"),
        ("post_night_cm_before_store_a", "CM Pre-Store A (₹) [Primary]"),
        ("post_night_delivery_fees", "Delivery Fee Δ (₹)"),
        ("post_night_net_revenue_a", "Net Revenue A (₹)"),
        ("post_total_cm_before_store_a", "Total Day+Night CM Pre-Store A (₹)"),
        ("post_night_cm_after_store_a", "CM Post-Store A (₹) [Interference*]"),
    ]
    y_lbls = [lbl for _, lbl in ci_specs]
    diffs = [by_m[m]["abs_diff"] for m, _ in ci_specs]
    err_plus = [by_m[m]["ci_95_high"] - by_m[m]["abs_diff"] for m, _ in ci_specs]
    err_minus = [by_m[m]["abs_diff"] - by_m[m]["ci_95_low"] for m, _ in ci_specs]
    fig_ci = go.Figure()
    fig_ci.add_trace(
        go.Scatter(
            x=diffs, y=y_lbls, mode="markers",
            error_x=dict(type="data", symmetric=False, array=err_plus, arrayminus=err_minus, color="#E2E8F0", thickness=2),
            marker=dict(size=10, color=[ACCENT_POS if d > 0 else ACCENT_NEG for d in diffs]),
            hovertemplate="%{y}<br>Diff: %{x:+.2f} INR<extra></extra>",
        )
    )
    fig_ci.add_vline(x=0, line_dash="dash", line_color=ACCENT_WARN, annotation_text="No Effect (0)")
    fig_ci.update_layout(xaxis_title="Treatment − Control Difference per Assigned User (INR, 95% CI)")
    apply_plotly_theme(fig_ci, "Economic Effect Sizes & 95% CIs (Zero Reference Line)", height=350)
    st.plotly_chart(fig_ci, width="stretch")

# City-level exploratory treatment effects + HC3 Wald interaction test
render_section("City-Level Exploratory Treatment Effects & Cannibalization")
c3, c4 = st.columns(2)
with c3:
    ci_city_ord = city_df.loc[city_df["metric"] == "post_night_orders"].sort_values("city")
    fig_city = go.Figure()
    fig_city.add_trace(
        go.Scatter(
            x=ci_city_ord["abs_diff"], y=ci_city_ord["city"], mode="markers",
            error_x=dict(type="data", symmetric=False, array=ci_city_ord["ci_95_high"] - ci_city_ord["abs_diff"], arrayminus=ci_city_ord["abs_diff"] - ci_city_ord["ci_95_low"], color="#E2E8F0"),
            marker=dict(size=11, color=ACCENT_NIGHT),
            hovertemplate="%{y}<br>Δ Night Orders/User: %{x:+.4f}<extra></extra>",
        )
    )
    fig_city.add_vline(x=0, line_dash="dash", line_color=ACCENT_WARN)
    fig_city.update_layout(xaxis_title="Δ Night Orders / Assigned User (95% CI)")
    apply_plotly_theme(fig_city, "Exploratory City Lift — Night Orders (HC3 Interaction p = 0.321)", height=310)
    st.plotly_chart(fig_city, width="stretch")

with c4:
    cann = [
        ("post_night_orders", "Night Orders"),
        ("post_day_orders", "Daytime Orders"),
        ("post_total_orders", "Total Orders (Day+Night)"),
    ]
    fig_cn = go.Figure()
    fig_cn.add_trace(
        go.Scatter(
            x=[by_m[m]["abs_diff"] for m, _ in cann],
            y=[lbl for _, lbl in cann],
            mode="markers",
            error_x=dict(type="data", symmetric=False, array=[by_m[m]["ci_95_high"] - by_m[m]["abs_diff"] for m, _ in cann], arrayminus=[by_m[m]["abs_diff"] - by_m[m]["ci_95_low"] for m, _ in cann], color="#E2E8F0"),
            marker=dict(size=11, color=ACCENT_DAY),
        )
    )
    fig_cn.add_vline(x=0, line_dash="dash", line_color=ACCENT_WARN)
    fig_cn.update_layout(xaxis_title="Δ Orders / Assigned User (95% CI)")
    apply_plotly_theme(fig_cn, "Demand Shift Check — No Significant Daytime Cannibalization Detected", height=310)
    st.plotly_chart(fig_cn, width="stretch")

# Full hypothesis table & Integrity checks & Counterfactual estimates
render_section("Hypothesis Test Results (Primary, Secondary Holm-Adjusted & Conditional Descriptive)")
disp_hyp = pd.DataFrame({
    "Family": hyp_df["family"],
    "Outcome": hyp_df["label"],
    "Control": hyp_df["control_mean"].round(4),
    "Treatment": hyp_df["treatment_mean"].round(4),
    "Diff (T−C)": hyp_df["abs_diff"].round(4),
    "Rel Lift %": hyp_df["rel_lift_pct"].apply(lambda x: f"{x:+.2f}%" if pd.notna(x) else "N/A (≤0 base)"),
    "Raw p": hyp_df["raw_p_display"],
    "Holm p": hyp_df["adj_p_display"].fillna("—"),
    "Sig (α=0.05)": hyp_df["statistically_significant_0_05"].map({True: "Yes", False: "No"}).fillna("Desc. only"),
    "Note": hyp_df["business_note"],
})
st.dataframe(disp_hyp, width="stretch", hide_index=True)

with st.expander("Experiment Integrity, SRM & Pre-Treatment Balance Checks"):
    st.dataframe(int_df, width="stretch", hide_index=True)

with st.expander("Counterfactual Rollout Estimates (Full-Treatment vs. Full-Control — NOT Realized Experiment Loss)"):
    st.caption(
        "Estimated linear projections scaling per-assigned-user ITT differences to 42,000 (observed cohort size) "
        "and 100,000 (illustrative rollout). Assumes constant treatment effects and unchanged capacity."
    )
    st.dataframe(inc_df, width="stretch", hide_index=True)

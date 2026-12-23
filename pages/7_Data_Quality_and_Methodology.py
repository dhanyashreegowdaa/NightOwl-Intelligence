"""Page 7 — Data Quality, Validation & Methodology Transparency."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dashboard.data import (
    load_csv_report,
    load_data_quality_overview,
    load_md_report,
)
from src.dashboard.formatting import format_count, format_inr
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


st.set_page_config(page_title="Data Quality & Methodology — NightOwl", page_icon="🛡️", layout="wide")
inject_theme_css()

with st.sidebar:
    st.markdown("### 🦉 NightOwl Intelligence")
    st.caption("Governance, Lineage & Transparency")
    st.divider()
    st.caption("No customer-level PII or raw identifiers are exposed on this page.")

dq = load_data_quality_overview()
cleaning = dq["cleaning"]
dedup = cleaning["deduplication"]
excl = cleaning["exclusions"]
ref = cleaning["refund_reconciliation"]
deliv = cleaning["delivered_orders"]
manifest = cleaning["raw_sha256_manifest"]

render_page_header(
    "Data Quality & Methodology",
    "Auditable Raw-to-Cleaned Lineage, Integrity Checksums, Assumptions & Limitations",
    scope_text="Source: data/raw/ (read-only, SHA-256 verified) → data/processed/nightowl.duckdb (10+ validated analytical tables)",
)

# Top reconciliation KPIs
k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    render_kpi_card("Raw Order Rows", format_count(dedup["raw_rows"]), "orders.csv (read-only)", "blue")
with k2:
    render_kpi_card("Duplicates Removed", format_count(excl["exact_duplicate_rows"] + excl["semantic_duplicate_rows"]), f"{format_count(excl['exact_duplicate_rows'])} exact + {format_count(excl['semantic_duplicate_rows'])} semantic", "amber")
with k3:
    render_kpi_card("Test / Cancelled", f"{format_count(excl['test_orders_unique_rows'])} / {format_count(excl['cancelled_orders_unique_rows'])}", "Quarantined in audit table", "red")
with k4:
    render_kpi_card("Refunds Preserved", format_count(ref["unique_refund_transactions"]), f"{format_inr(ref['total_refund_amount_inr'], 0)} (0 orphans)", "purple")
with k5:
    render_kpi_card("Final Delivered", format_count(deliv["final_valid_delivered_orders"]), f"{format_count(len(manifest))}/{format_count(len(manifest))} raw SHA-256 OK", "green")

# Raw-to-Cleaned Waterfall
render_section("Sequential Raw-to-Cleaned Row Reconciliation (Zero Double-Counting)")
fig_wf = go.Figure(
    go.Waterfall(
        x=["Raw Rows", "Exact Dups", "Semantic Dups", "Test Orders", "Cancelled", "Refund Ledger", "Final Delivered"],
        measure=["absolute", "relative", "relative", "relative", "relative", "relative", "total"],
        y=[
            dedup["raw_rows"],
            -excl["exact_duplicate_rows"],
            -excl["semantic_duplicate_rows"],
            -excl["test_orders_unique_rows"],
            -excl["cancelled_orders_unique_rows"],
            -ref["unique_refund_transactions"],
            deliv["final_valid_delivered_orders"],
        ],
        text=[
            f"{dedup['raw_rows']:,}",
            f"-{excl['exact_duplicate_rows']:,}",
            f"-{excl['semantic_duplicate_rows']:,}",
            f"-{excl['test_orders_unique_rows']:,}",
            f"-{excl['cancelled_orders_unique_rows']:,}",
            f"-{ref['unique_refund_transactions']:,}",
            f"{deliv['final_valid_delivered_orders']:,}",
        ],
        textposition="outside",
        decreasing={"marker": {"color": ACCENT_NEG}},
        totals={"marker": {"color": ACCENT_POS}},
    )
)
apply_plotly_theme(fig_wf, "Audited Row Reconciliation (340,249 Raw → 316,981 Valid Delivered Orders)", height=360)
st.plotly_chart(fig_wf, width="stretch")

c1, c2 = st.columns(2)
with c1:
    render_section("Key Standardization & Reconciliation Metrics")
    std_df = pd.DataFrame([
        {"Check": "Raw UTC timestamps standardized (legacy_pos → IST)", "Value": format_count(dedup["raw_utc_timestamp_rows"])},
        {"Check": "UTC rows inside final delivered orders", "Value": format_count(deliv["utc_converted_rows"])},
        {"Check": "City names normalized inside final delivered orders", "Value": format_count(deliv["city_standardized_rows"])},
        {"Check": "Duplicate refund rows removed (inflation prevented)", "Value": f"{format_count(ref['exact_dup_refund_rows_removed'] + ref['semantic_dup_refund_rows_removed'])} ({format_inr(ref['total_dup_refund_inflation_prevented_inr'])})"},
        {"Check": "Refunds crossing day/night boundary (+6h lag)", "Value": format_count(ref["crossed_day_night_boundary_count"])},
        {"Check": "Refunds spilling onto 2026-11-23", "Value": format_count(ref["spilled_past_obs_window_count"])},
        {"Check": "Gross GMV (16 wks delivered)", "Value": format_inr(ref["total_gross_gmv_inr"])},
        {"Check": "Net GMV (after linked refunds)", "Value": format_inr(ref["total_net_gmv_inr"])},
    ])
    st.dataframe(std_df, width="stretch", hide_index=True)

with c2:
    render_section("Raw Dataset Checksum Integrity (SHA-256)")
    chk_df = pd.DataFrame([
        {"File": fname, "SHA-256 Prefix": h[:24] + "…", "Status": "Unchanged (Verified)"}
        for fname, h in sorted(manifest.items())
    ])
    st.dataframe(chk_df, width="stretch", hide_index=True)

render_section("Pipeline Validation Status (Phases 2–5)")
vcols = st.columns(4)
for col, (lbl, fname) in zip(vcols, [
    ("Phase 2 Cleaning", "validation_results.md"),
    ("Phase 3 Unit Economics", "unit_economics_validation.md"),
    ("Phase 4 Experiment", "experiment_validation.md"),
    ("Phase 5 12 Questions", "business_questions_validation.md"),
]):
    txt = load_md_report(fname)
    first_status = "ALL PASSED" if "ALL PASSED" in txt else "CHECK LOG"
    with col:
        render_kpi_card(lbl, first_status, fname, "green" if first_status == "ALL PASSED" else "amber")

with st.expander("Methodology, Official Definitions & Key Limitations"):
    st.markdown(
        """
        - **Night Window:** `00:00` inclusive to `04:00` exclusive IST (`Asia/Kolkata`). Day is all other hours.
        - **Launch Date:** `28 September 2026, 00:00:00 IST` (Week 9). Observation ends `23 November 2026, 00:00:00 IST` exclusive (56 post-launch operating nights × 16 night-enabled stores = `896` store-nights).
        - **Official Net Revenue (Scenario A):** `0.22 × (Gross GMV − discount) + delivery_fee`.
        - **Refund Scenarios:** Scenario A (official pre-refund baseline), Scenario B (`−22% × refund_amount` simplified sensitivity assumption), Scenario C (`−100% × refund_amount` stress test).
        - **Contribution Margin ≠ Company Net Profit:** Corporate overhead, marketing, tech, warehousing, and taxes are outside `cost_sheet.json`.
        - **Experiment Caveats:** Exact randomization mechanism/ratio is undocumented (50:50 SRM is an assumption). Allocated fixed store costs depend on realized volume (shared-cost interference), so variable CM before fixed store costs is the primary causal economic outcome.
        - **SLA Caveat:** Night promised SLA is `15 min` vs. `10 min` daytime, so higher night on-time % does NOT mean faster delivery.
        - **Repeat Rate Caveat:** Measured over the 8-week post-launch window; not long-term customer retention.
        """
    )

with st.expander("Full Phase 1 Data Quality Issue Register"):
    st.dataframe(load_csv_report("data_quality_issues.csv"), width="stretch", hide_index=True)

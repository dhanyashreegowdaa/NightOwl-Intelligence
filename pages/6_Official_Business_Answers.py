"""Page 6 — Official 12 Business Questions & Reproducible SQL Answers."""

from __future__ import annotations

import streamlit as st

from src.dashboard.data import load_business_questions_table
from src.dashboard.theme import (
    inject_theme_css,
    render_callout,
    render_page_header,
    render_section,
)


st.set_page_config(page_title="Official 12 Answers — NightOwl", page_icon="📋", layout="wide")
inject_theme_css()

with st.sidebar:
    st.markdown("### 🦉 NightOwl Intelligence")
    st.caption("Official Competition Scope — Fixed")
    st.divider()
    st.info("All 12 official answers are loaded directly from the DuckDB table `business_questions_answers` and remain fixed to their official competition scope.")

bq_df = load_business_questions_table()

render_page_header(
    "Official Business Answers (Q1–Q12)",
    "Reproducible Competition Answer Table Backed by Standalone DuckDB SQL",
    scope_text="Authoritative Source: data/raw/questions.md  ·  Loaded live from nightowl.duckdb (zero hardcoded answers)",
)

render_callout(
    "These 12 answers are intentionally locked to their official competition definitions (all 16 weeks for Q1; post-launch 28 Sep–22 Nov 2026 IST for Q2–Q9 & Q12; raw orders.csv for Q10–Q11).",
    tone="purple",
    title="Fixed to Official Scope",
)

# Download CSV
csv_bytes = bq_df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download Official Answer Table (CSV)",
    data=csv_bytes,
    file_name="business_questions_answer_table.csv",
    mime="text/csv",
)

# Summary table
render_section("Summary Table")
st.dataframe(
    bq_df[["question_id", "official_question", "final_answer", "unit", "numerator_denominator", "validation_status"]],
    width="stretch",
    hide_index=True,
)

# Expandable detailed cards with SQL
render_section("Detailed Methodology & Executable SQL Queries")
for _, row in bq_df.iterrows():
    with st.expander(f"{row['question_id']} — {row['official_question']}  |  {row['final_answer']}"):
        st.markdown(f"**Final Answer:** {row['final_answer']} ({row['unit']})")
        st.markdown(f"**Breakdown:** {row['breakdown']}")
        st.markdown(f"**Numerator / Denominator:** `{row['numerator_denominator']}`")
        st.markdown(f"**Date Scope:** {row['date_scope']}")
        st.markdown(f"**Data Source:** `{row['data_source']}`  ·  **SQL File:** `{row['sql_file_path']}`  ·  **Validation:** `{row['validation_status']}`")
        st.markdown(f"**Calculation:** {row['calculation_explanation']}")
        st.markdown(f"**Business Interpretation:** {row['business_interpretation']}")
        st.code(row["sql_query"], language="sql")

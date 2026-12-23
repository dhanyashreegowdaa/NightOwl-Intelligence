# Dashboard Implementation Report — NightOwl Intelligence (Phase 6)

**Application Entry Point:** [`app.py`](../app.py)  
**Launch Command (Windows PowerShell):** `.\.venv\Scripts\streamlit.exe run app.py`  
**Stack:** Existing stack only — Streamlit `1.69.0`, Plotly `7.2.0`, DuckDB `2.0.1`, Pandas `3.1.2`, NumPy `2.5.5`. **Zero external paid APIs, zero extra databases, zero React/Node migrations.**

---

## 1. Step 0 Phase 5 Corrections Applied

Before dashboard implementation, all Phase 5 reporting items were corrected in code and regenerated:
1. Escaped `|` characters as `\|` in Markdown Quick Summary table cells inside `src/business_questions.py`.
2. Verified missing `promised_minutes` (`0`) and `delivered_minutes` (`0`) separately in `sql/business_questions/q05_on_time_delivery.sql`.
3. Clarified that differing SLA targets (`15m` night vs `10m` day) prevent interpreting higher on-time % as faster delivery speed.
4. Added row-level UTC/source-system agreement checks in `sql/business_questions/q11_raw_utc_rows.sql` (`0` mismatches).
5. Labeled Q1 `order_date` values explicitly as calendar dates (not exact timestamps).
6. Regenerated Phase 5 outputs & verified **`14/14 PASS`** in `validate_business_questions.py`.
7. Confirmed Phase 3 & Phase 4 report corrections remain persisted (`86.40%` positive pre-store night orders, `47.22` continuous / `48` rounded break-even, simplified Scenario B wording, CM ≠ company net profit, `< 1e-300` p-value display, non-significant conversion / cannibalization phrasing, counterfactual `INR 524,050.24` framing).

---

## 2. Architecture & Modular Codebase

- **Configuration & Theme:** [`.streamlit/config.toml`](../.streamlit/config.toml), [`src/dashboard/theme.py`](../src/dashboard/theme.py) (dark navy `#0B1120`, slate cards `#162033`, purple night `#A855F7`, blue day `#38BDF8`, green/red/amber with explicit `+`/`−` text labels).
- **Formatting:** [`src/dashboard/formatting.py`](../src/dashboard/formatting.py) (Indian rupee grouping `₹12,34,567.89`, compact `Cr`/`L`, safe `%`, `< 1e-300` p-value display, accessible status text).
- **Read-Only Data Layer:** [`src/dashboard/data.py`](../src/dashboard/data.py) (`@st.cache_data`, read-only DuckDB connections, calendar-aware fixed-cost filtering preserving zero-order store-nights).
- **Simulator Engine:** [`src/dashboard/simulator.py`](../src/dashboard/simulator.py) (pure deterministic math reproducing exact Phase 3 baseline + presets + 2D volume × basket sensitivity matrix).

---

## 3. Implemented Pages (8 Views Total)

| Page | File | Core Features |
| --- | --- | --- |
| Executive Overview | `app.py` | 8 KPI cards, 16-week launch trend with marker, order mix donut, city net GMV & night CM rankings, night waterfall, dynamic management insight |
| Unit Economics | `pages/1_Unit_Economics.py` | Day/night comparison table, revenue-to-contribution waterfall, hourly CM (0–23 IST), continuous vs. rounded break-even, Scenarios A/B/C |
| City & Store Intelligence | `pages/2_City_and_Store_Intelligence.py` | Best/worst per-order vs. largest total loss callout (`Hyderabad` vs. `Gurugram`), 16-store table w/ zero-order nights, store-night heatmap, single-store drill-down |
| Customer & Operations | `pages/3_Customer_and_Operations.py` | Repeat rate (w/ 8-wk caveat), frequency histogram, promised SLA vs. actual duration, refunded GMV % vs. order incidence %, hourly demand & city table |
| Experiment Intelligence | `pages/4_Experiment_Intelligence.py` | Fixed 42k ITT cohort (never drops zero-order users), means & 95% CI forest plot, Holm p-values, city exploratory lift + HC3 interaction note, cannibalization, integrity & counterfactual expanders |
| Profitability Simulator | `pages/5_Profitability_Simulator.py` | 10 interactive levers, baseline reset, 5 presets, unattainable break-even warning, waterfall, 2D volume × basket heatmap |
| Official Business Answers | `pages/6_Official_Business_Answers.py` | All 12 official Q&A loaded live from DuckDB `business_questions_answers` (fixed scope), expandable SQL code, CSV download |
| Data Quality & Methodology | `pages/7_Data_Quality_and_Methodology.py` | Raw-to-clean waterfall, duplicate/UTC/city metrics, 9/9 SHA-256 manifest, Phase 2–5 validation cards, methodology & Phase 1 DQ register |

---

## 4. Bug Caught & Fixed During Phase 6 Testing

- `tests/test_dashboard.py` caught that `src/validate_business_questions.py` updated `validation_status = 'PASS'` in Markdown/CSV/JSON **but not inside the DuckDB table `business_questions_answers` / Parquet export**. Fixed `src/validate_business_questions.py` to update DuckDB + Parquet cleanly and re-verified **`56/56` Pytest tests pass**.
- Removed one unused variable in `pages/2_City_and_Store_Intelligence.py`.

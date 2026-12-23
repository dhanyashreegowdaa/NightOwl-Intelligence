# Dashboard UI & Visual Audit — NightOwl Intelligence (Phase 6)

> **Honest Verification Status:**  
> Live browser screenshot capture and visual pixel inspection **could NOT be completed in this environment** because the Chrome remote debugging endpoint was not active (`DevToolsActivePort` not found at `C:\Users\LENOVO\AppData\Local\Google\Chrome\User Data\DevToolsActivePort`). We **do not** claim visual screenshot verification succeeded.

---

## 1. What WAS Verified Programmatically

- **Server startup:** Streamlit server launched cleanly as a background daemon at **`http://localhost:8501`** (Uvicorn running, no startup errors).
- **Page rendering (Streamlit `AppTest`):** All **8/8** pages (`app.py` and `pages/1_*.py` through `pages/7_*.py`) rendered with **0 Python exceptions** (`tests/test_dashboard.py`).
- **Interactive controls (`AppTest`):**
  - Simulator preset button (`Density Boost (+45% Orders, Static)`) updated `sim_orders` to `47.49`.
  - Simulator `Reset Baseline` button restored exact baseline `32.7489`.
  - `app.py` Refund Scenario selector switched cleanly to `C`.
  - `6_Official_Business_Answers.py` rendered **12 expandable SQL sections** and **1 CSV download button**.
  - `4_Experiment_Intelligence.py` switched cleanly to `Hyderabad` city slice without dropping assigned-customer denominators.
- **Data formatting & contrast design:**
  - Midnight palette (`#0B1120` canvas, `#162033` slate cards, `#F1F5F9` primary text, `#CBD5E1` secondary text) applied consistently via `.streamlit/config.toml` and `src/dashboard/theme.py`.
  - Profit/loss cards include explicit `+`/`−` signs and text labels (`Profitable (+)` / `Loss (−)`), never relying solely on color.
  - Proper Indian currency formatting (`₹12,34,567.89`, `₹3.21 Cr`, `-₹6.32 L`) unit-tested in `tests/test_simulator.py`.

---

## 2. Manual Browser Checklist Recommended for Reviewer

Open **`http://localhost:8501`** in your local browser (while the server is running, or launch via `.\.venv\Scripts\streamlit.exe run app.py`) and visually confirm:
1. KPI cards align evenly across 2 rows on `Executive Overview` with no text overflow.
2. Chart axis labels, waterfall connector labels, and heatmap cell labels are unclipped at desktop width (`1280px–1920px`).
3. Page 2 (`City & Store Intelligence`) heatmap colors center cleanly at `0` (red loss / green profit).
4. Page 5 (`Profitability Simulator`) preset, reset, and non-positive variable CM warning banner behave smoothly.
5. Page 6 (`Official Business Answers`) CSV download saves cleanly and SQL code blocks expand legibly.

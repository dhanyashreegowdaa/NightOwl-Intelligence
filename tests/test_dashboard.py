"""Integration & Streamlit AppTest smoke tests for Phase 6 Dashboard."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.dashboard.data import (
    DashboardFilters,
    filter_calendar_df,
    filter_orders_df,
    load_business_questions_table,
    load_experiment_user_metrics,
    load_order_unit_economics,
    load_store_night_calendar,
    summarize_slice,
)


ROOT_DIR = Path(__file__).resolve().parent.parent

PAGE_FILES = [
    "app.py",
    "pages/1_Unit_Economics.py",
    "pages/2_City_and_Store_Intelligence.py",
    "pages/3_Customer_and_Operations.py",
    "pages/4_Experiment_Intelligence.py",
    "pages/5_Profitability_Simulator.py",
    "pages/6_Official_Business_Answers.py",
    "pages/7_Data_Quality_and_Methodology.py",
]


def test_baseline_kpi_reconciliation_and_calendar_filtering() -> None:
    ue = load_order_unit_economics()
    cal = load_store_night_calendar()

    # Official post-launch night filter
    f_night = DashboardFilters(
        start_date=date(2026, 9, 28),
        end_date=date(2026, 11, 22),
        cities=("Bengaluru", "Mumbai", "Gurugram", "Hyderabad"),
        stores=(),
        day_night_band="night",
        refund_scenario="A",
    )
    res_n = summarize_slice(filter_orders_df(ue, f_night), filter_calendar_df(cal, f_night), "A")
    assert res_n["orders"] == 29343
    assert res_n["store_nights"] == 896
    assert res_n["fixed_store_costs"] == pytest.approx(2060800.0)
    assert res_n["cm_after_per_order"] == pytest.approx(-21.5217745, rel=1e-4)

    # Day filter must assign ZERO night fixed costs!
    f_day = DashboardFilters(
        start_date=date(2026, 9, 28),
        end_date=date(2026, 11, 22),
        cities=("Bengaluru", "Mumbai", "Gurugram", "Hyderabad"),
        stores=(),
        day_night_band="day",
        refund_scenario="A",
    )
    res_d = summarize_slice(filter_orders_df(ue, f_day), filter_calendar_df(cal, f_day), "A")
    assert res_d["orders"] == 144383
    assert res_d["fixed_store_costs"] == 0.0
    assert res_d["cm_after_per_order"] == pytest.approx(97.174278, rel=1e-4)

    # City filter keeps exact store-night count (4 stores x 56 nights = 224)
    f_hyd = DashboardFilters(
        start_date=date(2026, 9, 28),
        end_date=date(2026, 11, 22),
        cities=("Hyderabad",),
        stores=(),
        day_night_band="night",
        refund_scenario="A",
    )
    res_h = summarize_slice(filter_orders_df(ue, f_hyd), filter_calendar_df(cal, f_hyd), "A")
    assert res_h["store_nights"] == 224
    assert res_h["fixed_store_costs"] == pytest.approx(515200.0)
    assert res_h["cm_after_per_order"] == pytest.approx(-52.143089, rel=1e-4)


def test_empty_filter_and_zero_denominators() -> None:
    ue = load_order_unit_economics()
    cal = load_store_night_calendar()
    f_empty = DashboardFilters(
        start_date=date(2026, 8, 3),
        end_date=date(2026, 8, 5),
        cities=("Bengaluru",),
        stores=("SBEN00",),
        day_night_band="night",  # Pre-launch night -> 0 delivered orders & 0 store-nights!
        refund_scenario="A",
    )
    res = summarize_slice(filter_orders_df(ue, f_empty), filter_calendar_df(cal, f_empty), "A")
    assert res["orders"] == 0
    assert res["store_nights"] == 0
    assert res["aov_gross_gmv"] is None
    assert res["cm_after_per_order"] is None
    assert res["cm_pct_net_rev"] is None
    assert res["on_time_pct"] is None


def test_official_12_answers_and_experiment_denominators() -> None:
    bq = load_business_questions_table()
    assert len(bq) == 12
    assert set(bq["question_id"]) == {f"Q{i}" for i in range(1, 13)}
    assert (bq["validation_status"] == "PASS").all()

    exp = load_experiment_user_metrics()
    assert len(exp) == 42000
    assert int((exp["experiment_group"] == "control").sum()) == 20902
    assert int((exp["experiment_group"] == "free_delivery").sum()) == 21098


@pytest.mark.parametrize("page_rel", PAGE_FILES)
def test_streamlit_page_renders_without_exceptions(page_rel: str) -> None:
    page_path = ROOT_DIR / page_rel
    assert page_path.exists(), f"Missing page: {page_rel}"
    at = AppTest.from_file(str(page_path), default_timeout=30)
    at.run()
    assert not at.exception, f"Exception on {page_rel}: {at.exception}"

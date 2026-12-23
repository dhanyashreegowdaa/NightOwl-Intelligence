"""Automated reconciliation & Phase 7.1 regression tests for CFO Memorandum v1.1."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.cfo_memo import build_three_arm_sample_size_table, compute_two_sided_sample_size


ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT_DIR / "reports"


def test_cfo_memo_deliverables_exist_and_pdf_nonempty() -> None:
    required = [
        "cfo_memo.md",
        "cfo_memo.pdf",
        "cfo_memo_appendix.md",
        "cfo_decision_matrix.csv",
        "cfo_scenario_comparison.csv",
        "cfo_city_action_plan.csv",
        "cfo_kpi_scorecard.csv",
        "cfo_evidence_register.csv",
        "cfo_memo_summary.json",
    ]
    for name in required:
        p = REPORTS_DIR / name
        assert p.exists(), f"Missing deliverable: {p}"
        assert p.stat().st_size > 200, f"Deliverable unexpectedly small: {p}"
    assert (REPORTS_DIR / "cfo_memo.pdf").stat().st_size > 50_000
    assert (REPORTS_DIR / "cfo_memo.pdf").read_bytes()[:4] == b"%PDF"


def test_cfo_memo_city_totals_and_scenario_reconciliation() -> None:
    summary = json.loads((REPORTS_DIR / "cfo_memo_summary.json").read_text(encoding="utf-8"))
    cities = pd.read_csv(REPORTS_DIR / "cfo_city_action_plan.csv")
    scens = pd.read_csv(REPORTS_DIR / "cfo_scenario_comparison.csv")
    matrix = pd.read_csv(REPORTS_DIR / "cfo_decision_matrix.csv")
    kpis = pd.read_csv(REPORTS_DIR / "cfo_kpi_scorecard.csv")
    ev = pd.read_csv(REPORTS_DIR / "cfo_evidence_register.csv")

    assert summary["version"] == "1.1"
    assert len(cities) == 4
    assert int(cities["night_orders"].sum()) == 29343
    assert int(cities["store_nights"].sum()) == 896
    assert abs(float(cities["fixed_store_costs_inr"].sum()) - 2060800.0) < 0.01
    assert abs(float(cities["cm_after_fixed_a_inr"].sum()) - (-631513.43)) < 0.1
    assert abs(float(cities["cm_after_fixed_b_inr"].sum()) - (-714893.05)) < 0.1
    assert abs(float(cities["cm_after_fixed_c_inr"].sum()) - (-1010511.71)) < 0.1

    s0 = scens.iloc[0]
    assert abs(float(s0["cm_after_fixed_inr"]) - (-631513.43)) < 0.05
    assert abs(float(s0["be_orders_continuous"]) - 47.22) < 0.02
    assert int(s0["be_orders_rounded"]) == 48

    assert list(matrix["option_id"]) == ["A", "B", "C", "D", "E", "F", "G"]
    assert len(kpis) == 12
    assert len(ev) >= 11

    exp = summary["experiment"]
    assert exp["total_assigned"] == 42000
    assert abs(exp["orders_lift_pct"] - 14.85) < 0.05
    assert abs(exp["var_cm_diff_inr"] - (-12.48)) < 0.05


def test_sample_size_calculations_and_multiplicity_and_rounded_refs() -> None:
    # Rounded SD reference checks (from independent audit)
    assert compute_two_sided_sample_size(98.74, 5.0, alpha=0.05, power=0.80) == 6122
    assert compute_two_sided_sample_size(98.74, 5.0, alpha=0.025, power=0.80) == 7414
    assert compute_two_sided_sample_size(98.74, 10.0, alpha=0.05, power=0.80) == 1531
    assert compute_two_sided_sample_size(98.74, 10.0, alpha=0.025, power=0.80) == 1854
    assert compute_two_sided_sample_size(1.4579, 0.05, alpha=0.05, power=0.80) == 13347
    assert compute_two_sided_sample_size(1.4579, 0.05, alpha=0.025, power=0.80) == 16163

    # Full-precision control-arm SDs stored in JSON summary
    summary = json.loads((REPORTS_DIR / "cfo_memo_summary.json").read_text(encoding="utf-8"))
    ss = summary["experiment"]["sample_size_table"]
    assert len(ss) == 6

    lookup = {(r["mde"], r["alpha"]): r for r in ss}
    assert lookup[("₹5.00 / user", 0.05)]["n_per_arm"] == 6123
    assert lookup[("₹5.00 / user", 0.05)]["total_3_arms"] == 18369
    assert lookup[("₹5.00 / user", 0.05)]["feasibility_vs_42k"] == "FEASIBLE_IF_ELIGIBLE"

    assert lookup[("₹5.00 / user", 0.025)]["n_per_arm"] == 7415
    assert lookup[("₹5.00 / user", 0.025)]["total_3_arms"] == 22245
    assert lookup[("₹5.00 / user", 0.025)]["feasibility_vs_42k"] == "FEASIBLE_IF_ELIGIBLE"

    assert lookup[("₹10.00 / user", 0.05)]["n_per_arm"] == 1531
    assert lookup[("₹10.00 / user", 0.025)]["n_per_arm"] == 1854
    assert lookup[("₹10.00 / user", 0.025)]["total_3_arms"] == 5562
    assert lookup[("₹10.00 / user", 0.025)]["feasibility_vs_42k"] == "FEASIBLE_IF_ELIGIBLE"

    assert lookup[("0.05 orders / user", 0.05)]["n_per_arm"] == 13346
    assert lookup[("0.05 orders / user", 0.05)]["total_3_arms"] == 40038
    assert lookup[("0.05 orders / user", 0.05)]["feasibility_vs_42k"] == "TIGHT_CAPACITY"

    assert lookup[("0.05 orders / user", 0.025)]["n_per_arm"] == 16162
    assert lookup[("0.05 orders / user", 0.025)]["total_3_arms"] == 48486
    assert lookup[("0.05 orders / user", 0.025)]["feasibility_vs_42k"] == "EXCEEDS_42K_BASE"

    # Bonferroni strictly larger than unadjusted and 3-arm == 3 * n_per_arm
    for mde_key in ("₹5.00 / user", "₹10.00 / user", "0.05 orders / user"):
        u = lookup[(mde_key, 0.05)]
        b = lookup[(mde_key, 0.025)]
        assert b["n_per_arm"] > u["n_per_arm"]
        assert u["total_3_arms"] == 3 * u["n_per_arm"]
        assert b["total_3_arms"] == 3 * b["n_per_arm"]


def test_sample_size_invalid_inputs_rejected() -> None:
    with pytest.raises(ValueError):
        compute_two_sided_sample_size(0.0, 5.0)
    with pytest.raises(ValueError):
        compute_two_sided_sample_size(-10.0, 5.0)
    with pytest.raises(ValueError):
        compute_two_sided_sample_size(98.74, 0.0)
    with pytest.raises(ValueError):
        compute_two_sided_sample_size(98.74, 5.0, alpha=0.0)
    with pytest.raises(ValueError):
        compute_two_sided_sample_size(98.74, 5.0, alpha=1.0)
    with pytest.raises(ValueError):
        compute_two_sided_sample_size(98.74, 5.0, power=0.4)
    tbl = build_three_arm_sample_size_table(98.74, 1.4579)
    assert len(tbl) == 6


def test_decision_framework_and_document_portability() -> None:
    memo_md = (REPORTS_DIR / "cfo_memo.md").read_text(encoding="utf-8")
    app_md = (REPORTS_DIR / "cfo_memo_appendix.md").read_text(encoding="utf-8")
    summary = json.loads((REPORTS_DIR / "cfo_memo_summary.json").read_text(encoding="utf-8"))

    # Version 1.1 consistency
    assert "VERSION:** 1.1" in memo_md
    assert "Document Version:** 1.1" in app_md
    assert summary["version"] == "1.1"

    # Decision framework consistency
    assert "no ₹0 unconditional free-delivery arm" in app_md.lower()
    assert "does **not** claim a validated non-inferiority design" in app_md.lower()
    assert "UNDEFINED" in summary["experiment"]["non_inferiority_margin_status"]
    assert "does not exceed 42,000" in app_md.lower()

    # Zero absolute local paths across all generated CFO reports
    for p in REPORTS_DIR.glob("cfo_*"):
        if p.suffix in (".md", ".csv", ".json", ".html"):
            txt = p.read_text(encoding="utf-8")
            assert "file:///" not in txt, f"Found file:/// in {p.name}"
            assert "C:\\Users" not in txt, f"Found C:\\Users in {p.name}"
            assert "c:/Users" not in txt, f"Found c:/Users in {p.name}"


def test_cfo_memo_api_endpoints_and_downloads() -> None:
    c = TestClient(app)
    r_json = c.get("/api/v1/cfo-memo")
    assert r_json.status_code == 200
    body = r_json.json()
    assert body["version"] == "1.1"
    assert body["baseline"]["night_orders"] == 29343
    assert len(body["experiment"]["sample_size_table"]) == 6

    r_pdf = c.get("/api/v1/cfo-memo/export.pdf")
    assert r_pdf.status_code == 200
    assert "application/pdf" in r_pdf.headers["content-type"]
    assert r_pdf.content[:4] == b"%PDF"

    r_md = c.get("/api/v1/cfo-memo/export.md")
    assert r_md.status_code == 200
    assert "Selective Continue & Restructure" in r_md.text
    assert "file:///" not in r_md.text

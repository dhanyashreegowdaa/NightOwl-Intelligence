"""Phase 8C Final Quality Gate regression tests.

Covers:
- All 9 corrected original holdout routing failures (as regression tests).
- Explicit monthly granularity caveat on H-02 and churn/elasticity caveat on H-07.
- Structured semantic binding verification (wrong metric, city, period, scenario, evidence ID).
- Post-synthesis sentence-level scope & scenario binding mismatch rejection.
- Preservation of original frozen holdout baseline (13/22 = 59.09%).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.research.claim_verifier import (
    verify_post_synthesis_narrative,
    verify_structured_claim_binding,
)
from src.research.orchestrator import run_research_query
from src.research.schemas import ClaimItem, EvidenceRecord


@pytest.mark.parametrize(
    "question,expected_intent",
    [
        ("Are midnight-to-4am orders currently profitable for Zippto?", "financial_performance"),
        ("Break down why late-night deliveries lose money every month.", "financial_performance"),
        ("If order volume stays flat, can pricing and cost tweaks reach break even?", "optimizer_locked_volume"),
        ("Is it safe to assume 0% churn after reinstating a Rs 25 night fee?", "experiment_analysis"),
        ("Do next-week order projections cover fixed dark-store expenses?", "forecast_analysis"),
        ("Project two-week late-night volume and show risks.", "forecast_analysis"),
        ("Which break-even option hurts least in the worst downside scenario?", "stress_test_comparison"),
        ("What happens to contribution if we keep 10 hubs across all 4 cities?", "store_portfolio"),
        ("Should leadership scale up Night Owl across more markets right now?", "executive_synthesis"),
    ],
)
def test_nine_corrected_regression_questions(question: str, expected_intent: str) -> None:
    res = run_research_query(question)
    assert res.status == "COMPLETED"
    assert res.intent == expected_intent
    assert all(c.verified for c in res.key_findings)


def test_h02_monthly_and_h07_churn_and_h05_locked_volume_caveats() -> None:
    r_h02 = run_research_query("Break down why late-night deliveries lose money every month.")
    assert any("56 operating nights" in lim for lim in r_h02.limitations)

    r_h05 = run_research_query("If order volume stays flat, can pricing and cost tweaks reach break even?")
    assert "locked" in r_h05.direct_answer.lower()
    assert r_h05.scope.horizon_days in (7, 14)

    r_h07 = run_research_query("Is it safe to assume 0% churn after reinstating a Rs 25 night fee?")
    joined = " ".join(r_h07.limitations).lower()
    assert "elasticity" in joined and "guarantee" in joined


def test_structured_claim_binding_catches_all_mismatches() -> None:
    ev = EvidenceRecord(
        evidence_id="EV-BIND-001",
        source_type="duckdb_table",
        source_name="City Night Orders",
        source_location="data/processed/nightowl.duckdb",
        metric_id="night_orders",
        metric_value=10070,
        unit="orders",
        scope="Bengaluru",
        observation_period="2026-09-28 to 2026-11-22 IST",
        refund_scenario="A",
        executed_query_or_tool="get_city_profitability",
        generated_at="2026-12-23T10:00:00+00:00",
    )
    good = ClaimItem(
        claim_id="C-OK",
        label="Bengaluru Night Orders",
        metric_id="night_orders",
        value=10070,
        display_value="10,070",
        unit="orders",
        scope="Bengaluru",
        period="2026-09-28 to 2026-11-22 IST",
        scenario="A",
        evidence_ids=["EV-BIND-001"],
        interpretation_type="VERIFIED_HISTORICAL",
    )
    ok, _ = verify_structured_claim_binding(good, ev)
    assert ok

    # 1. Wrong metric_id with identical number
    ok_m, note_m = verify_structured_claim_binding(good.model_copy(update={"metric_id": "day_orders"}), ev)
    assert not ok_m and "metric" in note_m.lower()

    # 2. Wrong city scope with identical number
    ok_c, note_c = verify_structured_claim_binding(good.model_copy(update={"scope": "Mumbai"}), ev)
    assert not ok_c and "scope" in note_c.lower()

    # 3. Wrong observation period
    ok_p, note_p = verify_structured_claim_binding(good.model_copy(update={"period": "2026-08-03 to 2026-11-22 IST"}), ev)
    assert not ok_p and "period" in note_p.lower()

    # 4. Wrong refund scenario
    ok_s, note_s = verify_structured_claim_binding(good.model_copy(update={"scenario": "C"}), ev)
    assert not ok_s and "scenario" in note_s.lower()

    # 5. Sentence-level post-synthesis binding check rejects Bengaluru number attributed to Hyderabad or Scenario C
    ok_n1, _, fails_n1 = verify_post_synthesis_narrative(
        text="Hyderabad recorded 10,070 night orders [EV-BIND-001].",
        claims=[good],
        evidence=[ev],
        fallback_text="FALLBACK",
    )
    assert not ok_n1 and any("scope binding mismatch" in f.lower() for f in fails_n1)

    ok_n2, _, fails_n2 = verify_post_synthesis_narrative(
        text="Under Scenario C, Bengaluru recorded 10,070 night orders [EV-BIND-001].",
        claims=[good],
        evidence=[ev],
        fallback_text="FALLBACK",
    )
    assert not ok_n2 and any("scenario binding mismatch" in f.lower() for f in fails_n2)


def test_original_frozen_holdout_baseline_preserved() -> None:
    p = Path("reports/research_holdout_evaluation.json")
    assert p.exists()
    data = json.loads(p.read_text(encoding="utf-8"))
    assert data["total_cases"] == 22
    assert data["passed_cases"] == 13
    assert data["pass_rate_pct"] == pytest.approx(59.09, abs=0.05)

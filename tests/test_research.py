"""Functional & integration tests for Phase 8C Research Intelligence."""

from __future__ import annotations

from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.research.claim_verifier import format_inr_safe, verify_numeric_claim
from src.research.evidence import get_evidence_by_id
from src.research.orchestrator import get_starter_questions, run_research_query
from src.research.providers import synthesize_narrative_with_provider
from src.research.schemas import ConversationTurn, ResearchScope
from src.research.tool_registry import TOOL_REGISTRY, execute_tool


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def test_tool_registry_and_argument_validation() -> None:
    assert len(TOOL_REGISTRY) >= 21
    # Unknown tool is strictly blocked
    out, rec = execute_tool("run_arbitrary_shell", {"cmd": "dir"})
    assert out is None
    assert rec.status == "BLOCKED"

    # Valid tool returns verified structure
    out2, rec2 = execute_tool("get_overview_metrics", {"refund_scenario": "A"})
    assert rec2.status == "SUCCESS"
    assert out2 is not None
    assert out2["kpis"]["night_orders"] == 29343


def test_historical_financial_and_all_12_official_questions() -> None:
    res = run_research_query("Is night delivery financially viable?")
    assert res.status == "COMPLETED"
    assert res.classification == "VERIFIED_HISTORICAL"
    assert len(res.charts) == 1
    assert res.charts[0].unit == "INR"
    assert all(c.verified for c in res.key_findings)
    # Evidence IDs resolve cleanly in provenance store
    for ev in res.evidence:
        assert get_evidence_by_id(ev.evidence_id) is not None

    # All 12 official business questions execute and succeed
    for i in range(1, 13):
        qr = run_research_query(f"Show official Q{i}")
        assert qr.status == "COMPLETED"
        assert qr.intent == "official_business_questions"
        assert len(qr.evidence) >= 1


def test_locked_volume_optimization_and_portfolio_and_forecast() -> None:
    res_lv = run_research_query("Can we break even without increasing order volume?")
    assert res_lv.status == "COMPLETED"
    assert res_lv.intent == "optimizer_locked_volume"
    assert res_lv.classification == "LOCAL_OPTIMIZATION"
    assert "locked" in res_lv.direct_answer.lower()
    assert "SLSQP" in " ".join(res_lv.limitations)

    res_pf = run_research_query("Compare a ten-store selective hub model with an eight-store core metro model.")
    assert res_pf.status == "COMPLETED"
    assert res_pf.intent == "store_portfolio"
    assert "loss-making" in res_pf.direct_answer.lower()
    assert len(res_pf.charts) == 1

    res_fc = run_research_query("What is the forecast downside exposure and can demand absorb fixed costs?")
    assert res_fc.status == "COMPLETED"
    assert res_fc.intent == "forecast_analysis"
    assert "2026-11-22" in res_fc.executive_assessment


def test_follow_up_context_and_unsupported_handling() -> None:
    ctx = [ConversationTurn(question="Compare night profitability in Bengaluru", intent="city_comparison", scope=ResearchScope(city="Bengaluru", refund_scenario="A"))]
    fu = run_research_query("What about under Scenario C?", context=ctx)
    assert fu.status == "COMPLETED"
    assert fu.scope.city == "Bengaluru"
    assert fu.scope.refund_scenario == "C"

    uns = run_research_query("What is the weather in Mumbai tomorrow?")
    assert uns.status == "UNSUPPORTED"
    assert uns.execution.total_tool_calls == 0


def test_claim_verifier_catches_bad_values_signs_units_and_negative_zero() -> None:
    assert format_inr_safe(-0.002) == "₹0.00"
    assert format_inr_safe(-631513.43) == "−₹6,31,513.43"

    ok, _ = verify_numeric_claim(100.0, 100.02, unit="INR", ref_unit="INR", evidence_ids=["EV-1"], available_evidence_ids={"EV-1"})
    assert ok is True

    bad_sign, note_s = verify_numeric_claim(500.0, -500.0, evidence_ids=["EV-1"], available_evidence_ids={"EV-1"})
    assert not bad_sign and "sign" in note_s.lower()

    bad_unit, note_u = verify_numeric_claim(100.0, 100.0, unit="%", ref_unit="INR", evidence_ids=["EV-1"], available_evidence_ids={"EV-1"})
    assert not bad_unit and "unit" in note_u.lower()

    bad_ev, note_e = verify_numeric_claim(100.0, 100.0, evidence_ids=["EV-FAKE"], available_evidence_ids={"EV-1"})
    assert not bad_ev and "unresolved" in note_e.lower()


def test_provider_missing_key_and_timeout_fallback() -> None:
    with patch.dict("os.environ", {"RESEARCH_PROVIDER": "openai_compatible", "RESEARCH_API_KEY": ""}, clear=False):
        txt, _, mode, _, _, warn = synthesize_narrative_with_provider(
            question="Test",
            verified_facts_text="CM: -631513.43",
            default_assessment="Fallback text.",
            default_implications=["Check density."],
        )
        assert mode == "Provider unavailable — local fallback"
        assert txt == "Fallback text."
        assert warn is not None and "RESEARCH_API_KEY" in warn

    with patch.dict("os.environ", {"RESEARCH_PROVIDER": "openai_compatible", "RESEARCH_API_KEY": "sk-test-mock-key-12345"}, clear=False):
        with patch("src.research.providers.httpx.Client.post", side_effect=httpx.TimeoutException("timeout")):
            txt, _, mode, _, _, warn = synthesize_narrative_with_provider(
                question="Test",
                verified_facts_text="CM: -631513.43",
                default_assessment="Timeout fallback.",
                default_implications=[],
            )
            assert mode == "Provider unavailable — local fallback"
            assert txt == "Timeout fallback."
            assert "timed out" in (warn or "").lower()


def test_research_api_endpoints_and_exports(client: TestClient) -> None:
    assert client.get("/api/v1/research/capabilities").status_code == 200
    assert client.get("/api/v1/research/health").status_code == 200
    sq = client.get("/api/v1/research/starter-questions")
    assert sq.status_code == 200
    assert len(sq.json()["questions"]) == len(get_starter_questions())

    rq = client.post("/api/v1/research/query", json={"question": "Is night delivery financially viable?", "refund_scenario": "A"})
    assert rq.status_code == 200
    payload = rq.json()
    assert payload["status"] == "COMPLETED"
    ev_id = payload["evidence"][0]["evidence_id"]
    assert client.get(f"/api/v1/research/evidence/{ev_id}").status_code == 200
    assert client.get("/api/v1/research/evidence/EV-DOES-NOT-EXIST").status_code == 404

    # Exports (Markdown, CSV, JSON)
    for fmt, ct in (("markdown", "text/markdown"), ("csv", "text/csv"), ("json", "application/json")):
        rexp = client.post("/api/v1/research/export", json={"format": fmt, "response": payload})
        assert rexp.status_code == 200
        assert ct in rexp.headers["content-type"]

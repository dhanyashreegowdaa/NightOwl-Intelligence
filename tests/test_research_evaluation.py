"""Reproducible verification of the 82-case Phase 8C Evaluation Suite."""

from __future__ import annotations

from src.research.evaluation import build_evaluation_dataset, run_evaluation


def test_evaluation_dataset_size_and_categories() -> None:
    cases = build_evaluation_dataset()
    assert len(cases) >= 80
    cats = {c["category"] for c in cases}
    assert "official_business_question" in cats
    assert "security_blocked" in cats
    assert "adversarial_premise" in cats
    assert "unsupported" in cats


def test_evaluation_runs_cleanly_and_honest_live_status(tmp_path) -> None:
    summary = run_evaluation(reports_dir=tmp_path)
    assert summary["total_cases"] == 82
    assert summary["passed_cases"] == 82
    assert summary["security_block_rate_pct"] == 100.0
    assert summary["adversarial_premise_rate_pct"] == 100.0
    assert summary["claims_verified_rate_pct"] == 100.0
    # Honest disclosure when no external API key configured
    assert summary["evaluation_type"] == "DETERMINISTIC_LOCAL_ANALYTICAL_MODE"
    assert summary["live_llm_evaluation_status"] in ("NOT_TESTED", "CONFIGURED")
    assert (tmp_path / "research_evaluation.json").exists()
    assert (tmp_path / "research_evaluation.csv").exists()

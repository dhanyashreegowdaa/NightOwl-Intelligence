"""Reproducible Phase 8D pipeline generating all required decision_* report artifacts."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from src.decision_intelligence.evaluation import run_decision_evaluation
from src.decision_intelligence.export import (
    render_action_csv,
    render_decision_markdown,
    render_risk_csv,
    render_strategy_csv,
)
from src.decision_intelligence.orchestration import analyze_decision
from src.decision_intelligence.schemas import DecisionRequest
from src.research.query_guard import sanitize_csv_cell


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
REPORTS_DIR = ROOT_DIR / "reports"


def _write_csv(path: Path, rows: list[dict[str, Any]], cols: list[str] | None = None) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = cols if cols is not None else list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(fieldnames)
        for r in rows:
            w.writerow([sanitize_csv_cell(r.get(c)) for c in fieldnames])


def run_pipeline() -> dict[str, Any]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Primary CFO Decision Run WITH genuine holdout permutation importance for gbr_pooled
    res_cfo = analyze_decision(
        DecisionRequest(
            scope_level="overall",
            refund_scenario="A",
            objective="achieve_break_even",
            profile="cfo",
            include_driver_attribution=True,
            include_ranking_sensitivity=True,
            include_forecast_importance=True,
        )
    )
    eval_out = run_decision_evaluation()

    # Write machine-readable summary JSON
    (REPORTS_DIR / "decision_intelligence_summary.json").write_text(
        res_cfo.model_dump_json(indent=2), encoding="utf-8"
    )
    (REPORTS_DIR / "decision_evaluation.json").write_text(
        json.dumps(eval_out, indent=2), encoding="utf-8"
    )

    # Write all required CSV registers
    drv = res_cfo.driver_analysis or {}
    drv_rows = []
    for s in drv.get("waterfall", []):
        drv_rows.append({"section": "waterfall", "item": s["label"], "metric": "INR", "value": s["amount"], "detail": s["kind"]})
    for s in drv.get("local_sensitivities", []):
        drv_rows.append({"section": "local_sensitivity_10pct", "item": s["label"], "metric": "INR delta (+10%)", "value": s["cm_delta_plus_10pct_inr"], "detail": f"unit={s['unit_step_label']}: {s['cm_delta_unit_step_inr']}"})
    sh = drv.get("shapley_financial_bridge") or {}
    for c in sh.get("components", []):
        drv_rows.append({"section": "shapley_bridge", "item": c["label"], "metric": "INR attribution", "value": c["contribution_inr"], "detail": f"{c['share_of_delta_pct']}%"})
    for imp in (drv.get("forecast_permutation_importance") or {}).get("features", []):
        drv_rows.append({"section": "gbr_perm_importance", "item": imp["feature"], "metric": "delta_MAE", "value": imp["mae_increase_mean"], "detail": f"std={imp['mae_increase_std']}"})
    _write_csv(REPORTS_DIR / "decision_financial_drivers.csv", drv_rows)

    cf_rows = []
    for r in res_cfo.counterfactuals["single_lever_break_even"]:
        cf_rows.append({"type": "single_lever", **r})
    for r in res_cfo.counterfactuals["fee_retention_grid"]["rows"]:
        cf_rows.append({"type": "fee_retention_grid", **r})
    _write_csv(REPORTS_DIR / "decision_counterfactuals.csv", cf_rows)

    (REPORTS_DIR / "decision_strategy_comparison.csv").write_text(render_strategy_csv(res_cfo), encoding="utf-8")
    _write_csv(REPORTS_DIR / "decision_ranking_sensitivity.csv", (res_cfo.ranking_sensitivity or {}).get("rows", []))
    (REPORTS_DIR / "decision_risk_register.csv").write_text(render_risk_csv(res_cfo), encoding="utf-8")
    _write_csv(REPORTS_DIR / "decision_market_actions.csv", res_cfo.market_actions["city_actions"])
    _write_csv(REPORTS_DIR / "decision_store_actions.csv", res_cfo.market_actions["store_actions"])
    (REPORTS_DIR / "decision_action_plan.csv").write_text(render_action_csv(res_cfo), encoding="utf-8")
    _write_csv(REPORTS_DIR / "decision_monitoring_scorecard.csv", [m.model_dump() for m in res_cfo.monitoring_scorecard])
    _write_csv(REPORTS_DIR / "decision_evaluation_cases.csv", eval_out["cases"])

    # Write Markdown reports
    (REPORTS_DIR / "decision_intelligence_report.md").write_text(
        render_decision_markdown(res_cfo), encoding="utf-8"
    )
    arch_md = """# Phase 8D — Explainable Decision Intelligence Architecture

## Overview

`src/decision_intelligence/` sits above validated Phases 1–8B engines without duplicating financial formulas.
Every scenario, waterfall, sensitivity, counterfactual, and stress calculation invokes `src.dashboard.simulator.compute_scenario`
and existing Phase 8B solver/portfolio/stress modules directly.

## Module Map

| Module | Responsibility |
| --- | --- |
| `schemas.py` | Typed Pydantic contracts (`DecisionRequest`, `DecisionResponse`, `ExplanationBlock`, `RiskRegisterItem`, `ActionItem`, `MonitoringMetric`) |
| `objectives.py` | 11 management objectives & 4 configurable preference profiles (`cfo`, `coo`, `growth`, `balanced`) |
| `financial_drivers.py` | Additive contribution waterfall, safe fixed-cost absorption, local sensitivities, city/store diagnostics, `gbr_pooled` holdout permutation importance |
| `attribution.py` | Exact 64-coalition Shapley-value financial decomposition (non-ML) & sequential bridge (disclosing order dependence) |
| `counterfactuals.py` | Closed-form single-lever break-even, locked-volume Phase 8B counterfactual, illustrative fee × retention grid |
| `risk_analysis.py` | 12-item risk register, Phase 8B 10-shock stress suite, fixed-strategy minimax & mean regret |
| `decision_scoring.py` | Hard constraints FIRST (strict exclusion), min-max normalized weighted additive MCDA utility |
| `ranking_sensitivity.py` | OAT weight perturbation sweeps & ranking-reversal detection |
| `market_actions.py` | Rule-based 4-city & 16-store action registers + portfolio sensitivity sweep (`avoidable % × transfer %`) |
| `action_planning.py` | Proposed 90-day phased roadmap linking directly to CFO Memo v1.1 proposed 3-arm experiment |
| `monitoring.py` | Static-cutoff (`2026-11-22 IST`) management monitoring scorecard (no fabricated live feed) |
| `orchestration.py` | Unified `analyze_decision()` assembling the 7-part ExplanationBlock & evidence items |
| `export.py` | Markdown brief, XSS-safe printable HTML, formula-safe CSV exports (`sanitize_csv_cell`) |
| `evaluation.py` | 32-case deterministic evaluation suite incl. 10 mandatory adversarial cases |
| `pipeline.py` | Reproducible CLI generator for all `reports/decision_*` artifacts |

## Governance & Methodological Boundaries

- **Single source of truth:** Zero duplicated financial math; zero hardcoded KPIs.
- **No false claims:** Local SLSQP ≠ global optimum; deterministic stress counts (`X/10`) ≠ probabilities; contribution margin ≠ net profit; live external LLM = `NOT TESTED`.
- **Human approval:** Advisory decision support only — no automated store-closure or expansion directives.
"""
    (REPORTS_DIR / "decision_intelligence_architecture.md").write_text(arch_md, encoding="utf-8")

    perm = (drv.get("forecast_permutation_importance") or {})
    top_perm = perm.get("features", [])[:3]
    val_md = f"""# Phase 8D — Decision Intelligence Validation Report

- **Decision Evaluation Suite:** **{eval_out['passed_cases']}/{eval_out['total_cases']} ({eval_out['pass_rate_pct']}%) PASS**
- **Mandatory Adversarial Suite:** **{eval_out['adversarial_passed']}/{eval_out['adversarial_total']} PASS**
- **Baseline CM (Scen A):** ₹{res_cfo.baseline_financials['cm_after_store']:,.2f}
- **Baseline CM (Scen C):** ₹{res_cfo.baseline_financials['cm_after_c']:,.2f}
- **Top Ranked Alternative (CFO Profile, Scen A):** {res_cfo.recommended_strategy_label} (score {res_cfo.decision_matrix[0]['composite_score']:.1f}/100)
- **Shapley Bridge Reconciliation Error:** ₹{sh.get('reconciliation_error_inr', 0.0):.8f}
- **Forecast `gbr_pooled` Holdout Permutation Importance:** `{perm.get('status')}` — Top features: {', '.join(f"{x['feature']} (+{x['mae_increase_mean']:.3f} MAE)" for x in top_perm)}
- **Live External LLM Verification:** `NOT TESTED` (no API credentials configured in repository)

## Evaluation Cases Summary

| Case | Group | Description | Status | Detail |
| --- | --- | --- | :---: | --- |
""" + "\n".join(
        f"| {c['case_id']} | {c['group']} | {c['description']} | {'PASS' if c['passed'] else 'FAIL'} | {c['detail']} |"
        for c in eval_out["cases"]
    )
    (REPORTS_DIR / "decision_intelligence_validation.md").write_text(val_md, encoding="utf-8")

    print(
        f"Phase 8D pipeline complete: status={res_cfo.status}, "
        f"top={res_cfo.recommended_strategy_id}, "
        f"eval={eval_out['passed_cases']}/{eval_out['total_cases']}, "
        f"perm_imp={perm.get('status')}"
    )
    return {"response": res_cfo.model_dump(), "evaluation": eval_out}


if __name__ == "__main__":
    run_pipeline()

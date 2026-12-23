# Phase 8D — Explainable Decision Intelligence Architecture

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

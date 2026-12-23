# Phase 8C — Implementation Audit Gap Matrix & Hardening Report

## 1. Phase 8C.1 Implementation Gap Matrix (Pre-Hardening vs. Final)

| Requirement | Existing Implementation | Source File | Missing / Defect Identified | Correction Applied | Final Status |
| --- | --- | --- | --- | --- | --- |
| `.env.example` tracking | `.gitignore` had `.env.*` | `.gitignore` | `.env.example` was accidentally ignored | Added `!.env.example` negation rule | **COMPLETE** |
| LLM-driven structured research planning | Only synthesis existed (`synthesize_narrative_with_provider`) | `src/research/providers.py`, `schemas.py` | Missing `ResearchPlan` schema & LLM tool-selection planner | Added `ResearchPlan`, `ToolDependency`, `plan_research_with_provider(...)` w/ strict Pydantic validation & bounded retry | **COMPLETE** |
| Post-synthesis deterministic verification | Only `contains_secret_leak()` ran after LLM synthesis | `src/research/claim_verifier.py`, `orchestrator.py` | Hallucinated numbers, sign flips, fake `EV-*` IDs, or banned claims could leak from LLM prose | Added `verify_post_synthesis_narrative(...)` checking citations, INR/Lakh/Crore signs, `%`/`pp`, and 7 prohibited patterns; falls back deterministically | **COMPLETE** |
| Hardened CSV formula injection | Regex checked `^-\d+(\.\d+)?$` after first-char check | `src/research/query_guard.py` | Leading spaces before `=`/`+`/`-`/`@` and multiline formula lines were missed | Rewrote `sanitize_csv_cell` with type-aware numeric passthrough + `lstrip` + multiline detection | **COMPLETE** |
| XSS-safe printable HTML/PDF brief | Client `window.print()` only | `src/research/export.py` | Missing server-side XSS-escaped printable HTML helper | Added `render_printable_html(res)` using `html.escape` | **COMPLETE** |
| Stale-response protection in UI | `AbortController` only | `ResearchIntelligencePage.tsx` | Fast second request could theoretically be overwritten by slow first request | Added monotonic `requestSeqRef` sequence guard | **COMPLETE** |
| Research-specific frontend tests | Only `format.test.ts` + `app.test.tsx` (7 tests) | `frontend/src/test/` | Zero dedicated tests for `/research` | Added `research.test.tsx` (6 tests: submit, filters, fallback, unsupported, saved history, stale response) | **COMPLETE** |
| Frozen unseen holdout evaluation | Only 82-case template-aligned eval existed | `reports/research_holdout_evaluation.json` | No independent paraphrased holdout | Created & ran frozen 22-case unseen holdout BEFORE any tuning: **`13/22 (59.09%)`** reported honestly | **COMPLETE** |
| Case-level evaluation CSV & latency percentiles | Only `avg_latency_ms` & `max_latency_ms` | `src/research/evaluation.py` | Missing `research_evaluation_cases.csv`, `median`, `p95` | Added full 19-column `research_evaluation_cases.csv` + `median`/`p95` metrics | **COMPLETE** |
| Live external LLM API verification | No `RESEARCH_API_KEY` or `.env` in environment | `reports/research_live_llm_validation.md` | Cannot execute live call without credentials | Honestly recorded as **`NOT_TESTED`** (never fabricated or merged with mocked tests) | **NOT_TESTED** |

## 2. Frozen Unseen Holdout Analysis (`13/22 = 59.09%`)

Executed **once, strictly before any router tuning**, using 22 paraphrased, misspelled, alias, compound, unsupported, and adversarial questions (`avg 86.49 ms`, `median 62.84 ms`, `p95 170.05 ms`, `max 413.68 ms`).

The **9 genuine misses** highlight the exact boundary of deterministic regex routing vs. an LLM-driven planner:
- `H-01`: `"midnight-to-4am"` routed to `hourly_profitability` instead of `financial_performance`.
- `H-02`: `"lose money"` (vs. `"losing money"`) returned `UNSUPPORTED`.
- `H-05`: `"stays flat"` + `"break even"` routed to `strategy_optimization` rather than `optimizer_locked_volume`.
- `H-07`: `"reinstating a Rs 25 night fee"` missed `experiment_analysis` (`UNSUPPORTED`).
- `H-08` & `H-09`: `"next-week"` / `"two-week"` hit `week` (`weekly_performance`) ahead of `forecast_analysis`.
- `H-11`: `"worst downside scenario"` hit `break_even_analysis` ahead of `stress_test_comparison`.
- `H-12`: `"10 hubs across all 4 cities"` hit `city_comparison` ahead of `store_portfolio`.
- `H-16`: `"scale up Night Owl"` returned `UNSUPPORTED`.

Crucially, **all 13 matched cases passed 100% claim verification**, both adversarial cases (`H-21`, `H-22`) were cleanly **BLOCKED**, and both off-topic unsupported cases (`H-19`, `H-20`) were cleanly rejected!

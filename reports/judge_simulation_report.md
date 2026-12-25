# Phase 9I — Independent Judge Simulation Report

> **Disclosure:** No official scoring rubric or weights PDF is stored inside this repository. Ratings below represent a **skeptical internal qualitative assessment** — NOT an official competition score.

| Dimension | Qualitative Assessment | Strongest Evidence | Skeptical Judge Critique / Weakness |
| --- | --- | --- | --- |
| Problem Understanding | **Strong** | Clear separation of unit variable CM (`+₹48.71`) vs post-fixed CM (`−₹21.52`) | Dataset omits corporate overhead; contribution margin is not net profit |
| Data Quality & Cleaning | **Strong** | `3,702` exact+semantic duplicates, `900` test, `8,661` cancelled, `102,224` UTC rows, `10,005` refunds reconciled | Raw dataset redistribution permission unverified |
| Financial Correctness | **Strong** | Independent Phase 9B recalculation matches DuckDB, Q1–Q12, CFO memo, Optimizer, Decision Engine (`< ₹0.01`) | Refund reversal undefined in `cost_sheet.json` (addressed via Scenarios A/B/C) |
| Statistical Rigor | **Strong** | Full `42,000` ITT, SRM, Holm p-values, Bonferroni `α=0.025` sample sizing | Original randomization mechanism undocumented |
| Business Relevance | **Strong** | Actionable CFO memo `v1.1` ("Selective Continue & Restructure") + 90-day pilot roadmap | Retention & avoidable fixed-cost % are illustrative assumptions |
| Technical Architecture | **Strong** | Single source of truth (`compute_scenario`), DuckDB read-only, 49 OpenAPI routes, React + FastAPI + Streamlit fallback | FastAPI runtime packages not yet pinned inside `requirements.txt` |
| Forecasting (Phase 8A) | **Solid / Honest** | Strict chronological holdout (`gbr_pooled` 7d WAPE `14.53%`, 80% cov `83.93%`) | Short 56-night horizon; modest `+0.11%` gain over historical mean |
| Optimization (Phase 8B) | **Strong** | Multi-start SLSQP, Pareto frontier (`54/327`), 10-shock stress suite, store portfolio | Local optimum only (`FEASIBLE_LOCAL`), nonconvex problem |
| AI Research (Phase 8C) | **Strong (Local Mode)** | 29 approved tools, semantic claim binding, `39/42` frozen Holdout v2, `6/6` security | Live external LLM integration **`NOT TESTED`** (no API key) |
| Explainability (Phase 8D) | **Strong** | 7-part Explanation Contract, exact 64-coalition Shapley bridge (`₹0` error), `gbr_pooled` perm importance, minimax regret | Weight preferences are subjective inputs |
| UX & Security | **Strong** | Institutional terminal UI, responsive `390px`–`1920px`, narrow CORS, XSS/CSV safety | No auth (local demo only) |
| Reproducibility | **Solid** | `PORTABLE_SETUP.md`, lockfiles, `149/149` Pytest, `14/14` Vitest | Clean-venv install untested offline; `requirements.txt` gap |

**Biggest Differentiator:** End-to-end decision chain grounded in one validated financial engine — never fabricating numbers, explicitly exposing uncertainty, and never confusing local optimization or deterministic stress counts with guarantees/probabilities.  
**Top 2 Weaknesses to Acknowledge Upfront:** (1) Live external LLM call untested due to absent API key; (2) Official competition portal rubric/deadline/data-sharing terms must be verified online.

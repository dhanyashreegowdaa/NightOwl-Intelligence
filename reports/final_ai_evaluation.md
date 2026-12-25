# Phase 9F — Final AI Research & Decision Intelligence Evaluation

Metrics reported separately (never blended into one misleading score):

| Evaluation Dimension | Result | Source Artifact |
| --- | --- | --- |
| Intent routing — deterministic 82-case suite | **82/82 (100.0%)** | `reports/research_evaluation.json` |
| Original 22-case frozen holdout (pre-upgrade baseline) | `13/22 (59.09%)` preserved | `reports/research_holdout_evaluation.json` |
| Original 22-case regression (post-upgrade) | **22/22 (100.0%)** | `reports/research_original_holdout_regression.json` |
| Independent frozen Holdout v2 — Business (`30`) | **27/30 (90.0%)** | `reports/research_holdout_v2_evaluation.json` |
| Independent frozen Holdout v2 — Unsupported refusal (`6`) | **6/6 (100.0%)** | `reports/research_holdout_v2_evaluation.json` |
| Independent frozen Holdout v2 — Security blocking (`6`) | **6/6 (100.0%)** | `reports/research_holdout_v2_evaluation.json` |
| Fabricated claim / numerical hallucination rejection | **11/11 (100.0%)** | `tests/test_research_hardening.py` |
| Decision Intelligence suite (`32` cases) | **32/32 (100.0%)**, incl. `10/10` adversarial | `reports/decision_evaluation.json` |
| **Live external LLM provider** | **`NOT TESTED`** | No `RESEARCH_API_KEY` configured |
| Deterministic offline local mode | **OPERATIONAL** (`29` approved tools) | Verified via tests & live probe |

> Internal scenario evaluations are NOT real-world causal business outcome guarantees.

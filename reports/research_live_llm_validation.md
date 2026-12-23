# Phase 8C — Live External LLM Provider Validation

## Status: **`NOT_TESTED`**

- **Configured `RESEARCH_PROVIDER`:** `<unset>` (defaults to `local`)
- **`.env` file present:** `False`
- **`RESEARCH_API_KEY` set:** `False`

No external API credentials are present in this environment. Per competition integrity rules:

- **Zero live LLM API calls were fabricated.**
- Mocked provider tests (`tests/test_research.py` and `tests/test_research_hardening.py`) verify request shaping, `ResearchPlan` validation, unapproved tool stripping, transient retry, timeout fallback, malformed JSON fallback, and post-synthesis hallucination rejection — **these are strictly separate from live external provider verification.**
- Deterministic Local Analytical Mode evaluation (`reports/research_evaluation.json`) and Frozen Unseen Holdout (`reports/research_holdout_evaluation.json`) are reported separately.

## How to Run Live Verification Locally

1. Copy `.env.example` to `.env` (protected by `.gitignore`).
2. Set `RESEARCH_PROVIDER=openai_compatible`, `RESEARCH_MODEL`, and `RESEARCH_API_KEY` locally.
3. Restart FastAPI and run representative queries via `/research` or `POST /api/v1/research/query`.
4. Confirm `provider_mode == "AI-assisted research"`, `execution.planner_source == "llm_planner"`, and `execution.post_synthesis_verified == true`.

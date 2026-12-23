# Phase 8C — External LLM Provider Setup Guide

NightOwl Intelligence runs out-of-the-box in **Local analytical mode** (zero external API keys required, deterministic routing over validated engines).

To enable optional LLM-assisted narrative synthesis over verified facts:

1. Copy `.env.example` to `.env` (never commit `.env`).
2. Configure:
   ```env
   RESEARCH_PROVIDER=openai_compatible
   RESEARCH_MODEL=gpt-4o-mini
   RESEARCH_API_KEY=<your-key>
   RESEARCH_BASE_URL=https://api.openai.com/v1
   RESEARCH_TIMEOUT_SECONDS=30
   RESEARCH_MAX_TOOL_CALLS=8
   ```
3. Restart FastAPI. `/api/v1/research/capabilities` will switch to `"AI-assisted research"`.

## Failure & Fallback Behavior

- Missing `RESEARCH_API_KEY` → `"Provider unavailable — local fallback"` (zero crashes).
- HTTP 401/429/500, timeout, empty output, or network failure → automatic fallback to deterministic local analytical synthesis with warning recorded in `execution.warnings`.
- Authoritative numbers remain sourced solely from verified `ClaimItem` objects and backend tools — never unverified LLM math.

## Honest Verification Status

- **Live external LLM call:** **`NOT_TESTED`** (no external API credentials configured in this environment).
- **Mocked provider fallback tests:** **PASS** (`test_provider_missing_key_and_timeout_fallback` in `tests/test_research.py`).

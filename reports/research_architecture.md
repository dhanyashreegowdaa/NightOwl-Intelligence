# Phase 8C — Research Intelligence Architecture

## Pipeline Flow

```
User Question
   │
   ▼
Security & Prompt-Injection Guard (`src/research/query_guard.py`)
   │  blocks credentials, .env/file probes, SQL mutations, external readers, PII, fabrication overrides
   ▼
Intent, Entity, Scope & Follow-Up Router (`src/research/intent_router.py`)
   │  off-topic guard + 20+ supported intents + Q1–Q12 aliases + premise-flag detection
   ▼
Approved Tool Registry (`src/research/tool_registry.py`) — 21 typed read-only tools
   │  zero duplicated financial math; invokes validated Python/DuckDB services directly
   ▼
Evidence Store (`src/research/evidence.py`)
   │  assigns portable `EV-*` provenance IDs (no absolute OS paths)
   ▼
Numerical Claim Verifier (`src/research/claim_verifier.py`)
   │  validates value, sign, unit, and evidence resolution; neutralizes `-0.00`
   ▼
Validated Visualization Builder (`src/research/visualization.py`)
   │  typed ECharts ChartSpec (no executable JS) + CSV underlying table_data
   ▼
Provider Synthesis (`src/research/providers.py`)
   │  Local analytical mode (default) OR external `openai_compatible` LLM via httpx
   ▼
Secret-Leak Defense Check + Export Renderer (`src/research/export.py`)
   │
   ▼
Research Intelligence Terminal (`frontend/src/pages/ResearchIntelligencePage.tsx`)
```

## Key Design Decisions

- **LLM is NOT the financial source of truth:** All numbers come strictly from validated DuckDB tables, `src.dashboard.simulator.compute_scenario`, Phase 8A forecasts, Phase 8B optimizer, and Phase 4 ITT summaries.
- **No arbitrary NL2SQL:** Disabled intentionally for security; approved parameterized services run read-only.
- **Zero new dependencies:** Reuses installed `httpx`, `pydantic`, `duckdb`, `scipy`, `pandas`, and React/ECharts.
- **Direct Python calls:** Zero internal HTTP round-trips between research tools and analytics services.

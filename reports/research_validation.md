# Phase 8C — Research Intelligence Validation Matrix (Final Quality Gate)

| Criterion | Status | Actual Evidence |
| --- | --- | --- |
| Original frozen 22-case holdout (preserved untouched) | **PRESERVED** | `13/22 (59.09%)`, `9/18` business (`50.0%`) in `reports/research_holdout_evaluation.json` |
| Original 22-case regression (post-fix) | **PASS** | **`22/22 (100.0%)`** (`reports/research_original_holdout_regression.json`) |
| **Frozen independent 42-case Holdout v2 (un-tuned)** | **PASS** | **`39/42 (92.86%)`** overall; **`27/30 (90.0%)`** business; `6/6` unsupported; `6/6` security (`reports/research_holdout_v2_evaluation.json`) |
| Deterministic 82-case regression suite | **PASS** | **`82/82 (100.0%)`**, `avg 89.82 ms` (`reports/research_evaluation.{json,csv}`, `research_evaluation_cases.csv`) |
| Structured semantic claim-binding verifier | **PASS** | Caught & fixed 2 real provenance bugs (`store_portfolio` & `Q1`); `test_structured_claim_binding_catches_all_mismatches` PASS |
| Post-synthesis deterministic claim verifier | **PASS** | **11/11** fabricated/hallucinated prose patterns rejected & rolled back (`test_research_hardening.py`) |
| Complete backend Pytest suite | **PASS** | **`138 passed, 0 failed`** (`34.05s`; 1 benign `StarletteDeprecationWarning`) |
| Frontend TypeScript strict check (`tsc --noEmit`) | **PASS** | `0` errors |
| Frontend Vitest suite | **PASS** | **`13/13 passed`** (`3` files, `11.15s`) |
| Frontend production build (`vite build`) | **PASS** | `dist/` built cleanly (`index.js` `299.10 kB`; ECharts chunk `1,036.34 kB`) |
| Live FastAPI queries (`H-05`, `H-07`, `H-08`, `H-12`) & exports | **PASS** | HTTP `200 OK`, `verified=True`; `markdown`, `csv`, `json` exports return `200` (PDF is browser Print-to-PDF) |
| Headless Chrome visual QA (`/research`) | **PASS** | Inspected initial, financial waterfall, Store Portfolio, mobile `500px`, and `H-05` locked-volume (`research_h05_qa_v3.png`) |
| **Live external LLM API evaluation** | **NOT TESTED** | No `RESEARCH_API_KEY` or `.env` configured (`reports/research_live_llm_validation.md`) |
| Raw dataset integrity (9/9 SHA-256 unchanged) | **PASS** | Verified by `tests/test_data_integrity.py::test_raw_files_unchanged` |

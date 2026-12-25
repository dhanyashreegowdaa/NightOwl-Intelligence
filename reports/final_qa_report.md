# Phase 9F — Final QA Report

**Execution Date:** 2026-12-25

| Suite | Exact Command | Exit Code | Result | Warnings / Notes |
| --- | --- | :---: | --- | --- |
| Backend Pytest | `.\.venv\Scripts\python.exe -m pytest tests -v` | `0` | **149 passed, 0 failed, 0 skipped** (`75.63s`) | 1 benign `StarletteDeprecationWarning` (`httpx` vs `httpx2`) |
| Frontend TypeScript | `npm run typecheck` | `0` | **PASS (0 errors)** | None |
| Frontend Vitest | `npm test` | `0` | **14 passed, 0 failed, 0 skipped** (`15.30s`, 4 files) | React Router v6 future-flag notices |
| Frontend Production Build | `npm run build` | `0` | **PASS** (`14.71s`) | Vite `echarts` chunk `1,036.34 kB` notice |
| Phase 8D Decision Eval | `reports/decision_evaluation.json` | `0` | **32/32 (100.0%)**, incl. `10/10` adversarial | Local deterministic |
| Phase 8C Deterministic Eval | `reports/research_evaluation.json` | `0` | **82/82 (100.0%)** | Local deterministic |
| Phase 8C Original Holdout (Frozen) | `reports/research_holdout_evaluation.json` | — | `13/22 (59.09%)` preserved untouched | Baseline prior to router upgrade |
| Phase 8C Original Holdout Regression | `reports/research_original_holdout_regression.json` | — | **22/22 (100.0%)** | Post-upgrade regression |
| Phase 8C Frozen Holdout v2 | `reports/research_holdout_v2_evaluation.json` | — | **39/42 (92.86%)** (`27/30` biz, `6/6` unsupp, `6/6` sec) | `3` misses logged honestly (`V2-08`, `V2-10`, `V2-26`) |
| Live External LLM Eval | No `RESEARCH_API_KEY` | — | **NOT TESTED** | Offline default mode preserved |
| Browser Visual Validation | Headless Chrome (8 captures) | `0` | Desktop `1920/1440/1366` **PASS**; P2 notes at `1024px` & `390px` | Playwright E2E not installed |

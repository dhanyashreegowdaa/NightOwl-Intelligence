# NightOwl Intelligence — Development Handover

**Branch:** `feat/phase-6c-institutional-ux`  
**Competition:** AccioJob India AI Open — Round 2 (*Data Analyst — Gen AI Build*)  
**Problem:** *Zippto Night Owl — Are late-night orders making or losing money?*  
**Data Cutoff:** `2026-11-22 IST` (static 16-week dataset: `2026-08-03` to `2026-11-22 IST`; 56 post-launch operating nights from `2026-09-28 IST`)  
**Handover Status:** Complete through **Phase 8D** (no Phase 9 started).

---

## 1. Completed Phases & Current Progress

| Phase | Scope | Key Modules / Routes | Verification Status |
| --- | --- | --- | --- |
| **Phase 1** | Environment setup & raw data profiling | `src/profile_data.py`, `reports/initial_data_audit.md` | Verified & committed (`dc8a16b`) |
| **Phase 2** | Data cleaning, IST conversion, refund reconciliation, DuckDB warehouse | `src/clean_data.py`, `src/validate_data.py`, `data/processed/nightowl.duckdb` | Verified; 9/9 raw SHA-256 unchanged |
| **Phase 3** | Unit economics, break-even, refund Scenarios A/B/C | `src/unit_economics.py`, `sql/05_break_even_analysis.sql` | Verified (`−₹631,513.43` Scen A night CM) |
| **Phase 4** | 42,000-customer ITT A/B experiment & statistical integrity | `src/experiment_analysis.py`, `sql/06–07_*.sql` | Verified (`+14.85%` orders, `−₹12.48` var CM/user) |
| **Phase 5** | Official 12 business questions & reproducible SQL | `src/business_questions.py`, `sql/business_questions/q01–q12_*.sql` | Verified |
| **Phase 6** | Streamlit fallback dashboard (preserved) | `app.py`, `pages/1–7_*.py`, `src/dashboard/simulator.py` | Preserved & passing tests |
| **Phase 6B / 6C** | Institutional React + FastAPI platform (horizontal top nav, Midnight Navy/Ivory/Champagne) | `api/`, `frontend/src/` | Verified |
| **Phase 7 & 7.1** | CFO Strategic Decision Memorandum `v1.1` & 3-page A4 PDF | `src/cfo_memo.py`, `/cfo-memo`, `reports/cfo_memo.pdf` | Verified & portable links |
| **Phase 8A** | Predictive Demand Intelligence (`gbr_pooled`, chronological backtest) | `src/forecasting/`, `/api/v1/forecast/*`, `/forecasting` | Verified (7d holdout WAPE `14.53%`) |
| **Phase 8B** | Strategic Profitability Optimizer (multi-start SLSQP, Pareto, 10-shock stress, portfolio) | `src/optimization/`, `/api/v1/optimizer/*`, `/strategy` | Verified |
| **Phase 8C + Hardening + Final Quality Gate** | Evidence-grounded Research Intelligence (semantic claim binding, frozen Holdout v2 `39/42`, security guards) | `src/research/`, `/api/v1/research/*`, `/research` | Verified (**live external LLM `NOT TESTED`**) |
| **Phase 8D** | Explainable Decision Intelligence (11 objectives, 4 profiles, exact 64-coalition Shapley bridge, `gbr_pooled` perm importance, MCDA, minimax regret, 90-day roadmap, monitoring scorecard) | `src/decision_intelligence/`, `/api/v1/decisions/*`, `/decision-intelligence`, **29** research tools | **32/32 eval PASS**, **149/149 Pytest PASS**, **14/14 Vitest PASS**, `vite build` PASS |

---

## 2. Validated Financial Reference Values

- Cleaned delivered orders (16 weeks): `316,981` | Post-launch: `173,726` (`29,343` night / `144,383` day)
- Night AOV: `₹475.08` | Day AOV: `₹575.30` | `16` night-enabled stores × `56` nights = `896` store-nights (`32.75` avg orders/sn)
- Night post-fixed CM: Scen A **`−₹631,513.43`** (`−₹21.52`/order), Scen B **`−₹714,893.05`**, Scen C **`−₹1,010,511.71`**
- Continuous break-even density: `47.22` orders/sn (`48` integer operational target)
- Regional distinction: Worst total loss = **Gurugram** (`−₹265,379.95`); worst per-order deficit = **Hyderabad** (`−₹52.14`/order); `1/16` stores contribution-positive (`SBEN01`)
- Phase 8D CFO Profile top recommendation: **`Fixed-Cost Reduction`** (`CONDITIONAL_APPROVAL`, score `87.4/100`, max regret `₹0.00`, `2/10` stress viable, human approval required)

---

## 3. Known Issues, Warnings & Honest Limitations

1. **Live external LLM verification is `NOT TESTED`:** `RESEARCH_API_KEY` is empty in local `.env` (no external provider call was executed). All deterministic local research features work offline.
2. **FastAPI dependencies missing from `requirements.txt`:** `requirements.txt` preserves original Phase 1 pins; `PORTABLE_SETUP.md` documents the exact `pip install` command for `fastapi==0.168.4`, `uvicorn==0.58.0`, `pydantic==2.14.4`, `httpx==0.29.0`, and `jinja2==3.1.6`.
3. **Benign warnings:**
   - `StarletteDeprecationWarning` (`httpx` vs `httpx2`) during `pytest`
   - React Router v6 future-flag notices in Vitest stderr
   - Vite chunk-size notice for `echarts` (`1,036.34 kB`)
4. **Non-portable path string in historical report:** `reports/frontend_transformation_report.md` mentions a local Windows user path (no credentials; kept intact as historical record).
5. **Phase 8C Holdout v2 residual misses:** `39/42` (`3` misses logged in `reports/research_holdout_v2_evaluation.json`: `V2-08`, `V2-10`, and `V2-26` whose binding bug was fixed).
6. **Methodological boundaries:** Contribution margin ≠ company-wide net profit; local SLSQP (`FEASIBLE_LOCAL`) ≠ mathematical global optimum; deterministic stress counts (`X/10`) and regret ≠ probabilities; management weights and retention/avoidability % are illustrative assumptions; static `2026-11-22 IST` cutoff (no live feed).
7. **Dataset redistribution:** `data/raw/` (`37.54 MB`) and `data/processed/` (`162.15 MB`) are **not** in Git and must be transferred securely (see `PORTABLE_SETUP.md`).

---

## 4. Remaining / Optional Next Tasks (Not Yet Started)

- **Optional before submission:** Move `fastapi`/`uvicorn`/`pydantic`/`httpx` into `requirements.txt` (if approved for clean CI installs).
- **Optional live LLM verification:** Set a private `RESEARCH_API_KEY` in local `.env` and run live provider evaluation (do **not** commit `.env`).
- **Final submission packaging:** Confirm official competition submission format/repo visibility (private vs. public) and dataset redistribution terms before making anything public.
- **GitHub push:** Run `git remote add origin <private-url>` and `git push -u origin --all` manually after reviewing this checkpoint commit.
- **Phase 9:** Not started.

---

## 5. Git Branch Layout

- `main`: initial commit (`dc8a16b`)
- `feat/phase-6b-react-frontend`: initial commit (`dc8a16b`)
- `feat/phase-6c-institutional-ux`: **active checkpoint branch** containing all work from Phase 1 through Phase 8D.

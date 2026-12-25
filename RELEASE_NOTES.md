# NightOwl Intelligence — Release Notes (`v1.0.0-rc.1`)

**Proposed Release Tag:** `v1.0.0-rc.1` (branch `feat/phase-6c-institutional-ux`)  
**Release Status:** `CONDITIONALLY READY` (pending authenticated Round 2 portal check & live link requirement confirmation).

## Highlights
- Complete executive decision-intelligence workflow over immutable Zippto Night Owl data (`340,249` raw → `316,981` cleaned delivered, `9/9` SHA-256 unchanged).
- Reconciled Scenario A/B/C unit economics (`−₹6,31,513.43` / `−₹7,14,893.05` / `−₹10,10,511.71`), `42,000` ITT experiment (`+14.85%` orders, `−₹12.48` var CM/user, `₹168.29` fee foregone/incremental order), and Q1–Q12 SQL suite.
- Demand forecasting (`gbr_pooled`, 7d holdout WAPE `14.53%`), constrained SLSQP optimizer + Pareto frontier (`54/327`), 29-tool offline-capable Research Intelligence (`57/60` frozen V4, `10/10` security), and Explainable Decision Intelligence (`32/32`, exact Shapley bridge).
- **Phase 10 Performance & Polish:** Route-level lazy loading + selective `echarts/core` cut entry JS **`344 kB → 94 kB` (−72.6%)** and ECharts **`1,036 kB → 641 kB` (−38.1%)**; true CDP mobile emulation verified **`0` horizontal overflow across all 9 viewports (`360px–1920px`)** with **`0` console errors** and **`0` failed network requests**; `Hyderabad`/`Gurugram` bubble labels cleanly separated; internal `Phase 8A–8D` UI labels removed.
- **Reproducibility & Deployment:** Pinned `requirements.txt` (incl. FastAPI/Uvicorn/Pydantic/httpx/Jinja2), `scripts/{setup,start,stop,validate}.ps1`, `Dockerfile`, `.dockerignore`, `compose.yaml`, `vite.config.ts` `preview.proxy`.

## Known Limitations
- Contribution margin ≠ company-wide net profit; local SLSQP ≠ global optimum; deterministic stress counts ≠ probabilities.
- Live external LLM (`RESEARCH_API_KEY` absent), online `pip-audit`/`npm audit`, Docker container startup, and clean-venv install remain `NOT TESTED` offline.
- Competition submission deadline verified via AccioJob public site: **December 26, 2026, 11:59 PM IST** — confirm live-link and dataset-sharing rules in the authenticated Round 2 portal.

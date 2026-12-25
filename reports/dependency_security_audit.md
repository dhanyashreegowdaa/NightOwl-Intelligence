# Phase 9E — Dependency Security Audit

- **Network vulnerability check (`npm audit`, `pip-audit`):** **NOT TESTED** (offline environment; no outbound registry access).
- **Lockfiles & Pinning Status:**
  - `frontend/package-lock.json` is committed and enforces deterministic installs via `npm ci`.
  - `requirements.txt` pins 11 core Python packages (`duckdb==2.0.1`, `numpy==2.5.5`, `pandas==3.1.2`, `pyarrow==26.0.1`, `tzdata==2026.6`, `scikit-learn==1.10.0`, `scipy==1.18.1`, `statsmodels==0.15.0`, `plotly==7.2.0`, `streamlit==1.69.0`, `pytest==9.2.0`).
  - Additional runtime packages verified in `.venv`: `fastapi==0.168.4`, `uvicorn==0.58.0`, `pydantic==2.14.4`, `httpx==0.29.0`, `jinja2==3.1.6` (documented in `PORTABLE_SETUP.md`; recommended P2 improvement: add to `requirements.txt`).
- **Action before public deployment:** Run `pip-audit` and `npm audit --omit=dev` on a networked machine and resolve any HIGH/CRITICAL advisories.

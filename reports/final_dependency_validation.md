# Phase 9.1 — Final Dependency Validation

- **AST Third-Party Import Audit (`api/` + `src/`):** `duckdb`, `fastapi`, `httpx`, `numpy`, `pandas`, `plotly`, `pydantic`, `scipy`, `sklearn`, `statsmodels`, `streamlit` (plus `uvicorn` ASGI server, `pyarrow`, `tzdata`, `jinja2`, and `pytest`).
- **`requirements.txt` Updated:** Added pinned verified versions matching `.venv` (Python `3.14.0`):
  - `fastapi==0.168.4`, `uvicorn==0.58.0`, `pydantic==2.14.4`, `httpx==0.29.0`, `jinja2==3.1.6`
  - Existing core/ML/dashboard/test pins preserved untouched.
- **Frontend Manifest:** `frontend/package.json` + `frontend/package-lock.json` intact and reproducible via `npm ci`.
- **Isolated Clean-Environment Install:** **`NOT TESTED`** (offline sandbox has no outbound PyPI/npm registry access; verified against existing `.venv` and `frontend/node_modules`).
- **Online Vulnerability Audit (`pip-audit` / `npm audit`):** **`NOT TESTED`** (offline environment).

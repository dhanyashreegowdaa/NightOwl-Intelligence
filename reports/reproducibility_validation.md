# Phase 9G — Reproducibility Validation

- **Source Root Discovery:** All analytical pipelines, FastAPI services, and Phase 9 scripts use relative paths (`Path(__file__).resolve().parent...` or `Path.cwd()`).
- **Lockfiles Present:**
  - `requirements.txt` (11 core Python pins)
  - `frontend/package-lock.json` (deterministic `npm ci` installs)
  - Runtime gap flagged honestly (**P2**): `fastapi==0.168.4`, `uvicorn==0.58.0`, `pydantic==2.14.4`, `httpx==0.29.0`, `jinja2==3.1.6` are installed in `.venv` and documented in `PORTABLE_SETUP.md`, but not yet added to `requirements.txt`.
- **Clean-Environment Test:** **NOT TESTED** (isolated clean venv network install is blocked in the offline sandbox; verified against existing `.venv` and `frontend/node_modules`).
- **Offline Local Research Mode:** **VERIFIED** (`RESEARCH_PROVIDER=local` operates with zero API key and zero network calls).
- **Rebuilding Warehouse:** Deterministic rebuild commands from `data/raw/` to `data/processed/nightowl.duckdb` are documented verbatim in `PORTABLE_SETUP.md`.

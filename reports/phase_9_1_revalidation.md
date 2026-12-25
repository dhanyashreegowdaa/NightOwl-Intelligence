# Phase 9.1 — Blocker & Dependency Revalidation

- **Python `3.14.0` / Node `v22.19.0` / DuckDB `2.0.1`:** Compatible and verified.
- **`requirements.txt`:** Complete with core + ML + FastAPI/Uvicorn/Pydantic/httpx/Jinja2 + Streamlit + Pytest pinned versions.
- **CORS:** Narrow localhost allowlist (`5173`, `4173`), `allow_credentials=False`, `GET`/`POST`.
- **Production build:** Verified cleanly (`tsc --noEmit` 0 errors, `vite build` `13.87s`).
- **Resolved blockers:** `BLK-03` (`1024×768` header clip), `BLK-04` (`requirements.txt` runtime pins), plus **new fix `BLK-10`** (`RI-12` claim observation period mismatch fixed in `src/research/orchestrator.py`).
- **Remaining open:** `BLK-01` (P1 external portal rubric/deadline/license absent from repo), `BLK-02` (true `<500px` mobile device emulation untested), `BLK-05` (live LLM / online vuln audit / clean-venv install offline untested), `BLK-06` (fresh V3 `7/10` phrasing gaps).

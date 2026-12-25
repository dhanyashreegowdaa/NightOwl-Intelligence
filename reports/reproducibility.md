# Reproducibility Guide Summary

1. Clone repo & checkout `feat/phase-6c-institutional-ux`.
2. Run `.\scripts\setup.ps1` (installs pinned `requirements.txt` including FastAPI/Uvicorn/Pydantic/httpx/Jinja2, runs `npm ci`, copies `.env.example` → `.env`).
3. Transfer `data/raw/` (9 files) securely per `PORTABLE_SETUP.md` and copy/rebuild `data/processed/nightowl.duckdb`.
4. Run `.\scripts\validate.ps1` (expected: `149` Pytest, `14` Vitest, `0` TS errors, clean Vite build).
5. Run `.\scripts\start.ps1` to launch FastAPI (`:8000`) & Vite (`:5173`).

> Offline caveat: clean-venv install & `pip-audit`/`npm audit` are `NOT TESTED` inside the offline sandbox.

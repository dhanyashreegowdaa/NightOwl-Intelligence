# Production Setup Guide (Windows PowerShell)

1. `.\scripts\setup.ps1` — creates `.venv`, installs `requirements.txt`, runs `npm ci`, creates `.env` from `.env.example`.
2. Restore `data/raw/` (9 files) and `data/processed/nightowl.duckdb` securely per `PORTABLE_SETUP.md`.
3. `.\scripts\start.ps1` — validates prerequisites/ports and launches FastAPI (`http://127.0.0.1:8000`) + Vite (`http://localhost:5173`).
4. `.\scripts\validate.ps1` — runs Pytest, TypeScript check, Vitest, and Vite production build.
5. `.\scripts\stop.ps1` — safely stops NightOwl listeners on ports `8000` and `5173` without killing unrelated processes.

Manual fallback: `.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000`, `npm --prefix frontend run dev`, or `.venv\Scripts\python.exe -m streamlit run app.py`.

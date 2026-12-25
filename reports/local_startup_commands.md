# Local Startup Commands (Windows PowerShell)

```powershell
Set-Location C:\Users\LENOVO\OneDrive\Desktop\NightOwl-Intelligence
.\.venv\Scripts\Activate.ps1

# Setup (new laptop)
.\scripts\setup.ps1

# Start dev stack (FastAPI :8000 + Vite :5173)
.\scripts\start.ps1

# Start production preview of dist/ (:4173, proxies /api -> :8000)
npm --prefix frontend run preview -- --port 4173

# Full validation (Pytest + TS + Vitest + Build)
.\scripts\validate.ps1

# Safe stop (only NightOwl uvicorn/vite listeners on 8000/5173)
.\scripts\stop.ps1

# Streamlit fallback
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Verified URLs: Frontend `http://localhost:5173` (dev) / `http://localhost:4173` (preview) · API `http://127.0.0.1:8000` · Health `http://127.0.0.1:8000/api/v1/health` · Swagger `http://127.0.0.1:8000/docs`.

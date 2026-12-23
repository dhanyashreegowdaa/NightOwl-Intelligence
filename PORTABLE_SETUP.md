# NightOwl Intelligence — Portable Setup Guide (Windows 11 / PowerShell)

Use this guide to restore and run **NightOwl Intelligence** (through **Phase 8D**) on a new Windows laptop after cloning the private GitHub repository.

---

## 1. Prerequisites

Install these tools on the new laptop:

- **Git** (latest Windows release)
- **Python 3.14.0** (verified version on source machine; Python 3.11+ recommended if recreating)
- **Node.js (LTS, v20+)** with **npm** (used with `frontend/package-lock.json`)
- **Google Chrome** or Edge (only needed for browser Print-to-PDF or headless visual checks)

---

## 2. Clone the Repository & Checkout Branch

```powershell
git clone <YOUR_PRIVATE_GITHUB_REPO_URL>
Set-Location NightOwl-Intelligence
git checkout feat/phase-6c-institutional-ux
```

---

## 3. Restore Environment Configuration (`.env`)

No real credentials are committed to Git. Create your local `.env` from the sanitized template:

```powershell
Copy-Item .env.example .env
```

Default mode is `RESEARCH_PROVIDER=local` (zero API cost, deterministic verified research engine). Leave `RESEARCH_API_KEY=` blank unless you intentionally enable an OpenAI-compatible external LLM provider. Never commit `.env`.

---

## 4. Python Virtual Environment & Dependencies

Create `.venv` and install pinned dependencies from `requirements.txt`, **plus** the FastAPI runtime dependencies verified in the source environment (which are not yet listed in `requirements.txt`):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install fastapi==0.168.4 uvicorn==0.58.0 pydantic==2.14.4 httpx==0.29.0 jinja2==3.1.6
```

Verify key packages:

```powershell
.\.venv\Scripts\python.exe -c "import duckdb, pandas, fastapi, uvicorn, pydantic, sklearn, scipy, statsmodels; print('OK')"
```

---

## 5. Frontend Dependencies

Install exact locked frontend dependencies from `frontend/package-lock.json`:

```powershell
Set-Location frontend
npm ci
Set-Location ..
```

---

## 6. Secure Dataset & Database Restoration (Required)

`data/raw/` (`37.54 MB`) and `data/processed/` (`162.15 MB`) are **intentionally excluded from Git** because `data/raw/README.md` does not explicitly grant public or repository redistribution permissions (AccioJob India AI Open Round 2 competition data).

### Separate Secure Transfer Procedure (for `data/raw/`)

1. Transfer the 9 original files from the source laptop using an encrypted private channel (e.g., encrypted USB drive, BitLocker-protected archive, password-protected 7-Zip AES-256 archive, or private encrypted cloud folder **not** connected to public links).
2. Place all 9 files in `data/raw/` **unmodified**:

| File | Approx. Size | SHA-256 Prefix (Source Verified) |
| --- | ---: | --- |
| `orders.csv` | `35.21 MB` | `edc4f4fe3445...` |
| `experiment_assignment.csv` | `1.20 MB` | `93f293de82d9...` |
| `customers.csv` | `1.12 MB` | `27f8a912c857...` |
| `cost_rider_by_hour.csv` | `<0.01 MB` | `4f8ba6517b8b...` |
| `cost_sheet.json` | `<0.01 MB` | `fc6edd8559a5...` |
| `questions.md` | `<0.01 MB` | `182127572eda...` |
| `README.md` | `<0.01 MB` | `a26302af0458...` |
| `riders.csv` | `<0.01 MB` | `08f1467ad0ae...` |
| `stores.csv` | `<0.01 MB` | `1cb786716e2d...` |

### Restore `data/processed/nightowl.duckdb` & Parquet Tables

Choose **Option A (fastest)** or **Option B (rebuild from raw)**:

- **Option A — Copy processed artifacts directly:** Securely copy `data/processed/` (`162.15 MB`, containing `nightowl.duckdb` + 27 Parquet tables) from the source laptop into `data/processed/`.
- **Option B — Rebuild deterministically from `data/raw/`:**

```powershell
.\.venv\Scripts\python.exe -m src.clean_data
.\.venv\Scripts\python.exe -m src.unit_economics
.\.venv\Scripts\python.exe -m src.experiment_analysis
.\.venv\Scripts\python.exe -m src.business_questions
.\.venv\Scripts\python.exe -m src.forecasting.pipeline
.\.venv\Scripts\python.exe -m src.optimization.pipeline
.\.venv\Scripts\python.exe -m src.decision_intelligence.pipeline
```

> Regenerating `data/processed/` requires the exact 9 original files in `data/raw/`. Never modify files inside `data/raw/`.

---

## 7. Application Startup Commands

### Option 1 — One-Click Launcher (Windows PowerShell)

```powershell
.\start_app.ps1
```

Opens two PowerShell windows:
- **Frontend UI:** `http://localhost:5173`
- **FastAPI Backend / Docs:** `http://127.0.0.1:8000` · `http://127.0.0.1:8000/docs`

### Option 2 — Manual Two-Terminal Startup

**Terminal 1 — FastAPI Backend:**

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — React / Vite Frontend:**

```powershell
Set-Location frontend
npm run dev
```

### Option 3 — Streamlit Fallback Dashboard (Preserved)

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

---

## 8. Verify Installation

```powershell
# Backend test suite (expected: 149 passed, 1 benign StarletteDeprecationWarning)
.\.venv\Scripts\python.exe -m pytest tests -v

# Frontend checks (expected: 0 TS errors, 14 passed, clean production build)
Set-Location frontend
npm run typecheck
npm test
npm run build
Set-Location ..
```

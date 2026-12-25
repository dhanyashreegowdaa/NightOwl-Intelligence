# Docker Release Validation Report - NightOwl Intelligence

**Date:** 2026-12-25  
**Docker Engine:** `29.10.2` (`linux/x86_64`) · **Docker Compose:** `v5.8.1`  
**Image:** `nightowl-intelligence-api:latest` (`1.35GB`)  
**Container:** `nightowl-intelligence-api-1` — **`Up (healthy)`**  
**Live Local URL:** `http://127.0.0.1:8000` *(single-origin React SPA + FastAPI; NOT deployed publicly)*

---

## 1. Root Cause of Docker Build Failure

1. **Primary Failure (Streamlit / `requests` / `charset-normalizer`):**  
   The original [Dockerfile](../Dockerfile) ran `pip install -r requirements.txt`, which included local-only development and fallback packages (`streamlit==1.69.0`, `plotly==7.2.0`, `pytest==9.2.0`, `jinja2==3.1.6`, `statsmodels==0.15.0`). An import audit across `api/` and `src/` proved:
   - `streamlit` and `plotly` are imported **only** by the legacy Streamlit fallback (`src/dashboard/data.py`, `src/dashboard/theme.py`).
   - `requests` is pulled in transitively **only** by `streamlit`.
   - `charset-normalizer` is pulled in transitively **only** by `requests`.
   - `statsmodels` is imported **only** by offline ETL (`src/experiment_analysis.py`), not runtime FastAPI services.
   - `jinja2` and `pytest` are never imported by runtime FastAPI services.
   Separating FastAPI runtime packages into [requirements-api.txt](../requirements-api.txt) completely removes the `streamlit -> requests -> charset-normalizer` chain from Linux container builds while keeping [requirements.txt](../requirements.txt) and the local `.venv` Streamlit fallback intact.

2. **Secondary Transient Failure During First Rebuild (`task-2099`):**  
   All Linux `cp314` wheels in `requirements-api.txt` resolved cleanly, but a brief DNS hiccup (`Failed to resolve 'files.pythonhosted.org'`) interrupted downloading `pydantic_core-2.50.5`. Dropping the redundant `pip --upgrade` (`python:3.14-slim` already ships `pip 26.3`) and adding BuildKit pip caching (`--mount=type=cache,target=/root/.cache/pip`) with `--retries 10 --timeout 60` fixed build speed and resilience (`2m39s`, exit code `0`).

---

## 2. Files Changed

- **[requirements-api.txt](../requirements-api.txt)** *(new)* — minimal pinned FastAPI runtime (`duckdb==2.0.1`, `numpy==2.5.5`, `pandas==3.1.2`, `pyarrow==26.0.1`, `tzdata==2026.6`, `scikit-learn==1.10.0`, `scipy==1.18.1`, `fastapi==0.168.4`, `uvicorn==0.58.0`, `pydantic==2.14.4`, `httpx==0.29.0`).
- **[Dockerfile](../Dockerfile)** — installs `requirements-api.txt` with BuildKit pip cache + `--retries 10 --timeout 60`; sets `HOME=/tmp`; multi-stage `node:22-slim` → `python:3.14-slim`.
- **[compose.yaml](../compose.yaml)** — sets `HOME=/tmp`, `RESEARCH_PROVIDER=local`, `read_only: true` root filesystem, `tmpfs: /tmp`, and read-only DuckDB bind mount `./data/processed:/app/data/processed:ro`.
- Unchanged: `requirements.txt`, local `.venv`, Streamlit fallback, `frontend/`, analytical logic, `data/raw/`, and `data/processed/nightowl.duckdb`.

---

## 3. Build & Runtime Verification Results

| Check | Command / Target | Result |
| --- | --- | --- |
| Docker Compose Build | `docker compose --progress=plain build` | **PASS** (`2m39s`, `nightowl-intelligence-api:latest`, `1.35GB`) |
| Container Startup & Health | `docker compose up -d` / `docker compose ps` | **PASS** (`Up (healthy)`, `127.0.0.1:8000->8000/tcp`) |
| Internal `pip check` | `docker compose exec -T api pip check` | **PASS** (`No broken requirements found.`) |
| Excluded Packages Absent | `streamlit`, `requests`, `charset_normalizer`, `plotly`, `pytest`, `statsmodels`, `jinja2` | **PASS** (all `False`) |
| Raw Dataset Excluded | `/app/data/raw` existence check | **PASS** (`RAW_DIR_EXISTS: False`) |
| Root Filesystem Read-Only | Write attempt to `/app/_root_write_test` | **PASS** (`OSError`) |
| DuckDB Bind Mount Read-Only | Write attempt to `/app/data/processed/_write_test` | **PASS** (`OSError`) |
| DuckDB Connection Read-Only | `CREATE TABLE _should_fail` on `read_only=True` | **PASS** (`InvalidInputException`) |
| SPA Direct Route Refresh | `12/12` routes (`/`, `/financials`, `/markets`, `/operations`, `/experiment`, `/optimizer`, `/forecasting`, `/decision-intelligence`, `/research`, `/cfo-memo`, `/business-answers`, `/data-methodology`) | **PASS** (all HTTP `200`) |
| Backend API Endpoints | `/health`, `/overview`, `/financials`, `/experiment`, `/optimizer/baseline`, `/forecast/overview`, `/decisions/capabilities`, `/business-answers`, `/cfo-memo`, `/simulator/baseline` | **PASS** (all HTTP `200`) |
| Unknown API Route | `GET /api/v1/nonexistent` | **PASS** (HTTP `404`) |
| Offline Research Terminal | `POST /api/v1/research/query` (`"Are midnight-to-4am orders currently profitable for Zippto?"`) | **PASS** (`COMPLETED`, `financial_performance`, `Local analytical mode`, `verified=True`) |

---

## 4. Financial Metric Reconciliation (Inside Live Container)

| Metric | Validated Reference | Live Container Value | Status |
| --- | ---: | ---: | --- |
| Cleaned delivered orders (16 weeks) | `316,981` | **`316,981`** | **EXACT MATCH** |
| Post-launch delivered orders | `173,726` | **`173,726`** | **EXACT MATCH** |
| Post-launch night / day orders | `29,343` / `144,383` | **`29,343` / `144,383`** | **EXACT MATCH** |
| Night order share (%) | `16.8904%` | **`16.8904%`** | **EXACT MATCH** |
| Eligible store-nights | `896` | **`896`** | **EXACT MATCH** |
| Total fixed dark-store costs (INR) | `2,060,800.00` | **`2,060,800.00`** | **EXACT MATCH** |
| Night variable CM / order (INR) | `48.7096` | **`48.7096`** | **EXACT MATCH** |
| Night CM after fixed - Scenario A (INR) | `-631,513.4296` | **`-631,513.4296`** | **EXACT MATCH** |
| Night CM after fixed - Scenario B (INR) | `-714,893.0512` | **`-714,893.0512`** | **EXACT MATCH** |
| Night CM after fixed - Scenario C (INR) | `-1,010,511.7096` | **`-1,010,511.7096`** | **EXACT MATCH** |
| Simulator break-even orders/store-night *(no `data/raw/`)* | `47.2186` | **`47.2186`** | **EXACT MATCH** |

---

## 5. Operational Commands

```powershell
# Start containerized single-origin app
docker compose up -d

# Check status and logs
docker compose ps
docker compose logs -f

# Stop container
docker compose down
```

**No GitHub push or public deployment was executed.**

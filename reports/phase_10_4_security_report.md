# Phase 10.4 — Security, Secrets & Dependency Audit

## 1. Local Static Checks (PASS)
- **Repository Secret & Restricted-Data Scan:** `382` tracked + untracked non-ignored files scanned → **`0` secret hits**, **`0` restricted raw data/DuckDB hits** committed or staged.
- **Environment File Hygiene:** `.env` strictly git-ignored; `.env.example` contains placeholder/empty `RESEARCH_API_KEY` only.
- **Database Access Model:** FastAPI opens `data/processed/nightowl.duckdb` strictly read-only (`duckdb_read_only: true`).
- **Research Query Security:** No arbitrary NL-to-SQL execution; approved read-only tool registry + SQL validator (`tests/test_research_security.py`: `11/11` PASS, `V4` security prompts: `10/10` blocked).
- **Python Dependency Consistency:** `pip check` → `No broken requirements found.`
- **Submission Package Hygiene:** `submission/` contains `10` verified files, `0` raw data files, `0` local Windows paths.

## 2. Offline / External Checks (`NOT TESTED` — `BLK-05`)
- Online `pip-audit` vulnerability scan: **`NOT TESTED`** (offline sandbox)
- Online `npm audit` vulnerability scan: **`NOT TESTED`** (offline sandbox)
- Clean isolated virtual environment online installation from `requirements.txt`: **`NOT TESTED`** (offline sandbox)
- Docker image build/run verification: **`NOT TESTED`** (`docker` CLI not installed locally)

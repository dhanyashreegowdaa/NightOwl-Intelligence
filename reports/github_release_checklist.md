# GitHub Release Checklist

- [x] Branch verified (`feat/phase-6c-institutional-ux`)
- [x] `.gitignore` excludes `.venv/`, `node_modules/`, `dist/`, `.env`, `data/raw/`, `data/processed/`, `*.duckdb`, `*.parquet`
- [x] Secret scan across `382` candidate files: **`0` secrets, `0` restricted datasets**
- [x] `requirements.txt` & `frontend/package-lock.json` complete
- [x] `README.md`, `RELEASE_NOTES.md`, `PORTABLE_SETUP.md`, `DEPLOYMENT.md`, `DEVELOPMENT_HANDOVER.md` updated
- [ ] **Manual:** Confirm Round 2 portal repository visibility (private vs. public) & live-link rule before pushing
- [ ] **Manual:** Confirm fresh post-Dec-21 commit history requirement & solo authorship attestation
- [ ] **Manual:** Obtain explicit user approval before running `git push` or tagging `v1.0.0-rc.1`

# Final Submission Checklist — AccioJob India AI Open Round 2

**Deadline:** December 26, 2026, 11:59 PM IST

## Local Package Ready
- [x] `submission/cfo_memo.pdf` (executive memo with verified financials & caveats)
- [x] `submission/official_business_answers.csv` & `.md` (Q1–Q12 with executable SQL)
- [x] `submission/ai_usage_disclosure.md` (transparent AI usage log)
- [x] `submission/executive_summary.md`, `methodology.md`, `architecture.md`, `demo_script.md`, `README.md`, `submission_manifest.json`
- [x] Zero raw datasets and zero local Windows path leaks in `submission/`

## Manual Actions Before Deadline
- [ ] Verify authenticated portal rubric, upload limits, repo visibility, and dataset license (`BLK-01`).
- [ ] Run online `pip-audit`, `npm audit`, and clean-venv install test on a networked machine (`BLK-05`).
- [ ] Create final checkpoint commit, push to approved GitHub repo, and tag `v1.0.0`.
- [ ] **Deploy live project URL** (Docker / cloud host) and confirm `/api/v1/health` + UI load over HTTPS.
- [ ] Paste live link, repo/doc link, and 3-line summary (`reports/final_elevator_pitch.md`) into portal before **Dec 26, 2026, 11:59 PM IST**.
- [ ] Rehearse 15–20 min AI-proctored walkthrough using `reports/final_demo_script.md`.

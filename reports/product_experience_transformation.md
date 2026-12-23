# NightOwl Intelligence — Phase 6C Product Experience Transformation

**Branch:** `feat/phase-6c-institutional-ux`  
**Rollback Checkpoint:** Full Phase 6B `frontend/src` backup preserved in conversation scratch + original `feat/phase-6b-react-frontend` branch intact + Streamlit fallback (`app.py` + `pages/`) untouched.

---

## 1. Transformation Summary

Phase 6C replaces the conventional permanent-sidebar analytics dashboard with an **Executive Decision Intelligence Platform** designed around institutional financial authority, research transparency, and executive decision speed.

| Dimension | Phase 6B (Conventional) | Phase 6C (Institutional) |
| --- | --- | --- |
| **Navigation** | Permanent left sidebar (`238px`) | **Horizontal Midnight Navy top bar** with 5 domain groups (`Command Centre`, `Business Intelligence`, `Decision Lab`, `Research`, `Governance`), fine Champagne underline, minimal hover/click dropdowns, and compact mobile drawer |
| **Visual Language** | Generic white SaaS cards on cool gray | **Midnight Navy (`#101C2B`)**, **Ivory Canvas (`#F4F3EF`)**, **Porcelain (`#FFFFFF`)**, **Champagne (`#C7AD80`)**, **Graphite Blue (`#26384A`)**, hairline ledger rules, crisp corners, WCAG AA darkened slate/amber text |
| **Homepage First Viewport** | 4 KPI cards + 4 secondary cards | **Midnight Navy Executive Assessment Masthead** answering *What happened? Why does it matter? Where is the problem? What should management investigate next?* in <15 seconds |
| **Management Agenda** | Static narrative card | **Live Evidence-Driven Strategic Decision Queue** (`/priorities` + homepage preview) with explicit rule-based priorities (`Critical` / `High` / `Investigate`) |
| **Financials** | Flat comparison table | **Expandable Comparative Financial Statement** (GMV → Net Revenue → Variable → Pre-Store CM → Fixed → Post-Fixed CM) w/ Day/Night totals & per-order equivalents |
| **Regional Analysis** | Clickable city cards | **Financial Viability Matrix** (`X`: density, `Y`: CM/order, `Size`: volume, labelled `₹0` break-even & mean density lines, click-to-drill city filtering) |
| **Experimentation** | Tabbed summary | **Institutional Research Dossier (`EXP-NIGHT-FD-2026`)** with prominent rule-based Policy Verdict banner, separate-axis Demand/INR forest plots, CUPED, HC3 city tests |
| **Scenario Modelling** | Form + static heatmap | **Live Modelling Desk** with component attribution chart (Python-engine deltas), **click-to-load 2D sensitivity surface**, policy comparison (max 3), and CSV export |
| **Research & Governance** | Flat Q&A + static lineage | **Analytical Research Dossier** (Dossier + Ledger views), dedicated **Metric Evidence Catalog** (`/research/metrics`), **Interactive clickable 5-node Data Lineage** |
| **Walkthrough** | None | **Executive Presentation Mode** (full-screen 6-slide guided briefing powered by live API data + live interactive Python simulator slide!) |

---

## 2. Preserved Backend & Analytical Guarantees

- Zero backend analytical formulas rewritten in JavaScript.
- Zero changes to raw data (`data/raw/` 9/9 SHA-256 verified unchanged).
- Zero hardcoded business answers or mock KPIs.
- All 12 official competition questions preserved verbatim in fixed scope.
- All `42,000` assigned experiment users preserved in fixed ITT scope.
- Existing Streamlit fallback (`app.py` + `pages/1_*.py`–`7_*.py`) remains intact and verified (`11/11` in `test_dashboard.py`).
- Stopped after Phase 6C pending independent review before Phase 7.

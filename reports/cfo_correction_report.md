# Phase 7.1 — CFO Memorandum Statistical Correction & QA Audit Report

**Document Version Upgraded:** `v1.0` → **`v1.1`** · **Date:** `2026-12-23` · **Branch:** `feat/phase-6c-institutional-ux`

---

## 1. Defects Identified & Corrected

| # | Defect | Original Incorrect Statement (`v1.0`) | Corrected Statement (`v1.1`) |
| --- | --- | --- | --- |
| 1 | **False sample-size feasibility claim** | `Detect ₹5/user variable CM MDE: ~6,123 customers/arm (total ~18,369 across 3 arms; exceeds current 42k base)` | **`18,369` (`43.7%` of 42k) unadjusted and `22,245` (`53.0%` of 42k) Bonferroni do NOT exceed 42,000.** Only **`0.05 orders/user` Bonferroni (`48,486` total, `115.4%`) exceeds 42,000**. All feasibility statements assume sufficient *currently eligible* active users. |
| 2 | **Missing Bonferroni multiplicity sizing** | Only unadjusted `α = 0.05` reported in text; no 3-arm total table | Full verified 6-row table generated from code with **both** unadjusted `α = 0.05` and **Bonferroni `α = 0.025`** (2 treatment-vs-control comparisons), distinguishing per-comparison `80%` power from joint power (`< 80%`). |
| 3 | **Experiment hypothesis misaligned with proposed arms** | `Replacing unconditional free delivery ... improves variable CM relative to ₹0 free delivery` | Explicitly states the proposed 3-arm design (**C: ₹25 paid**, **T1: conditional free**, **T2: ₹10–₹15 flat fee**) contains **no `₹0` unconditional free-delivery arm** — tests `T1` and `T2` against `₹25` paid control only. |
| 4 | **Undefined non-inferiority claim** | `Treatment ≥ Control (non-inferiority gate)` / `non-inferior or positive variable CM` | Explicitly distinguishes **superiority** (`97.5% CI_lower > ₹0`) from **non-inferiority** (`CI_lower > Δ_NI`) and states **no business-approved `Δ_NI` margin exists yet** — must be approved before experiment registration. |
| 5 | **Decision rules incomplete** | Omitted explicit inconclusive/rejection rules | Added formal Bonferroni `97.5%` CI decision rules for **Adopt (Superiority)**, **Reject**, and **Inconclusive**. |
| 6 | **Causal & accounting precision phrasing** | Unqualified *"subsidy destruction"*, *"city heterogeneity"*, and unstated period-matching | Upgraded to conditional causal framing (*"associated with... conditional on assignment validity; exact randomization mechanism undocumented"*), labeled city effects *exploratory*, and specified **period-matched revenue and fixed store costs** for weekly CM monitoring. |
| 7 | **Non-portable local absolute file link** | Markdown link using an absolute local file URI pointing to `reports/cfo_memo_appendix.md` inside a personal Windows user directory | Replaced with repository-relative paths (`reports/cfo_memo_appendix.md`, `reports/cfo_evidence_register.csv`). Verified **0** occurrences of absolute local file URIs or personal Windows user-directory path prefixes across all `reports/cfo_*` files. |
| 8 | **Single-source-of-truth & version** | Version `1.0`; manual `math` constants (`1.95996...`) | Replaced with `scipy.stats.norm.ppf`, added strict input validation (`ValueError`), bumped to **`v1.1`** across generator, MD, Appendix, JSON, HTML, PDF, and `/cfo-memo` UI. |

---

## 2. Mathematical Verification (Full-Precision vs. Rounded Reference SDs)

Control-arm (`experiment_group = 'control'`, `n = 20,902`) standard deviations from DuckDB `experiment_user_metrics`:
- **Variable CM (`post_night_cm_before_store_a`):** `σ_CM = 98.7427694312 INR` *(rounded ref: `98.74`)*
- **Night Orders (`post_night_orders`):** `σ_orders = 1.4578654725 orders` *(rounded ref: `1.4579`)*

Formula: `n = ceil(2 × σ² × (z_(1 − α/2) + z_power)² / MDE²)`, two-sided, equal allocation, `80%` power **per comparison**:

| Outcome | MDE | α | Full-Precision SD: `n / arm` (`3-arm`) | Rounded Ref SD: `n / arm` (`3-arm`) | Δ (`Full − Ref`) | Feasibility vs. 42k |
| --- | --- | ---: | --- | --- | ---: | --- |
| Variable CM | `₹5.00` | `0.050` | **`6,123`** (`18,369`) | `6,122` (`18,366`) | `+1 / arm` | `FEASIBLE_IF_ELIGIBLE` (`43.7%`) |
| Variable CM | `₹5.00` | `0.025` | **`7,415`** (`22,245`) | `7,414` (`22,242`) | `+1 / arm` | `FEASIBLE_IF_ELIGIBLE` (`53.0%`) |
| Variable CM | `₹10.00` | `0.050` | **`1,531`** (`4,593`) | `1,531` (`4,593`) | `0` | `FEASIBLE_IF_ELIGIBLE` (`10.9%`) |
| Variable CM | `₹10.00` | `0.025` | **`1,854`** (`5,562`) | `1,854` (`5,562`) | `0` | `FEASIBLE_IF_ELIGIBLE` (`13.2%`) |
| Night Orders | `0.05 ord` | `0.050` | **`13,346`** (`40,038`) | `13,347` (`40,041`) | `−1 / arm` | `TIGHT_CAPACITY` (`95.3%`) |
| Night Orders | `0.05 ord` | `0.025` | **`16,162`** (`48,486`) | `16,163` (`48,489`) | `−1 / arm` | `EXCEEDS_42K_BASE` (`115.4%`) |

*Rounding explanation:* `98.742769` slightly exceeds `98.74`, tipping `₹5` MDE upward by `+1` customer/arm after `ceil()`. `1.457865` sits slightly below `1.4579`, tipping `0.05 orders` MDE downward by `−1` customer/arm after `ceil()`.

---

## 3. Files & Generators Modified

- `src/cfo_memo.py` — added `compute_two_sided_sample_size()` & `build_three_arm_sample_size_table()`, upgraded causal/precision wording, aligned Appendix B decision rules, removed absolute local paths, bumped version to `1.1`.
- Regenerated: `reports/cfo_memo.md`, `reports/cfo_memo_appendix.md`, `reports/cfo_memo.pdf` (`296,904 bytes`, 3 pages), `reports/cfo_memo_print.html`, `reports/cfo_memo_summary.json`, `reports/cfo_decision_matrix.csv`, `reports/cfo_scenario_comparison.csv`, `reports/cfo_city_action_plan.csv`, `reports/cfo_kpi_scorecard.csv`, `reports/cfo_evidence_register.csv`.
- `frontend/src/pages/CfoMemoPage.tsx` — renders the verified 6-row 3-arm sample-size table and `non_inferiority_margin_status` directly from `/api/v1/cfo-memo`.
- `tests/test_cfo_memo.py` — expanded from 3 to 6 tests covering exact rounded/full sample sizes, multiplicity, 3-arm totals, feasibility tags, invalid inputs, decision-rule consistency, portability, version `1.1`, and API downloads.
- Updated `reports/cfo_memo_validation.md`, `README.md`, and `reports/ai_usage_log.md`.

---

## 4. Actual Verification Results

| Suite | Result |
| --- | --- |
| **Backend Pytest (`.\.venv\Scripts\python.exe -m pytest -v`)** | **68 / 68 PASSED** (`9.28s`; 1 benign `StarletteDeprecationWarning`) — verified after fixing the two literal local-path prose examples in this report |
| **Frontend `tsc --noEmit`** | **0 errors** |
| **Frontend Vitest (`npm test`)** | **2 / 2 files, 7 / 7 tests PASSED** (`8.93s`) |
| **Frontend Production Build (`npm run build`)** | **SUCCEEDED** (`12.60s`, app `200.25 kB` / `47.00 kB` gzip) |
| **PDF Visual Inspection (`reports/cfo_memo.pdf` v1.1)** | **All 3 pages visually inspected** — crisp `V1.1` header/footer, zero clipping, zero overlap, exact sample-size figures |
| **Portability Scan (`reports/cfo_*`)** | **`ABS_PATH_HITS: []`** (zero absolute local file URIs or personal Windows user-directory paths) |
| **Raw File Integrity** | **`test_raw_files_unchanged` PASSED** (9/9 SHA-256 untouched) |

---

## 5. Remaining Limitations
- Original `EXP-NIGHT-FD-2026` randomization mechanism remains undocumented.
- No business-approved non-inferiority margin (`Δ_NI`) exists yet.
- Fixed-cost avoidability per dark store remains unverified.
- Sample-size calculations assume equal variance, 1:1:1 allocation, and active eligible customers; final sizing should account for attrition/eligibility and post-CUPED variance reduction.
- Price elasticity outside `₹0` vs. `₹25` is untested; static scenarios are non-causal.

---

## 6. Final PASS / FAIL Validation Matrix

| Check | Status |
| --- | --- |
| Full-precision & rounded reference sample sizes verified | **PASS** |
| False `18,369 > 42,000` claim removed & corrected | **PASS** |
| Bonferroni `α = 0.025` & per-comp vs. joint power clarified | **PASS** |
| Superiority vs. non-inferiority (`Δ_NI` undefined) separated | **PASS** |
| Proposed 3-arm hypothesis aligned (no `₹0` arm) | **PASS** |
| Conditional causal & period-matched CM phrasing enforced | **PASS** |
| Zero absolute local paths in CFO artifacts | **PASS** |
| Version bumped to `1.1` across generator & outputs | **PASS** |
| All 3 pages of regenerated PDF v1.1 visually inspected | **PASS** |
| `68/68` Pytest, `7/7` Vitest, `tsc` & `vite build` pass | **PASS** |

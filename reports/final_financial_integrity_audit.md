# Phase 9B — Independent Financial Integrity Audit

**Execution Date:** 2026-12-25  
**Source Method:** Independently recomputed directly from `data/raw/orders.csv`, `data/raw/cost_sheet.json`, and DuckDB `order_unit_economics` / `store_night_profitability`, then cross-checked against FastAPI endpoints and Phase 7/8A/8B/8D summaries.

## 1. Raw Dataset Preservation

- **9/9** original files in `data/raw/` match their Phase 1 SHA-256 checksums verbatim (`hash_mismatches = []`).
- Raw `orders.csv` rows: **`340,249`**, exact byte-identical duplicates: **`1,133`**, semantic duplicates (city/tz variants): **`2,569`** (total duplicates removed: **`3,702`**).
- Test orders excluded: **`900`**; cancelled orders excluded from delivered KPIs: **`8,661`**; unique refund rows reconciled: **`10,005`** (`42` exact + `81` semantic duplicate refund rows removed preventing `₹40,235.69` inflation).
- Cleaned delivered orders: **`316,981`** (`143,255` pre-launch + **`173,726`** post-launch: **`29,343`** night + **`144,383`** day).

## 2. Independent Unit Economics & Scenario Reconciliation

Official `cost_sheet.json` parameters: `gross_margin_on_goods = 0.22`, `packaging_cost_per_order = 7.0`, `night_store_cost_per_store_per_night_inr = 2300.0`.

| Metric | Independent Calculation | DuckDB / API Cross-Check | Delta | Status |
| --- | ---: | ---: | ---: | :---: |
| Post-launch night orders | `29,343` | `29,343` (`/overview`, `/cfo-memo`, `/forecast`, `/decisions`) | `0` | PASS |
| Night order share | `16.8904%` | `16.89%` (Q3) | `< 0.01 pp` | PASS |
| Eligible store-nights | `896` (`16 × 56`, `0` zero-order) | `896` (`night_store_calendar`) | `0` | PASS |
| Night density | `32.7489` orders/sn | `32.75` | `< 0.01` | PASS |
| Night AOV (gross GMV) | `₹475.08` | `₹475.08` (Q4) | `< ₹0.01` | PASS |
| Day AOV (gross GMV) | `₹575.30` | `₹575.30` (Q4) | `< ₹0.01` | PASS |
| Night variable CM / order (A) | `₹48.71` | `₹48.71` | `< ₹0.01` | PASS |
| Night fixed costs | `₹2,060,800.00` | `₹2,060,800.00` | `₹0.00` | PASS |
| Night CM after fixed (Scen A) | **`−₹631,513.43`** | `−₹631,513.43` (all 5 systems) | `< ₹0.01` | PASS |
| Night CM after fixed (Scen B, −22% ref) | **`−₹714,893.05`** | `−₹714,893.05` | `< ₹0.01` | PASS |
| Night CM after fixed (Scen C, −100% ref) | **`−₹1,010,511.71`** | `−₹1,010,511.71` | `< ₹0.01` | PASS |
| Night CM / order after fixed (A) | **`−₹21.5218`** | `−₹21.52` (Q6) | `< ₹0.01` | PASS |
| Day CM / order after fixed (A) | **`+₹97.1743`** | `+₹97.17` (Q6) | `< ₹0.01` | PASS |
| Continuous / integer break-even | `47.2186` / `48` | `47.22` / `48` | `< 0.01` | PASS |

## 3. Terminology & Caveat Audit

- All systems consistently label contribution margin as **excluding corporate overhead, marketing, technology, and taxes** (NOT company-wide net profit).
- Official `cost_sheet.json` leaves refund reversal unspecified; Scenario A (`0%` reversal) is primary official baseline, with Scenarios B (`22%`) and C (`100%`) transparently reported as simplified sensitivities.
- Cross-system check found **zero formula divergence** across DuckDB, `/overview`, `/cfo-memo`, `/optimizer/baseline`, `/forecast/overview`, `/decisions/baseline`, and `business_questions_answers`.

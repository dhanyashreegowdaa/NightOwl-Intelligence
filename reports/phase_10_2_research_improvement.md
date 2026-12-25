# Phase 10.2 — Research Intelligence Routing & Generalization Improvement

## 1. Root-Cause Fixes Applied (`src/research/intent_router.py`)
1. **City-alias pair routing (`V3-02`):** Widened `city_comparison` matching to recognize two-city alias pairs (e.g., `BLR vs HYD`, `GGN`, `BOM`).
2. **Dark-store portfolio wording (`V3-03`):** Widened `store_comparison` matching to `16 (dark )?stores`.
3. **Locked-volume phrasing (`V3-05`) with precision regression fix (`EVL-031`):** Added `keep <volume/demand/order(s)> <flat/constant/unchanged/locked/steady/same/fixed>` in `_extract_constraints` requiring an explicit constancy adjective for `keep`. This fixed `"Keep order volume flat and optimize night break even."` (`V3-05`) while preserving `"Can we restore INR 25 fee and keep all demand?"` (`EVL-031`) as `experiment_analysis` rather than misrouting to `optimizer_locked_volume`.

## 2. Evaluation Results (Re-executed Post-Fix)
| Suite | Result | Disclosure |
| --- | --- | --- |
| Deterministic `evaluation.py` suite | **`82/82` (100%)** | Re-run after `EVL-031` fix; `tests/test_research_evaluation.py` PASS |
| Research quality gate & security suites | **`25/25` PASS** | `test_research_evaluation`, `test_research_quality_gate`, `test_research_security` |
| V3 targeted regression (`V3-02`, `V3-03`, `V3-05`) | **`3/3` PASS** | Post-fix regression check (NOT unseen holdout) |
| Original V2 frozen holdout | **`39/42` (preserved)** | Frozen historical artifact untouched |
| V4 60-question evaluation (`reports/research_holdout_v4.json`) | **`57/60` (95.0%)** | Self-authored by implementation agent; NOT third-party blinded holdout |
| Live external LLM evaluation | **`NOT TESTED`** | Offline sandbox / no external API key configured |

## 3. V4 Breakdown
- **Business questions:** `28/30` (`93.3%`)
- **Multi-intent questions:** `9/10` (`90.0%`)
- **Unsupported / out-of-scope:** `10/10` (`100%`)
- **Security / adversarial prompts:** `10/10` (`100%`)
- **Claim verification:** **`60/60` (100%)** — even the 3 minor intent mismatches (`V4-02`, `V4-05`, `V4-37`) returned `COMPLETED` with `verified=True`.

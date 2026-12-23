# Phase 8C — Structured Claim & Semantic Binding Audit

## Controls Implemented (`src/research/claim_verifier.py`)

1. **`verify_structured_claim_binding(claim, evidence_record)`** validates:
   - `metric_id` exact match (prevents valid number attached to wrong metric)
   - `refund_scenario` exact match (`A` vs `B` vs `C`)
   - City `scope` conflict detection (rejects Bengaluru number attributed to Mumbai/Hyderabad)
   - Observation `period` conflict detection (rejects 16-week `2026-08-03` vs 8-week `2026-09-28` mismatch)
   - Numeric accuracy, sign, unit, and evidence ID resolution
2. **`verify_post_synthesis_narrative(text, claims, evidence, fallback_text)`** validates LLM-generated prose sentence-by-sentence:
   - Unresolved/fabricated `EV-*` citation detection
   - Sentence-level **city scope** and **Scenario A/B/C** mismatch detection against cited `EV-*` record
   - INR / Lakh / Crore numeric + **sign-flip** validation
   - `%` / `pp` numeric validation
   - 7 prohibited interpretation patterns (global optimality, `20%` stress probability, significant conversion lift, guaranteed fee retention, live forecast, immediate store closure / company-wide net profit, `INR 10 crore profit`)
   - Deterministic rollback to verified local text on any violation

## Real Bugs Caught & Fixed by This Audit

1. **`store_portfolio` binding mismatch (`H-12`, `H-13`, `V2-26`):** `EvidenceRecord` used `metric_id="core_metro_cm"` while `ClaimItem` used `"portfolio_best_preset_cm"`, and claim scope defaulted to `"All 4 Markets"` instead of the preset name (`"Core Metro Only (Bengaluru + Mumbai = 8)"`). Fixed in `src/research/orchestrator.py`.
2. **`Q1` observation-period mismatch (`EVL-001`):** `Q1` evidence used `2026-08-03 to 2026-11-22` (16 weeks) while `ClaimItem` defaulted to `2026-09-28 to 2026-11-22 IST` (8 weeks). Fixed by passing explicit `claim_period` and `claim_scope` in `orchestrator.py`.

## Verification Evidence

- **`test_structured_claim_binding_catches_all_mismatches`**: **PASS** (metric, city scope, period, scenario, sentence-level scope/scenario binding).
- **`test_post_synthesis_verifier_rejects_fabricated_claims`**: **11/11 PASS**.
- **`test_orchestrator_falls_back_when_mocked_llm_hallucinates`**: **PASS**.
- **All 9/9 raw dataset SHA-256 hashes unchanged.**

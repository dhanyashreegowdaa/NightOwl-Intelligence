# Research Intelligence Validation Report (Phase 9.3)

- **Registered Approved Tools:** `29` (read-only parameterized services; arbitrary NL2SQL disabled).
- **Phase 9.3 18-Query Live Suite (`RI-01`–`RI-18`):** **`18/18 PASS`** after fixing `RI-12` (`claim_period="2026-08-03 to 2026-11-22 IST"` in `src/research/orchestrator.py`).
- **Historical Evaluations:** Deterministic **`82/82`**, Frozen Holdout v1 `13/22` (preserved), Holdout v1 reg **`22/22`**, Frozen Holdout v2 **`39/42`** (`V2-08/10/26` regression **`3/3 PASS`**), Fresh un-tuned V3 **`7/10`**, Fabricated claims rejected **`11/11`**.
- **Live External LLM:** **`NOT TESTED`** (no `RESEARCH_API_KEY`; offline `Local Analytical Mode` verified).

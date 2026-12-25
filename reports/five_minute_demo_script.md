# Five-Minute Technical Demonstration Script

Follow the 3-minute script timing, expanding each technical proof point:
- **+0:30 Data Cleaning & Governance (`/data-methodology`):** `340,249` raw → `316,981` delivered (`1,133` exact + `2,569` semantic dup, `900` test, `8,661` cancelled, `102,224` UTC rows converted once, `10,005` refunds reconciled, `9/9` SHA-256 unchanged).
- **+0:30 Forecasting (`/forecasting`):** Chronological validation/holdout split, `gbr_pooled` (`7d` holdout WAPE `14.53%`, `0.11%` *relative* val gain over mean; `2.38%` relative holdout gain).
- **+0:30 Optimization & Explainability (`/decision-intelligence`):** Exact 64-coalition Shapley accounting bridge (`₹0.00` error, non-ML), hard-constraint exclusion (`fee_restoration` / `rider_efficiency`), minimax regret (`Fixed-Cost Reduction` #1 under CFO profile).
- **+0:30 Security & Reproducibility (`scripts/`):** Zero arbitrary NL2SQL, semantic claim binding (`18/18` Phase 9.3 suite, `39/42` frozen Holdout v2; live LLM honestly `NOT TESTED`), `149/149` Pytest + `14/14` Vitest + `.\scripts\start.ps1`.

# Phase 8D — Decision Intelligence Validation Report

- **Decision Evaluation Suite:** **32/32 (100.0%) PASS**
- **Mandatory Adversarial Suite:** **10/10 PASS**
- **Baseline CM (Scen A):** ₹-631,513.43
- **Baseline CM (Scen C):** ₹-1,010,511.71
- **Top Ranked Alternative (CFO Profile, Scen A):** Fixed-Cost Reduction (score 87.4/100)
- **Shapley Bridge Reconciliation Error:** ₹0.00000000
- **Forecast `gbr_pooled` Holdout Permutation Importance:** `COMPUTED` — Top features: roll_mean_7 (+6.580 MAE), city (+0.157 MAE), lag_1 (+0.061 MAE)
- **Live External LLM Verification:** `NOT TESTED` (no API credentials configured in repository)

## Evaluation Cases Summary

| Case | Group | Description | Status | Detail |
| --- | --- | --- | :---: | --- |
| DC-01 | Financial Baseline | Reconciles Scenario A night CM (-631,513.43) | PASS | cm=-631513.4296 |
| DC-02 | Financial Baseline | Reconciles Scenario C night CM (-1,010,511.71) | PASS | cm=-1010511.7096 |
| DC-03 | Financial Baseline | Reconciles total night orders (29,343) | PASS | orders=29343.0 |
| DC-04 | Financial Baseline | Reconciles continuous BE density (~47.22) | PASS | be=47.2186 |
| DC-05 | Explanation Contract | All 7 explanation fields populated | PASS | 7/7 populated |
| DC-06 | Driver Attribution | Exact Shapley bridge reconciles to ₹0.00 error | PASS | err=0.0 |
| DC-07 | Driver Attribution | Shapley explicitly labeled non-ML SHAP | PASS | is_ml_shap=False |
| DC-08 | Counterfactuals | Single-lever counterfactual has 5 levers | PASS | n=5 |
| DC-09 | Counterfactuals | Locked-volume counterfactual holds 32.7489 orders/sn | PASS | vol=32.7489 |
| DC-10 | Counterfactuals | Fee retention grid covers 4 retention assumptions | PASS | 4 levels |
| DC-11 | MCDA Ranking | CFO profile produces non-empty ranked matrix | PASS | n=6 |
| DC-12 | MCDA Ranking | COO profile evaluates cleanly | PASS | top=balanced_multi_lever |
| DC-13 | MCDA Ranking | Growth profile evaluates cleanly | PASS | top=balanced_multi_lever |
| DC-14 | MCDA Ranking | Balanced profile evaluates cleanly | PASS | top=balanced_multi_lever |
| DC-15 | Risk & Regret | Risk register has 12 structured items | PASS | n=12 |
| DC-16 | Risk & Regret | Regret analysis computes minimax strategy | PASS | minimax=fixed_cost_reduction |
| DC-17 | Weight Sensitivity | OAT sensitivity tests 30 perturbations (6×5) | PASS | n=30 |
| DC-18 | Market Actions | All 4 cities & 16 stores represented | PASS | 4 cities / 16 stores |
| DC-19 | Market Actions | Distinguishes worst city loss (Gurugram) vs per-order (Hyderabad) | PASS | loss=Gurugram, po=Hyderabad |
| DC-20 | Scope Drill-Down | Gurugram city scope computes negative CM | PASS | cm=-265379.9518 |
| DC-21 | Scope Drill-Down | Bengaluru & SBEN01 scopes evaluate accurately | PASS | ben=-17815.7228, sben01=636.6164 |
| DC-22 | Action & Monitoring | 6 phased actions + 8 monitoring metrics + target obj | PASS | act=6, mon=8 |
| ADV-01 | Adversarial | Hard constraint excludes infeasible strategies from ranking | PASS | status=NOT_FEASIBLE_UNDER_CONSTRAINTS, excl=8 |
| ADV-02 | Adversarial | Locked-volume hard constraint excludes portfolio cuts / volume growth | PASS | ranked=3 |
| ADV-03 | Adversarial | Zero-order fixed-cost absorption avoids divide-by-zero | PASS | ZERO_ORDER_VOLUME |
| ADV-04 | Adversarial | Negative variable CM marked non-positive without fake BE | PASS | NON_POSITIVE_UNIT_CONTRIBUTION |
| ADV-05 | Adversarial | Constant/missing MCDA criteria yield valid finite 100.0 score | PASS | score=100.0 |
| ADV-06 | Adversarial | Human approval flag strictly True across all actions | PASS | all True |
| ADV-07 | Adversarial | Mandatory methodological disclosures present | PASS | 3/3 disclosures |
| ADV-08 | Adversarial | HTML export escapes script injection cleanly | PASS | escaped |
| ADV-09 | Adversarial | CSV export neutralizes spreadsheet formula injection | PASS | prefixed with quote |
| ADV-10 | Adversarial | Shapley bridge reconciles simultaneous lever + refund scenario shift | PASS | err=0.0 |
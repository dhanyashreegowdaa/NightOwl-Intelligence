# Phase 9B — Independent Statistical Integrity Audit

**Execution Date:** 2026-12-25  
**Source Table:** `experiment_user_metrics` (full ITT denominator `n = 42,000` assigned users, including zero-order users).

## 1. Independent Recomputation Results

| Metric | Independent Calculation | Prior Verified Result | Status |
| --- | ---: | ---: | :---: |
| Total assigned customers | `42,000` | `42,000` | PASS |
| Control arm / Free-delivery arm | `20,902` / `21,098` | `20,902` / `21,098` | PASS |
| SRM chi-square (assumed 50:50) | `χ² = 0.9147`, `p = 0.3389` | `p = 0.3389` | PASS |
| Night orders / assigned user (Ctrl vs. Trt) | `0.650129` vs `0.746706` | `0.6501` vs `0.7467` | PASS |
| Absolute diff / Relative lift | `+0.096577` (`+14.8550%`) | `+14.85%` | PASS |
| Orders Welch t-test p-value | `< 1e-9` (exact `1.661e-10` in Phase 4) | `1.661e-10` | PASS |
| Night conversion (Ctrl vs. Trt) | `21.1750%` vs `21.5281%` (`+0.3531 pp`, `p = 0.3773`) | `+0.35 pp` (Holm `p = 0.5503`, NS) | PASS |
| Night var CM / assigned user (Ctrl vs. Trt) | `₹40.2984` vs `₹27.8211` (**`−₹12.4774`**) | `−₹12.48` (`p = 5.503e-48`) | PASS |
| Control SD (var CM / user) | `₹98.742769` | `₹98.742769` | PASS |
| Control SD (orders / user) | `1.457865` | `1.457865` | PASS |

## 2. Causal Interpretation & Sample-Size Caveats

- Because the **exact randomization / assignment code is undocumented** in the repository, causal interpretation remains **conditional** on assignment validity.
- A non-significant SRM test (`p = 0.3389`) does **not** prove randomization was flawless.
- No statistically significant night conversion increase was detected; results are consistent with higher order frequency among night-ordering users, paired with a steep `−₹12.48` variable contribution reduction per assigned user.
- CFO Memo `v1.1` sample sizes (`6,123`/`7,415` per arm for `₹5` MDE unadjusted/Bonferroni `α=0.025`, `80%` power) assume equal allocation and active eligible customers; do not assume all `42,000` remain eligible.

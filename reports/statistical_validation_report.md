# Statistical Validation Report (Phase 9.3)

- **ITT Population:** `42,000` assigned users (`20,902` control / `21,098` free_delivery), zero dropped non-orderers.
- **SRM:** `χ² = 0.9147`, `p = 0.3389` (does not prove valid randomization).
- **Primary Demand:** `0.7467` vs `0.6501` night orders/user (`+0.0966`, **`+14.855%`**, Welch `p = 1.661e-10`).
- **Conversion:** `21.53%` vs `21.18%` (`+0.35 pp`, Welch `p = 0.3773`, Holm `p = 0.5503` — NOT significant).
- **Primary Economic:** `₹27.82` vs `₹40.30` var CM/user (**`−₹12.48`**, Welch `p = 5.503e-48`).
- **Incremental Economics:** `₹168.29` delivery fee foregone per incremental night order (`−₹129.20` var CM change per incremental order).
- **Caveats:** Assignment mechanism undocumented (conditional causality); cannot infer exact price elasticity from a single `₹0` vs paid comparison.

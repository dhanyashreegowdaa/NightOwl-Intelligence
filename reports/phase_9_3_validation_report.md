# Phase 9.3 — End-to-End Functional & Analytical Validation Report

- **All Historical & Post-Launch Checkpoints Reconciled:**
  - Raw rows: `340,249` · Duplicates removed: `3,702` (`1,133` exact + `2,569` semantic) · Test: `900` · Cancelled: `8,661` · Refunds preserved: `10,005`
  - Delivered orders: `316,981` (`143,255` pre-launch + `173,726` post-launch: `29,343` night + `144,383` day)
  - Night AOV: `₹475.08` · Day AOV: `₹575.30` · Night net rev (A): `₹33,36,581.57`
  - Variable CM (A): `₹14,29,286.57` (`₹48.71`/order) · Fixed: `₹20,60,800.00` · Post-fixed CM (A): **`−₹6,31,513.43`** (`−₹21.52`/order)
  - Density: `32.75` vs `47.22` cont. (`+44.2%` lift) / `48` target
  - Operational: Window repeat `85.72%`, Night SLA `80.31%` (`12.51` min avg), Day SLA `66.58%` (`9.12` min avg), Night refund rate `2.72%`
  - Regional: Hyderabad `−₹52.14`/order, Gurugram `−₹2,65,379.95` total loss, Bengaluru closest to break-even (`−₹17,815.72`, `−₹1.77`/order)
  - Experiment (`42,000` ITT): `20,902` ctrl / `21,098` trt, `+14.855%` order lift, `+0.35 pp` conversion (Holm `p=0.5503`, NS), `−₹12.48` var CM/user, **`₹168.29` fee foregone / incremental night order**
- **Bug Found & Fixed:** `RI-12` (`Show the official 12 business answers.`) had a claim period mismatch (`2026-09-28` vs `2026-08-03`) in `src/research/orchestrator.py` → fixed and verified **`18/18 PASS`**!
- **Full Regression:** **149/149 Pytest PASS**, **14/14 Vitest PASS**, **`tsc --noEmit` 0 errors**, **`vite build` PASS (`13.87s`)**.

# NightOwl Intelligence — Phase 6C Final Visual Audit

**Method:** Real headless Google Chrome (`--headless=new --no-sandbox --disable-gpu`) screenshots captured against the live running application at **`http://localhost:5173/`** and inspected directly.

---

## 1. Defects Caught & Fixed During Visual Inspection

| # | Route | Defect Found in Screenshot | Root Fix Applied | Re-Verified |
| --- | --- | --- | --- | --- |
| 1 | `/` & `/financials` | **Waterfall negative-total bar inverted:** `CM After Fixed (−₹6.32 L)` stacked positive height on a negative base, rendering above `₹0` | Set `baseData = 0` and passed signed `value: val` for `start`/`subtotal`/`total` bars with dynamic `label.position` (`top`/`bottom`) | **FIXED & VERIFIED** (`verify_overview_1440.png` & `audit_financials.png` show `-₹6.32 L` bar dropping crisply below `₹0`) |
| 2 | `/` | **Launch marker overlap:** `"Launch Sep 28"` text rendered vertically straight through Week 9 bar | Positioned horizontally above plot (`position: "end"`, `distance: 6`, champagne pill `#F8F2E6` / `#C7AD80`, `grid.top: 44`) | **FIXED & VERIFIED** (`verify_overview_1440.png`) |
| 3 | `/markets` & `/` | **Viability Matrix label collisions:** `Hyderabad` & `Gurugram` overlapped; `Bengaluru` collided with `₹0 Break-Even Line` label; `Mumbai` touched dashed line | Explicit per-city label positions (`Hyderabad/Mumbai/Bengaluru: "bottom"`, `Gurugram: "right"`), `₹0 Break-Even Line` moved to `insideStartTop`, expanded axis bounds (`x: 18–49`, `y: -64–14`) | **FIXED & VERIFIED** (`verify_markets.png` & `verify_overview_1440.png`) |
| 4 | `/experiment` | **Forest plot y-axis clipping:** Left outcome names truncated off-canvas (`grid.left: 205` in 2-col grid) | Stacked forest plots full-width (`grid-cols-1`), widened `grid.left: 265`, enabled wrapped labels (`width: 245, overflow: "break"`) | **FIXED & VERIFIED** (`verify_experiment.png`) |
| 5 | `/simulator` | **Unrounded float overflow in numeric inputs:** Baseline floats (`32.7488...`, `475.0759...`) clipped inside `w-20` fields | Widened to `w-24`, displayed `Number(val.toFixed(2))` with `title={String(val)}` while preserving full internal precision | **FIXED & VERIFIED** (`verify_simulator.png`) |
| 6 | `/financials` | **React key warning:** Shorthand `<>...</>` fragment inside `.map()` | Replaced with `<Fragment key={g.id}>` | **FIXED & VERIFIED** (`tsc --noEmit` + build pass) |

---

## 2. Screenshots Inspected

| Screenshot | Route & Viewport | Visual Verdict |
| --- | --- | --- |
| `verify_overview_1440.png` | `/` (`1440×1280`) | **PASS** — Executive masthead, negative waterfall below `₹0`, champagne launch marker, clean Decision Queue & mini viability matrix |
| `audit_overview_1280.png` | `/` (`1280×720`) | **PASS** — Single-line Midnight Navy nav, full masthead & reference strip visible in first viewport |
| `audit_financials.png` | `/financials` (`1440×920`) | **PASS** — Expandable Day vs. Night statement ledger + aligned Contribution Waterfall |
| `verify_markets.png` | `/markets` (`1440×860`) | **PASS** — Dual deficit cards (Hyderabad vs. Gurugram) + collision-free Financial Viability Matrix |
| `verify_experiment.png` | `/experiment` (`1440×1150`) | **PASS** — Research Dossier masthead, Policy Verdict box, fully readable separate-axis forest plots |
| `verify_simulator.png` | `/simulator` (`1440×950`) | **PASS** — Clean 2-decimal numeric inputs, institutional sliders, Baseline vs. Proposed strip |
| `audit_answers.png` | `/business-answers` (`1440×900`) | **PASS** — Crisp Dossier layout, Q1–Q12 verbatim, Copy Answer / Inspect SQL / Export CSV |
| `audit_lineage.png` | `/data-methodology?tab=lineage` (`1440×900`) | **PASS** — Interactive 5-stage lineage flow + detailed transformation specification sheet |
| `verify_mobile_390.png` | `/` (`390×844` requested) | **NOT RELIABLY VERIFIABLE** — Windows headless Chrome enforces a minimum `~500px` window width and crops output to `390px`. Added `w-full max-w-full overflow-x-hidden` & tighter mobile scope inputs in `AppShell.tsx` / `ui.tsx`, but true `390px` / `768px` / `1920px` check should be confirmed in Chrome DevTools Device Toolbar (`Ctrl+Shift+M`). |

---

## 3. Manual Check Recommended Before Competition Demo
- Open **`http://localhost:5173/`** in Chrome, press `F12` → `Ctrl+Shift+M`, and quickly inspect **`390px` mobile** (drawer open/close), **`768px` tablet**, and **`1920px` widescreen**, plus step through **`Present`** (Executive Presentation Mode Slide 1–6).

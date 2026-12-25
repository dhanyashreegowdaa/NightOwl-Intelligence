# Phase 9D — Accessibility Audit

- **Contrast & Status Communication:** High-contrast Midnight Navy / Porcelain surfaces; financial losses & statuses pair text/labels/badges (`CONDITIONAL APPROVAL`, `HUMAN APPROVAL REQUIRED`, `−` signs) with Emerald/Crimson/Amber rather than relying on color alone.
- **Keyboard & Focus:** `Ctrl+K` Command Palette, `role="tablist"` / `role="tab"` / `aria-selected` on multi-tab workspaces, `aria-label` on selects/controls, `Escape` closes presentation mode and drawers.
- **Reduced Motion:** Root app wraps with `<MotionConfig reducedMotion="user">`.
- **Gap Noted (P3):** Automated axe/Lighthouse accessibility audit was not run offline.

# Phase 9F — Final Browser Validation

- **Method:** Headless Chrome (`--headless=new --virtual-time-budget=12000`) against live FastAPI (`127.0.0.1:8000`) + Vite (`localhost:5173`). Playwright interactive E2E is **NOT INSTALLED** (avoided adding unnecessary dependencies); interactive state transitions are verified via Vitest + React Testing Library (`14/14` PASS).
- **8 Real Captures Inspected (`reports/screenshots/`):**
  - `overview_1920x1080.png`, `overview_1440x900.png`, `overview_1366x768.png`, `decision_1440x900.png`, `research_1440x900.png`: **PASS** (crisp layout, charts rendered live from FastAPI/DuckDB).
  - `overview_1024x768.png`: **P2 note** (`⌘K` button slightly clipped on right edge).
  - `overview_768x1024.png`: Captured cleanly.
  - `overview_390x844.png`: **P2 note** (horizontal right-edge overflow on `/` scope filter row & masthead headline).
- Temporary FastAPI/Vite verification servers were stopped cleanly after screenshot capture.

# Phase 10.0 — Baseline Audit & Release Freeze

**Audit Date:** 2026-12-25  
**Branch:** `feat/phase-6c-institutional-ux`  
**Base Commit (`HEAD`):** `dac6ffe2a045809f08cb1ad34eea997bca374466` (*Checkpoint: NightOwl Intelligence through Phase 8D*)  
**Uncommitted Working Paths at Snapshot:** `100` (Phases 9–9.1 artifacts, docs, dependency pins, UI refinements; preserved intact without discarding)

## 1. Snapshot Summary
- **Warehouse (`data/processed/nightowl.duckdb`):** `100,675,584` bytes (`96.01 MB`), SHA-256 `9ffd335fdcbe28dab5126f2135b52ca46c3094eda4c2e9863184f56437e74f2d`, accessed read-only by FastAPI.
- **Raw Competition Dataset (`data/raw/`):** `9/9` files SHA-256 verified unchanged against `reports/phase_10_0_baseline_snapshot.json`.
- **Environment Integrity:** `pip check` returned `No broken requirements found.`
- **Release Freeze Rule:** No raw data modifications, no historical report deletions, no financial formula changes, no GitHub push, no release tag, and no public deployment without explicit user authorization.

## 2. Raw Dataset SHA-256 Baseline
| File | SHA-256 |
| --- | --- |
| `cost_rider_by_hour.csv` | `4f8ba6517b8b0ee5b9c973fd2251528237cc6de68f49ccd79a35f2b010ec9340` |
| `cost_sheet.json` | `fc6edd8559a59e517c8d1db386a632f9e3e6b2519b9c3c671a541ebe90a920e7` |
| `customers.csv` | `27f8a912c85715843d158ba13d9fd1bff4f69c5de262e88b216a5da3da02323a` |
| `experiment_assignment.csv` | `93f293de82d980d78f0d2a9793a25604db3c3939819ba5575467c3433e50a721` |
| `orders.csv` | `edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a` |
| `questions.md` | `182127572eda790da460d73f006decd3d777f2bfa7633bf92853fa56c13bb916` |
| `README.md` | `a26302af0458a483b89f3dcfd8d970adb097de0d5f43f3168236ec2bae2c2107` |
| `riders.csv` | `08f1467ad0ae74ebe0b993a83b5646badde1343a4dbf73bbf1af531f36f2bfa9` |
| `stores.csv` | `1cb786716e2d85a68eefa7f1b2af90df827f821b33f6dbe6423703759534adfc` |

# Deployment Rollback Guide

- **Local Git rollback:** `git checkout dac6ffe` (Phase 8D checkpoint) or `git revert <release-commit>`.
- **Container rollback:** Re-tag and restart previous container image while keeping read-only `data/processed/` volume untouched.
- **Database safety:** Analytical warehouse is strictly read-only at runtime; restore from verified backup of `data/processed/` or rebuild deterministically from immutable `data/raw/`.

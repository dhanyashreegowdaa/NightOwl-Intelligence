# Phase 9E — Privacy & Data Handling

- **Raw competition datasets (`data/raw/`, `37.54 MB`) & local DB (`data/processed/`, `162.15 MB`):** Excluded from Git via `.gitignore` until redistribution rights are confirmed.
- **PII minimization:** No customer emails, phone numbers, home addresses, or payment details exist in the dataset. Raw `customer_id` rows are blocked from AI Research outputs and CSV exports (`PII_EXTRACTION` guard).
- **External LLM data boundary:** Default mode is `RESEARCH_PROVIDER=local` (zero external data transfer). Even when an optional OpenAI-compatible provider is configured, only aggregated verified facts (`label`, `display_value`, `evidence_id`) are sent — never raw orders, CSVs, or customer identifiers.
- **Local browser storage:** Saved research queries & decision snapshots remain strictly client-side in `localStorage`.

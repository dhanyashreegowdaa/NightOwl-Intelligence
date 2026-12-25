# Final Known Limitations

1. **External competition docs absent:** Official scoring rubric, submission deadline, upload format, AI-disclosure template, and dataset redistribution license are not inside the repo (`UNVERIFIED`).
2. **Contribution margin ≠ net profit:** Excludes corporate overhead, marketing, technology, and taxes.
3. **Refund reversal unspecified:** `cost_sheet.json` omits refund accounting; Scenarios A (`0%`), B (`22%`), and C (`100%`) bound the exposure.
4. **Undocumented experiment assignment:** Randomization script unavailable; causal interpretation is conditional.
5. **Short 56-night forecast window:** Cannot capture annual seasonality, exams, weather, or festive spikes.
6. **Local optimization (`FEASIBLE_LOCAL`):** Multi-start SLSQP does not mathematically guarantee global optimality.
7. **Deterministic shocks ≠ probabilities:** `2/10` viable stress counts and regret values are NOT statistical probabilities.
8. **Live external LLM untested:** `RESEARCH_API_KEY` is empty; local deterministic mode (`29` tools) is verified offline.
9. **Static snapshot (`2026-11-22 IST`):** No live production feed connected.
10. **Local demo only:** FastAPI has no authentication layer — do not expose publicly without auth/TLS/rate-limiting.

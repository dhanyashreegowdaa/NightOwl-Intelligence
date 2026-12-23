"""One-at-a-time (OAT) MCDA weight sensitivity and ranking-reversal detection."""

from __future__ import annotations

from typing import Any

from src.decision_intelligence.decision_scoring import score_and_rank_alternatives
from src.decision_intelligence.objectives import CRITERION_METADATA
from src.decision_intelligence.schemas import HardConstraints


def analyze_ranking_sensitivity(
    candidates: list[dict[str, Any]],
    base_weights: dict[str, float],
    hard_constraints: HardConstraints,
) -> dict[str, Any]:
    """Perturb each criterion weight across [0.0, 0.25, 0.50, 0.70] (renormalized) to test stability."""
    base_ranked, _ = score_and_rank_alternatives(candidates, base_weights, hard_constraints)
    if len(base_ranked) < 2:
        return {
            "status": "TRIVIAL" if len(base_ranked) == 1 else "NO_FEASIBLE_ALTERNATIVES",
            "baseline_winner_id": base_ranked[0]["strategy_id"] if base_ranked else None,
            "baseline_winner_label": base_ranked[0]["label"] if base_ranked else None,
            "is_rank_robust": len(base_ranked) == 1,
            "perturbations_tested": 0,
            "reversals_detected": 0,
            "reversal_events": [],
            "rows": [],
        }

    base_winner_id = base_ranked[0]["strategy_id"]
    base_winner_lbl = base_ranked[0]["label"]
    test_levels = [0.0, 0.15, 0.30, 0.50, 0.70]

    rows: list[dict[str, Any]] = []
    reversals: list[dict[str, Any]] = []

    for crit in CRITERION_METADATA:
        other_keys = [k for k in CRITERION_METADATA if k != crit]
        other_sum = sum(base_weights.get(k, 0.0) for k in other_keys)
        for target_w in test_levels:
            new_w: dict[str, float] = {}
            rem = max(0.0, 1.0 - target_w)
            new_w[crit] = target_w
            for ok in other_keys:
                if other_sum > 1e-12:
                    new_w[ok] = rem * (base_weights.get(ok, 0.0) / other_sum)
                else:
                    new_w[ok] = rem / len(other_keys)
            pert_ranked, _ = score_and_rank_alternatives(candidates, new_w, hard_constraints)
            w_id = pert_ranked[0]["strategy_id"]
            w_lbl = pert_ranked[0]["label"]
            changed = w_id != base_winner_id
            row = {
                "criterion": crit,
                "criterion_label": CRITERION_METADATA[crit]["label"],
                "base_weight_pct": round(base_weights.get(crit, 0.0) * 100.0, 1),
                "tested_weight_pct": round(target_w * 100.0, 1),
                "winner_id": w_id,
                "winner_label": w_lbl,
                "winner_score": pert_ranked[0]["composite_score"],
                "rank_changed": changed,
            }
            rows.append(row)
            if changed:
                reversals.append(row)

    # Stability index = % of OAT perturbations keeping baseline winner
    stability_pct = round(100.0 * (len(rows) - len(reversals)) / len(rows), 1) if rows else 100.0

    # Unique first-seen reversal summary per criterion
    first_reversals: dict[str, dict[str, Any]] = {}
    for ev in reversals:
        c = ev["criterion"]
        if c not in first_reversals:
            first_reversals[c] = ev

    return {
        "status": "COMPUTED",
        "baseline_winner_id": base_winner_id,
        "baseline_winner_label": base_winner_lbl,
        "stability_pct": stability_pct,
        "is_rank_robust": len(reversals) == 0,
        "perturbations_tested": len(rows),
        "reversals_detected": len(reversals),
        "reversal_events": list(first_reversals.values()),
        "rows": rows,
        "disclosure": "One-at-a-time weight perturbations assess preference sensitivity — they do NOT measure statistical uncertainty.",
    }

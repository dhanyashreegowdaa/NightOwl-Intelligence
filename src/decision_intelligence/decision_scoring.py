"""Hard-constraint filtering + Multi-Criteria Decision Analysis (MCDA) scoring.

Guarantees:
  1. Hard constraints are evaluated FIRST. Infeasible alternatives are strictly
     EXCLUDED from ranking with explicit violation reasons.
  2. Normalized weighted additive utility handles constant/missing criteria safely
     (assigning 1.0 when all feasible candidates tie on a criterion so zero division
     never occurs, and excluding missing criteria with weight renormalization).
  3. Every score exposes per-criterion raw value, normalized [0, 1] score, weight,
     and weighted contribution for full institutional transparency.
"""

from __future__ import annotations

from typing import Any

from src.decision_intelligence.objectives import CRITERION_METADATA
from src.decision_intelligence.schemas import HardConstraints


def check_hard_constraints(
    candidate: dict[str, Any],
    constraints: HardConstraints,
) -> list[str]:
    """Return list of violated hard-constraint messages (empty list = feasible)."""
    violations: list[str] = []
    cm = candidate.get("base_cm_after")
    inter = candidate.get("intervention_pct_rms")
    cities = candidate.get("cities_covered")
    viable_n = candidate.get("stress_viable_count")
    refund_exp = candidate.get("downside_refund_exposure_inr")

    if candidate.get("optimizer_feasible") is False:
        reason = candidate.get("infeasibility_reason") or "Optimizer bounds infeasible."
        violations.append(f"Solver infeasibility: {reason}")

    if constraints.require_break_even and (cm is None or float(cm) < -0.05):
        violations.append(
            f"Fails break-even constraint (CM ₹{float(cm or 0):,.2f} < ₹0.00)."
        )

    if constraints.max_loss_inr is not None and cm is not None:
        loss = max(0.0, -float(cm))
        if loss > float(constraints.max_loss_inr) + 0.05:
            violations.append(
                f"Exceeds max loss budget (loss ₹{loss:,.2f} > ₹{constraints.max_loss_inr:,.2f})."
            )

    if constraints.max_intervention_pct_rms is not None and inter is not None:
        if float(inter) > float(constraints.max_intervention_pct_rms) + 1e-6:
            violations.append(
                f"Exceeds max operational intervention ({float(inter):.2f}% > {constraints.max_intervention_pct_rms:.2f}% RMS)."
            )

    if constraints.min_cities_covered is not None and cities is not None:
        if int(cities) < int(constraints.min_cities_covered):
            violations.append(
                f"Below min city coverage ({int(cities)} < {int(constraints.min_cities_covered)} cities)."
            )

    if constraints.min_stress_viable_count is not None and viable_n is not None:
        if int(viable_n) < int(constraints.min_stress_viable_count):
            violations.append(
                f"Below min stress survival ({int(viable_n)}/10 < {int(constraints.min_stress_viable_count)}/10 shocks)."
            )

    if constraints.max_downside_refund_exposure_inr is not None and refund_exp is not None:
        if float(refund_exp) > float(constraints.max_downside_refund_exposure_inr) + 0.05:
            violations.append(
                f"Exceeds max refund downside exposure (₹{float(refund_exp):,.2f} > ₹{constraints.max_downside_refund_exposure_inr:,.2f})."
            )

    return violations


def _raw_criterion_value(candidate: dict[str, Any], criterion: str) -> float | None:
    if criterion == "base_cm_after":
        v = candidate.get("base_cm_after")
        return float(v) if v is not None else None
    if criterion == "downside_worst_case_cm":
        v = candidate.get("worst_case_cm_inr")
        return float(v) if v is not None else None
    if criterion == "intervention_feasibility":
        v = candidate.get("intervention_pct_rms")
        return -float(v) if v is not None else None  # lower intervention = higher utility
    if criterion == "stress_survival":
        v = candidate.get("stress_viable_count")
        return float(v) if v is not None else None
    if criterion == "geographic_coverage":
        # Normalized composite of city share (0.6) + order coverage share (0.4)
        c_cov = candidate.get("cities_covered")
        c_tot = candidate.get("cities_total") or 4
        o_cov = candidate.get("order_coverage_pct")
        if c_cov is None and o_cov is None:
            return None
        city_part = (float(c_cov) / float(c_tot)) if (c_cov is not None and c_tot > 0) else 1.0
        ord_part = (float(o_cov) / 100.0) if o_cov is not None else 1.0
        return 0.6 * city_part + 0.4 * ord_part
    if criterion == "refund_resilience":
        v = candidate.get("downside_refund_exposure_inr")
        return -float(v) if v is not None else None  # smaller A-C gap = higher utility
    return None


def score_and_rank_alternatives(
    candidates: list[dict[str, Any]],
    weights: dict[str, float],
    hard_constraints: HardConstraints,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Filter infeasible alternatives first, then compute MCDA utility ranking."""
    feasible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []

    for c in candidates:
        violations = check_hard_constraints(c, hard_constraints)
        if violations:
            excluded.append({
                **c,
                "eligible": False,
                "rank": None,
                "composite_score": None,
                "violations": violations,
                "criterion_breakdown": {},
            })
        else:
            feasible.append(dict(c))

    if not feasible:
        return [], excluded

    # Compute min/max per criterion across feasible set only
    crit_keys = list(CRITERION_METADATA.keys())
    ranges: dict[str, tuple[float, float]] = {}
    for k in crit_keys:
        vals = [v for c in feasible if (v := _raw_criterion_value(c, k)) is not None]
        if vals:
            ranges[k] = (min(vals), max(vals))

    # Normalize weights cleanly summing to 1.0
    w_sum = sum(max(0.0, float(weights.get(k, 0.0))) for k in crit_keys)
    norm_w = {k: (max(0.0, float(weights.get(k, 0.0))) / w_sum if w_sum > 0 else 1.0 / len(crit_keys)) for k in crit_keys}

    ranked: list[dict[str, Any]] = []
    for c in feasible:
        avail_w = sum(norm_w[k] for k in crit_keys if _raw_criterion_value(c, k) is not None and k in ranges)
        total_score = 0.0
        breakdown: dict[str, dict[str, Any]] = {}
        for k in crit_keys:
            raw_v = _raw_criterion_value(c, k)
            if raw_v is None or k not in ranges:
                breakdown[k] = {
                    "label": CRITERION_METADATA[k]["label"],
                    "raw_value": None,
                    "normalized_score": None,
                    "weight": round(norm_w[k], 4),
                    "weighted_contribution": 0.0,
                    "note": "missing",
                }
                continue
            lo, hi = ranges[k]
            if abs(hi - lo) < 1e-12:
                u = 1.0  # Constant across all feasible alternatives (no tie bias)
                note = "constant"
            else:
                u = (raw_v - lo) / (hi - lo)
                note = "min-max"
            eff_w = (norm_w[k] / avail_w) if avail_w > 0 else 0.0
            contrib = eff_w * u
            total_score += contrib
            breakdown[k] = {
                "label": CRITERION_METADATA[k]["label"],
                "raw_value": round(raw_v, 4),
                "normalized_score": round(u, 4),
                "weight": round(eff_w, 4),
                "weighted_contribution": round(contrib, 4),
                "note": note,
            }
        ranked.append({
            **c,
            "eligible": True,
            "composite_score": round(total_score * 100.0, 2),
            "violations": [],
            "criterion_breakdown": breakdown,
        })

    # Deterministic tie-breaking: score desc, worst-case CM desc, strategy_id asc
    ranked.sort(key=lambda x: (-x["composite_score"], -(x.get("worst_case_cm_inr") or -1e18), str(x["strategy_id"])))
    for idx, row in enumerate(ranked, start=1):
        row["rank"] = idx

    return ranked, excluded

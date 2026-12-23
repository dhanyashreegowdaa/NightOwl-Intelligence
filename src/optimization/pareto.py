"""Genuine multi-objective Pareto frontier discovery & dominance validation."""

from __future__ import annotations

from typing import Any

import numpy as np

from src.optimization.constraints import DEFAULT_VARIABLE_ORDER, VARIABLE_SPECS, VariableBound
from src.optimization.objectives import evaluate_candidate


def is_dominated(
    cand: tuple[float, float, float],
    other: tuple[float, float, float],
    tol: float = 1e-6,
) -> bool:
    """Return True if `cand` is strictly dominated by `other`.

    Objectives encoded as (cm_after_store [MAX], intervention_score [MIN], downside_exposure [MIN]).
    """
    cm_c, int_c, exp_c = cand
    cm_o, int_o, exp_o = other
    no_worse = (cm_o >= cm_c - tol) and (int_o <= int_c + tol) and (exp_o <= exp_c + tol)
    strictly_better = (cm_o > cm_c + tol) or (int_o < int_c - tol) or (exp_o < exp_c - tol)
    return bool(no_worse and strictly_better)


def extract_pareto_indices(points: list[tuple[float, float, float]]) -> list[int]:
    """Return indices of all genuinely non-dominated points (validated pairwise)."""
    n = len(points)
    frontier: list[int] = []
    for i in range(n):
        dominated = False
        for j in range(n):
            if i == j:
                continue
            if is_dominated(points[i], points[j]):
                dominated = True
                break
        if not dominated:
            frontier.append(i)
    return frontier


def compute_pareto_analysis(
    bounds: dict[str, VariableBound],
    refund_scenario: str = "A",
    seed_strategies: list[dict[str, Any]] | None = None,
    n_samples: int = 320,
    random_seed: int = 20261123,
    gross_margin_rate: float = 0.22,
) -> dict[str, Any]:
    """Discover non-dominated trade-offs: contribution vs. intervention vs. refund downside."""
    rng = np.random.default_rng(random_seed)
    free_vars = [n for n in DEFAULT_VARIABLE_ORDER if not bounds[n].locked]

    raw_candidates: list[tuple[str, str, dict[str, float]]] = []

    # 1. Include exact baseline
    base_vals = {n: float(bounds[n].baseline) for n in DEFAULT_VARIABLE_ORDER}
    raw_candidates.append(("baseline", "Baseline (Current)", base_vals))

    # 2. Include solved strategy archetypes if supplied
    if seed_strategies:
        for s in seed_strategies:
            if s.get("values"):
                raw_candidates.append((str(s["strategy_id"]), str(s["label"]), dict(s["values"])))

    # 3. Deterministic stratified / Latin-Hypercube-style coverage across active bounds
    if free_vars and n_samples > 0:
        n_dims = len(free_vars)
        # LHS matrix in [0, 1]
        lhs = np.zeros((n_samples, n_dims), dtype=float)
        for j in range(n_dims):
            perm = rng.permutation(n_samples)
            lhs[:, j] = (perm + rng.uniform(0.0, 1.0, size=n_samples)) / n_samples

        for i in range(n_samples):
            vals = dict(base_vals)
            for j, name in enumerate(free_vars):
                b = bounds[name]
                v = b.lower + lhs[i, j] * (b.upper - b.lower)
                if VARIABLE_SPECS[name].is_integer:
                    v = float(max(1, int(round(v))))
                vals[name] = float(v)
            raw_candidates.append((f"cand_{i + 1}", f"Sample #{i + 1}", vals))

    evaluated: list[dict[str, Any]] = []
    obj_tuples: list[tuple[float, float, float]] = []
    for cid, label, vals in raw_candidates:
        ev = evaluate_candidate(vals, bounds, refund_scenario, gross_margin_rate)
        cm = float(ev["financials"]["cm_after_store"])
        inter = float(ev["intervention_score"])
        exp = float(ev["downside_refund_exposure_inr"])
        obj_tuples.append((cm, inter, exp))
        evaluated.append({
            "id": cid,
            "label": label,
            "cm_after_store": round(cm, 2),
            "cm_per_order": round(float(ev["financials"]["cm_after_per_order"]), 2) if ev["financials"]["cm_after_per_order"] is not None else None,
            "intervention_score": round(inter, 4),
            "intervention_pct_rms": round(inter * 100.0, 2),
            "downside_refund_exposure_inr": round(exp, 2),
            "cm_scenario_c": round(float(ev["scenarios"]["C"]), 2),
            "is_profitable": bool(cm >= 0.0),
            "values": {k: round(v, 4) for k, v in vals.items()},
            "changes": ev["changes"],
        })

    frontier_idx_set = set(extract_pareto_indices(obj_tuples))
    frontier: list[dict[str, Any]] = []
    dominated_cloud: list[dict[str, Any]] = []

    for idx, item in enumerate(evaluated):
        is_p = idx in frontier_idx_set
        item["is_pareto"] = is_p
        if is_p:
            frontier.append(item)
        else:
            dominated_cloud.append(item)

    frontier.sort(key=lambda r: (r["intervention_score"], -r["cm_after_store"]))

    return {
        "total_evaluated": len(evaluated),
        "frontier_count": len(frontier),
        "objectives": [
            "Maximize conditional post-fixed contribution (INR)",
            "Minimize normalized operational intervention score",
            "Minimize downside refund exposure (Scenario A minus Scenario C, INR)",
        ],
        "method_note": (
            f"Deterministic Latin Hypercube sampling ({n_samples} samples, seed={random_seed}) plus baseline "
            "and solved strategy archetypes, filtered via exact pairwise 3-objective non-dominated sorting. "
            "Frontier represents non-dominated points within the evaluated sample (not a continuous analytic curve)."
        ),
        "frontier": frontier,
        "dominated_sample": dominated_cloud[:180],
    }

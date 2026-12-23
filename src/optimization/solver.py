"""Constrained nonlinear + discrete integer optimization engine (multi-start SLSQP)."""

from __future__ import annotations

import itertools
import math
from typing import Any

import numpy as np
from scipy.optimize import minimize

from src.dashboard.simulator import compute_scenario
from src.optimization.constraints import (
    DEFAULT_VARIABLE_ORDER,
    VALID_OBJECTIVES,
    VARIABLE_SPECS,
    VariableBound,
    validate_variable_bounds,
)
from src.optimization.objectives import (
    OBJECTIVE_DEFINITIONS,
    evaluate_candidate,
    vector_to_inputs,
)


BOUND_TOL = 1e-4
CONSTR_TOL = 1e-2  # INR 0.01 numerical tolerance for contribution floor


def _candidate_integers(b: VariableBound, max_candidates: int = 25) -> list[int]:
    if b.locked:
        return [max(1, int(round(b.baseline)))]
    lo = max(1, int(math.ceil(b.lower - 1e-9)))
    hi = max(lo, int(math.floor(b.upper + 1e-9)))
    span = hi - lo + 1
    if span <= max_candidates:
        return list(range(lo, hi + 1))
    grid = np.linspace(lo, hi, num=max_candidates)
    pts = {int(round(v)) for v in grid}
    pts.add(lo)
    pts.add(hi)
    base_i = int(round(b.baseline))
    if lo <= base_i <= hi:
        pts.add(base_i)
    return sorted(pts)


def _binding_constraints(
    values: dict[str, float],
    bounds: dict[str, VariableBound],
    cm_after: float,
    target_cm: float | None,
) -> list[dict[str, Any]]:
    binding: list[dict[str, Any]] = []
    for name in DEFAULT_VARIABLE_ORDER:
        b = bounds[name]
        if b.locked:
            continue
        x = float(values[name])
        span = max(abs(b.upper - b.lower), 1.0)
        tol = max(BOUND_TOL, span * 1e-4)
        if abs(x - b.lower) <= tol:
            binding.append({
                "variable": name,
                "label": VARIABLE_SPECS[name].label,
                "type": "LOWER_BOUND",
                "value": round(x, 4),
                "limit": round(b.lower, 4),
            })
        elif abs(x - b.upper) <= tol:
            binding.append({
                "variable": name,
                "label": VARIABLE_SPECS[name].label,
                "type": "UPPER_BOUND",
                "value": round(x, 4),
                "limit": round(b.upper, 4),
            })
    if target_cm is not None and abs(cm_after - target_cm) <= max(10.0, abs(target_cm) * 1e-3):
        binding.append({
            "variable": "cm_after_store",
            "label": "Contribution Floor Target",
            "type": "TARGET_FLOOR",
            "value": round(cm_after, 2),
            "limit": round(target_cm, 2),
        })
    return binding


def _solve_continuous_subproblem(
    objective: str,
    fixed_store_nights: int,
    bounds: dict[str, VariableBound],
    refund_scenario: str,
    target_cm: float | None,
    gross_margin_rate: float,
) -> dict[str, Any]:
    free_vars = [
        name for name in DEFAULT_VARIABLE_ORDER
        if not bounds[name].locked and name != "operating_store_nights"
    ]
    fixed_vals = {
        name: (float(fixed_store_nights) if name == "operating_store_nights" else float(bounds[name].baseline))
        for name in DEFAULT_VARIABLE_ORDER
    }

    def assemble(vec: np.ndarray) -> dict[str, float]:
        d = dict(fixed_vals)
        for name, val in zip(free_vars, vec):
            d[name] = float(val)
        return d

    def cm_of(vec: np.ndarray) -> float:
        d = assemble(vec)
        return float(compute_scenario(vector_to_inputs(d, refund_scenario, gross_margin_rate))["cm_after_store"])

    def intervention_sq(vec: np.ndarray) -> float:
        num = 0.0
        den = 0.0
        for name, val in zip(free_vars, vec):
            b = bounds[name]
            if b.weight <= 0.0:
                continue
            scale = max(abs(b.baseline), VARIABLE_SPECS[name].scale_floor)
            num += b.weight * (((float(val) - b.baseline) / scale) ** 2)
            den += b.weight
        return (num / den) if den > 0.0 else 0.0

    # No free continuous vars — evaluate directly
    if not free_vars:
        cand = evaluate_candidate(fixed_vals, bounds, refund_scenario, gross_margin_rate)
        cm = float(cand["financials"]["cm_after_store"])
        feasible = True if target_cm is None else (cm >= target_cm - CONSTR_TOL)
        return {"candidate": cand, "feasible": feasible, "n_starts": 1, "n_converged": 1}

    # Normalize optimization vector to [0, 1] box for superior numerical conditioning
    los = np.array([bounds[n].lower for n in free_vars], dtype=float)
    his = np.array([bounds[n].upper for n in free_vars], dtype=float)
    spans = np.maximum(his - los, 1e-12)

    def to_raw(u: np.ndarray) -> np.ndarray:
        return np.clip(los + u * spans, los, his)

    def to_u(x: np.ndarray) -> np.ndarray:
        return np.clip((x - los) / spans, 0.0, 1.0)

    # Determine direction-aware favorable seed for multi-start
    favorable_raw = np.array([
        bounds[n].upper if n in ("orders_per_store_night", "avg_basket_gmv", "avg_delivery_fee")
        else bounds[n].lower
        for n in free_vars
    ], dtype=float)
    base_raw = np.array([np.clip(bounds[n].baseline, bounds[n].lower, bounds[n].upper) for n in free_vars], dtype=float)
    mid_raw = 0.5 * (los + his)
    rng = np.random.default_rng(20261123)
    starts = [
        to_u(base_raw),
        to_u(mid_raw),
        to_u(favorable_raw),
        to_u(0.7 * base_raw + 0.3 * favorable_raw),
        to_u(0.3 * base_raw + 0.7 * favorable_raw),
    ]
    for _ in range(3):
        starts.append(rng.uniform(0.05, 0.95, size=len(free_vars)))

    u_bounds = [(0.0, 1.0) for _ in free_vars]
    # Scale constraint in INR lakhs for SLSQP numerical stability
    cm_scale = max(1e5, abs(target_cm or 0.0), 1.0)

    if objective in ("max_contribution", "min_loss"):
        # Direct maximization of CM_after(x) handles both min_loss and max_contribution
        def obj_fn(u: np.ndarray) -> float:
            return -cm_of(to_raw(u)) / cm_scale
        constraints: tuple[dict[str, Any], ...] = ()
    else:
        # Minimum normalized intervention subject to CM_after(x) >= target_cm
        floor = 0.0 if target_cm is None else float(target_cm)
        def obj_fn(u: np.ndarray) -> float:
            return intervention_sq(to_raw(u)) * 100.0
        constraints = ({
            "type": "ineq",
            "fun": lambda u: (cm_of(to_raw(u)) - floor) / cm_scale,
        },)

    best_feasible: tuple[float, np.ndarray] | None = None
    best_cm_overall: tuple[float, np.ndarray] = (-float("inf"), base_raw)
    n_converged = 0

    for u0 in starts:
        res = minimize(
            obj_fn,
            u0,
            method="SLSQP",
            bounds=u_bounds,
            constraints=constraints,
            options={"ftol": 1e-10, "maxiter": 300},
        )
        if res.success:
            n_converged += 1
        x_raw = to_raw(res.x)
        cm = cm_of(x_raw)
        if cm > best_cm_overall[0]:
            best_cm_overall = (cm, x_raw)

        is_feas = True if target_cm is None else (cm >= target_cm - CONSTR_TOL)
        if is_feas:
            score = -cm if objective in ("max_contribution", "min_loss") else intervention_sq(x_raw)
            if best_feasible is None or score < best_feasible[0]:
                best_feasible = (score, x_raw)

    # Also check favorable corner explicitly so SLSQP never misses an obvious boundary optimum
    fav_cm = cm_of(favorable_raw)
    if fav_cm > best_cm_overall[0]:
        best_cm_overall = (fav_cm, favorable_raw)
    if objective in ("max_contribution", "min_loss"):
        if best_feasible is None or -fav_cm < best_feasible[0]:
            best_feasible = (-fav_cm, favorable_raw)
    elif target_cm is not None and fav_cm >= target_cm - CONSTR_TOL:
        # Check if favorable corner is feasible when SLSQP failed to find feasible point
        fav_sc = intervention_sq(favorable_raw)
        if best_feasible is None or fav_sc < best_feasible[0]:
            best_feasible = (fav_sc, favorable_raw)

    if best_feasible is not None:
        chosen = assemble(best_feasible[1])
        return {
            "candidate": evaluate_candidate(chosen, bounds, refund_scenario, gross_margin_rate),
            "feasible": True,
            "n_starts": len(starts),
            "n_converged": n_converged,
        }

    # Infeasible: return the highest-contribution achievable point within bounds for diagnosis
    chosen = assemble(best_cm_overall[1])
    return {
        "candidate": evaluate_candidate(chosen, bounds, refund_scenario, gross_margin_rate),
        "feasible": False,
        "n_starts": len(starts),
        "n_converged": n_converged,
    }


def solve_optimization(
    objective: str,
    bounds: dict[str, VariableBound],
    refund_scenario: str = "A",
    target_contribution_inr: float | None = None,
    gross_margin_rate: float = 0.22,
) -> dict[str, Any]:
    """Solve constrained nonlinear profitability optimization with optional discrete store-nights."""
    if objective not in VALID_OBJECTIVES:
        raise ValueError(f"Unsupported objective: {objective}. Valid: {VALID_OBJECTIVES}")
    if gross_margin_rate <= 0.0 or gross_margin_rate > 1.0:
        raise ValueError(f"gross_margin_rate must be in (0, 1], got {gross_margin_rate}")
    errors = validate_variable_bounds(bounds)
    if errors:
        return {
            "status": "INVALID_INPUT",
            "errors": errors,
            "objective": objective,
            "solver_method": "none",
            "best_solution": None,
            "binding_constraints": [],
            "infeasibility_reason": "; ".join(errors),
        }

    if objective in ("break_even", "min_intervention"):
        target_cm: float | None = 0.0
    elif objective == "target_contribution":
        target_cm = float(target_contribution_inr if target_contribution_inr is not None else 0.0)
    else:
        target_cm = None

    baseline_vals = {n: float(bounds[n].baseline) for n in DEFAULT_VARIABLE_ORDER}
    baseline_eval = evaluate_candidate(baseline_vals, bounds, refund_scenario, gross_margin_rate)

    int_candidates = _candidate_integers(bounds["operating_store_nights"])
    best_feas_pack: dict[str, Any] | None = None
    best_any_pack: dict[str, Any] | None = None
    total_starts = 0
    total_converged = 0

    for n_sn in int_candidates:
        pack = _solve_continuous_subproblem(
            objective=objective,
            fixed_store_nights=n_sn,
            bounds=bounds,
            refund_scenario=refund_scenario,
            target_cm=target_cm,
            gross_margin_rate=gross_margin_rate,
        )
        total_starts += pack["n_starts"]
        total_converged += pack["n_converged"]
        cm_val = float(pack["candidate"]["financials"]["cm_after_store"])
        inter_val = float(pack["candidate"]["intervention_score"])

        if best_any_pack is None or cm_val > float(best_any_pack["candidate"]["financials"]["cm_after_store"]):
            best_any_pack = pack

        if pack["feasible"]:
            if best_feas_pack is None:
                best_feas_pack = pack
            elif objective in ("max_contribution", "min_loss"):
                if cm_val > float(best_feas_pack["candidate"]["financials"]["cm_after_store"]):
                    best_feas_pack = pack
            else:
                if inter_val < float(best_feas_pack["candidate"]["intervention_score"]) - 1e-9:
                    best_feas_pack = pack

    obj_meta = OBJECTIVE_DEFINITIONS[objective]

    if best_feas_pack is not None:
        sol = best_feas_pack["candidate"]
        cm_after = float(sol["financials"]["cm_after_store"])
        status = "FEASIBLE_LOCAL"
        infeas_reason = None
        if objective == "min_loss":
            obj_val = max(0.0, -cm_after)
        elif objective == "max_contribution":
            obj_val = cm_after
        else:
            obj_val = float(sol["intervention_score"])
        binding = _binding_constraints(sol["values"], bounds, cm_after, target_cm)
    else:
        assert best_any_pack is not None
        sol = best_any_pack["candidate"]
        cm_after = float(sol["financials"]["cm_after_store"])
        shortfall = (target_cm - cm_after) if target_cm is not None else 0.0
        status = "INFEASIBLE"
        obj_val = cm_after
        infeas_reason = (
            f"Target contribution of INR {target_cm:,.2f} is unreachable within the active bounds. "
            f"Maximum achievable contribution inside bounds is INR {cm_after:,.2f} "
            f"(shortfall of INR {shortfall:,.2f}). Widen upper demand/fee/basket bounds, lower cost bounds, "
            f"or unlock additional levers."
        )
        binding = _binding_constraints(sol["values"], bounds, cm_after, target_cm)

    return {
        "status": status,
        "objective": objective,
        "objective_label": obj_meta["label"],
        "objective_formula": obj_meta["math_formula"],
        "objective_value": round(float(obj_val), 6),
        "target_contribution_inr": target_cm,
        "refund_scenario": refund_scenario,
        "solver_method": f"Multi-start SLSQP (8 starts × {len(int_candidates)} integer store-night candidates)",
        "starts_evaluated": total_starts,
        "starts_converged": total_converged,
        "optimality_note": (
            "Local nonlinear optimization (multi-start SLSQP) over bilinear/trilinear revenue-cost products. "
            "Global optimality is NOT mathematically guaranteed for nonconvex formulations unless checked "
            "against exhaustive enumeration."
        ),
        "baseline": baseline_eval,
        "best_solution": sol,
        "delta_cm_after_inr": round(cm_after - float(baseline_eval["financials"]["cm_after_store"]), 2),
        "binding_constraints": binding,
        "infeasibility_reason": infeas_reason,
    }


def solve_strategy_archetypes(
    bounds: dict[str, VariableBound],
    refund_scenario: str = "A",
    target_contribution_inr: float = 0.0,
    gross_margin_rate: float = 0.22,
) -> list[dict[str, Any]]:
    """Solve 6 named single-lever vs. balanced multi-lever break-even/target strategies."""
    archetypes: list[tuple[str, str, set[str] | None, str]] = [
        (
            "demand_led",
            "Demand-Led Improvement",
            {"orders_per_store_night"},
            "Holds pricing and unit costs constant; tests order density required alone.",
        ),
        (
            "basket_led",
            "Basket-Value Improvement",
            {"avg_basket_gmv"},
            "Holds order volume and pricing constant; tests gross basket expansion alone.",
        ),
        (
            "fee_restoration",
            "Delivery-Fee Restoration",
            {"avg_delivery_fee"},
            "Tests fee increase within bound assuming constant volume (unverified demand elasticity!).",
        ),
        (
            "rider_efficiency",
            "Rider-Cost Efficiency",
            {"rider_cost_per_order"},
            "Holds demand and pricing constant; tests last-mile rider cost reduction alone.",
        ),
        (
            "fixed_cost_reduction",
            "Fixed-Cost Reduction",
            {"fixed_cost_per_store_night"},
            "Tests dark-store night operating cost reduction alone (avoidability unverified).",
        ),
        (
            "balanced_multi_lever",
            "Balanced Multi-Lever",
            None,
            "Uses all currently unlocked variables weighted by management intervention preferences.",
        ),
    ]

    results: list[dict[str, Any]] = []
    for key, label, only_unlock, desc in archetypes:
        if only_unlock is not None:
            sub_bounds = {
                n: VariableBound(
                    name=b.name,
                    baseline=b.baseline,
                    lower=b.lower,
                    upper=b.upper,
                    locked=(n not in only_unlock) or b.locked,
                    weight=b.weight,
                )
                for n, b in bounds.items()
            }
            # If user had explicitly locked this single lever, still note it as locked
            if all(sub_bounds[n].locked for n in only_unlock):
                res = solve_optimization("target_contribution", sub_bounds, refund_scenario, target_contribution_inr, gross_margin_rate)
            else:
                res = solve_optimization("target_contribution", sub_bounds, refund_scenario, target_contribution_inr, gross_margin_rate)
        else:
            res = solve_optimization("target_contribution", bounds, refund_scenario, target_contribution_inr, gross_margin_rate)

        sol = res["best_solution"]
        cm_val = float(sol["financials"]["cm_after_store"]) if sol else None
        cm_clean = (0.0 if abs(cm_val) < 0.005 else round(cm_val, 2)) if cm_val is not None else None
        cmo_val = float(sol["financials"]["cm_after_per_order"]) if (sol and sol["financials"]["cm_after_per_order"] is not None) else None
        cmo_clean = (0.0 if abs(cmo_val) < 0.005 else round(cmo_val, 2)) if cmo_val is not None else None
        results.append({
            "strategy_id": key,
            "label": label,
            "description": desc,
            "status": res["status"],
            "feasible": res["status"] != "INFEASIBLE" and res["status"] != "INVALID_INPUT",
            "cm_after_store": cm_clean,
            "cm_before_store": round(float(sol["financials"]["cm_before_store"]), 2) if sol else None,
            "cm_per_order": cmo_clean,
            "delta_cm_after_inr": res.get("delta_cm_after_inr"),
            "intervention_score": round(float(sol["intervention_score"]), 4) if sol else None,
            "intervention_pct_rms": round(float(sol["intervention_pct_rms"]), 2) if sol else None,
            "downside_refund_exposure_inr": round(float(sol["downside_refund_exposure_inr"]), 2) if sol else None,
            "values": sol["values"] if sol else None,
            "changes": sol["changes"] if sol else None,
            "binding_constraints": res.get("binding_constraints", []),
            "infeasibility_reason": res.get("infeasibility_reason"),
            "scenarios": sol["scenarios"] if sol else None,
        })
    return results


def exhaustive_grid_benchmark(
    bounds: dict[str, VariableBound],
    refund_scenario: str = "A",
    grid_points_per_var: int = 5,
    gross_margin_rate: float = 0.22,
) -> dict[str, Any]:
    """Exhaustive discrete grid enumeration for validating solver quality on small problems."""
    free = [n for n in DEFAULT_VARIABLE_ORDER if not bounds[n].locked]
    axes = []
    for n in free:
        b = bounds[n]
        if VARIABLE_SPECS[n].is_integer:
            axes.append(_candidate_integers(b, max_candidates=grid_points_per_var))
        else:
            axes.append(list(np.linspace(b.lower, b.upper, num=grid_points_per_var)))

    best_cm = -float("inf")
    best_vals: dict[str, float] | None = None
    count = 0
    for combo in itertools.product(*axes):
        vals = {n: float(bounds[n].baseline) for n in DEFAULT_VARIABLE_ORDER}
        for n, v in zip(free, combo):
            vals[n] = float(v)
        cm = float(compute_scenario(vector_to_inputs(vals, refund_scenario, gross_margin_rate))["cm_after_store"])
        count += 1
        if cm > best_cm:
            best_cm = cm
            best_vals = vals
    return {"points_evaluated": count, "best_cm_after_store": best_cm, "best_values": best_vals}

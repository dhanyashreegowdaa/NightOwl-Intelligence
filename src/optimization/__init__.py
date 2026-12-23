"""Phase 8B — Strategic Profitability Optimizer package."""

from src.optimization.constraints import (
    DEFAULT_VARIABLE_ORDER,
    VariableBound,
    load_baseline_context,
    resolve_scope_baseline,
    validate_variable_bounds,
)
from src.optimization.objectives import (
    OBJECTIVE_DEFINITIONS,
    compute_intervention_metrics,
    evaluate_candidate,
)
from src.optimization.pareto import compute_pareto_analysis
from src.optimization.portfolio import evaluate_portfolio, run_preset_portfolios
from src.optimization.solver import (
    exhaustive_grid_benchmark,
    solve_optimization,
    solve_strategy_archetypes,
)
from src.optimization.stress_testing import evaluate_stress_suite

__all__ = [
    "DEFAULT_VARIABLE_ORDER",
    "OBJECTIVE_DEFINITIONS",
    "VariableBound",
    "compute_intervention_metrics",
    "compute_pareto_analysis",
    "evaluate_candidate",
    "evaluate_portfolio",
    "evaluate_stress_suite",
    "exhaustive_grid_benchmark",
    "load_baseline_context",
    "resolve_scope_baseline",
    "run_preset_portfolios",
    "solve_optimization",
    "solve_strategy_archetypes",
    "validate_variable_bounds",
]

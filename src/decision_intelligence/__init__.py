"""Phase 8D — Explainable Decision Intelligence package for NightOwl Intelligence.

Integrates historical unit economics, diagnostic driver attribution, ITT experiment
evidence, Phase 8A demand forecasts, Phase 8B constrained optimization / stress /
portfolio evaluation, MCDA preference scoring, regret analysis, market/store action
registers, phased execution planning, and decision monitoring.

Zero duplicated financial formulas: every scenario and sensitivity evaluation reuses
`src.dashboard.simulator.compute_scenario` and existing validated Phase 8A/8B services.
"""

from src.decision_intelligence.orchestration import analyze_decision, get_capabilities

__all__ = ["analyze_decision", "get_capabilities"]

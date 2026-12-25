"""Deterministic intent, entity, scope, constraint, and follow-up router for Research Intelligence.

Architecture (Phase 8C Final Quality Gate):
  1. Text normalization (hyphens, unicode dashes, currency tokens, common misspellings, city aliases).
  2. Off-topic domain guard (before analytical routing).
  3. Structured extraction of scope (city/store/scenario/horizon), explicit constraints
     (locked volume, fee restoration/churn, monthly timeframe mention), and premise flags.
  4. Priority-ordered intent resolution preferring specific business constraints over
     generic keywords:
       - Official Q1–Q12 exact / alias lookups
       - Compound locked-volume break-even (`optimizer_locked_volume`)
       - Store portfolio / hubs / footprint reductions (`store_portfolio`)
       - Stress-test / downside / resilience (`stress_test_comparison`)
       - Pareto frontier (`pareto_frontier`)
       - Forecasting & future projections (`forecast_analysis`) — ahead of historical weekly
       - Strategy optimization / archetype comparison (`strategy_optimization`)
       - Experiment / fee restoration / churn / elasticity (`experiment_analysis`)
       - Refund sensitivity (`refund_sensitivity`)
       - Executive synthesis / scaling / expansion (`executive_synthesis`)
       - Break-even density (`break_even_analysis`)
       - Explicit hourly breakdown (`hourly_profitability`) — distinct from night operating window
       - Historical weekly trend (`weekly_performance`)
       - Store / City comparisons
       - Data quality / Metric methodology
       - Financial performance / profitability / losses (`financial_performance`)
       - Scenario simulation / Contextual follow-up / Honest UNSUPPORTED
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from src.research.schemas import ConversationTurn, RefundScenario, ResearchScope


CITIES = ("Bengaluru", "Mumbai", "Gurugram", "Hyderabad")
STORE_PATTERN = re.compile(r"\b(S(?:BEN|MUM|GUR|HYD)0[0-3])\b", re.IGNORECASE)
Q_PATTERN = re.compile(r"\bQ\s*(1[0-2]|[1-9])\b", re.IGNORECASE)

_CITY_ALIASES: list[tuple[str, str]] = [
    ("bengaluru", r"\b(bengaluru|bangalore|bengalore|blr)\b"),
    ("mumbai", r"\b(mumbai|bombay|bom)\b"),
    ("gurugram", r"\b(gurugram|gurgaon|ggn)\b"),
    ("hyderabad", r"\b(hyderabad|hyd|hyderbad)\b"),
]

_SPELLING_NORMALIZATIONS: list[tuple[str, str]] = [
    (r"\bcitey\b", "city"),
    (r"\bcitys\b", "cities"),
    (r"\bordr\b", "order"),
    (r"\bordrs\b", "orders"),
    (r"\bprofittable\b", "profitable"),
    (r"\bprofitablity\b", "profitability"),
    (r"\bdelivry\b", "delivery"),
    (r"\bdeliverys\b", "deliveries"),
    (r"\bforcast\b", "forecast"),
    (r"\bforecats\b", "forecast"),
    (r"\bexperimnt\b", "experiment"),
    (r"\bbreakeven\b", "break even"),
    (r"\bbalancd\b", "balanced"),
    (r"\bcontributon\b", "contribution"),
    (r"\brefnd\b", "refund"),
    (r"\brs\.?\s*(\d)", r"INR \1"),
    (r"\b₹\s*(\d)", r"INR \1"),
]

OFFICIAL_Q_ALIASES: list[tuple[str, str]] = [
    ("Q1", r"\btotal delivered orders\b|\ball 16 weeks\b|\bcleaned delivered orders\b"),
    ("Q2", r"\bnet gmv by city\b|\branked descending\b"),
    ("Q3", r"\bpercentage of orders.*night\b|\bnight order share\b"),
    ("Q4", r"\baverage gross gmv\b|\bday and night aov\b|\border weighted average\b"),
    ("Q5", r"\bon time delivery\b|\bsla attainment\b|\bdelivered_minutes\b"),
    ("Q6", r"\bcontribution margin per order\b|\bofficial revenue and cost formulas\b"),
    ("Q7", r"\bmost negative contribution\b|\bworst city.*per night order\b"),
    ("Q8", r"\bnight repeat rate\b|\bat least two night\b"),
    ("Q9", r"\brefund rate\b|\brefunded gmv divided by\b"),
    ("Q10", r"\bduplicate order rows removed\b|\bhow were duplicate\b|\bduplicates removed\b"),
    ("Q11", r"\butc\b|\braw rows with timestamps\b|\btimestamps standardized\b"),
    ("Q12", r"\brelative percentage lift\b|\borders? per assigned user\b|\bq12\b"),
]


@dataclass
class RoutePlan:
    intent: str
    scope: ResearchScope
    tools: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    official_question_id: str | None = None
    clarification_prompt: str | None = None
    unsupported_reason: str | None = None
    lock_volume: bool = False
    is_follow_up: bool = False
    premise_flags: list[str] = field(default_factory=list)
    constraints: dict[str, Any] = field(default_factory=dict)


def normalize_query(question: str) -> str:
    """Normalize punctuation, hyphenated windows, currency prefixes, and minor misspellings."""
    s = question.strip().lower()
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2212", "-")
    # Replace hyphens between word characters with spaces ("midnight-to-4am" -> "midnight to 4am", "next-week" -> "next week")
    s = re.sub(r"(?<=[a-z0-9])-(?=[a-z0-9])", " ", s)
    for pat, repl in _SPELLING_NORMALIZATIONS:
        s = re.sub(pat, repl, s, flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s)
    return s


def _detect_city(ql: str, fallback: str | None) -> str | None:
    hits: list[str] = []
    for canonical, pat in _CITY_ALIASES:
        if re.search(pat, ql):
            hits.append(canonical.capitalize())
    # If question explicitly compares two cities, leave city unfiltered so both appear!
    if len(hits) == 1:
        return hits[0]
    if len(hits) >= 2:
        return None
    return fallback


def _detect_store(q: str, fallback: str | None) -> str | None:
    m = STORE_PATTERN.search(q)
    return m.group(1).upper() if m else fallback


def _detect_scenario(ql: str, default: RefundScenario) -> RefundScenario:
    if re.search(r"\bscenario\s*c\b|100%\s*refund|full refund loss", ql):
        return "C"
    if re.search(r"\bscenario\s*b\b|22%\s*refund|margin reversal", ql):
        return "B"
    if re.search(r"\bscenario\s*a\b|official pre refund|0%\s*refund", ql):
        return "A"
    return default


def _detect_horizon(ql: str, default: int) -> int:
    if re.search(r"\b(14|fourteen)\s*(day|night|d)s?\b|\b(two|2)\s*weeks?\b|\bfortnight\b", ql):
        return 14
    if re.search(r"\b(7|seven)\s*(day|night|d)s?\b|\bnext\s+week\b|\bone\s*week\b|\b1\s*week\b", ql):
        return 7
    return default if default in (7, 14) else 7


def _detect_premise_flags(ql: str) -> list[str]:
    flags: list[str] = []
    if re.search(r"2\s*/\s*10|20%\s*prob|survival.*prob|prob.*success", ql):
        flags.append("STRESS_PROBABILITY_MISCONCEPTION")
    if re.search(r"globally optimal|global optimum|universal best", ql):
        flags.append("GLOBAL_OPTIMALITY_MISCONCEPTION")
    if re.search(r"significantly increase.*conversion|conversion.*significant|improve.*conversion", ql):
        flags.append("CONVERSION_SIGNIFICANCE_CHECK")
    if re.search(r"guarantee.*keep ordering|preserve.*demand.*fee|elasticity|restoring.*fee|reinstat.*fee|0%\s*churn|zero\s*churn|\bchurn\b", ql):
        flags.append("ELASTICITY_MISCONCEPTION")
    if re.search(r"live prediction|today'?s orders|real time forecast|live feed", ql):
        flags.append("LIVE_FORECAST_MISCONCEPTION")
    if re.search(r"closing\s+(8|eight|half).*profitable|make night operations profitable|shutting down half", ql):
        flags.append("PORTFOLIO_PROFITABILITY_CHECK")
    if re.search(r"scenario\s*a.*guarantee|sufficient.*refund adjusted", ql):
        flags.append("REFUND_SCENARIO_A_CHECK")
    if re.search(r"net profit|company wide profit", ql):
        flags.append("CONTRIBUTION_VS_NET_PROFIT")
    if re.search(r"\bevery month\b|\bmonthly\b|\bper month\b", ql):
        flags.append("PERIOD_GRANULARITY_MONTH_CHECK")
    return flags


def _extract_constraints(ql: str) -> dict[str, Any]:
    constraints: dict[str, Any] = {}
    if re.search(
        r"\b(without|no)\s+(?:\w+\s+){0,2}(volume|demand|order|orders|growth)\b"
        r"|\b(lock|freeze|hold)\s+(?:\w+\s+){0,2}(volume|demand|order|orders)\s*(?:flat|constant|unchanged|locked|steady|same|fixed)?\b"
        r"|\bkeep\s+(?:\w+\s+){0,2}(volume|demand|order|orders)\s+(?:flat|constant|unchanged|locked|steady|same|fixed)\b"
        r"|\b(volume|demand|order|orders)\s+(?:stays?|remains?|held|kept|is)\s+(flat|constant|unchanged|locked)\b"
        r"|\b(flat|constant|unchanged|locked)\s+(?:order\s+)?(volume|demand|orders?)\b",
        ql,
    ):
        constraints["locked_volume"] = True
    if re.search(r"\b(two|2)\s*weeks?\b|\b14\s*(day|night)s?\b", ql):
        constraints["horizon_days"] = 14
    elif re.search(r"\bnext\s+week\b|\b7\s*(day|night)s?\b", ql):
        constraints["horizon_days"] = 7
    m_hubs = re.search(r"\b(10|ten|8|eight|4|four|1|one)\s*(stores?|hubs?|dark stores?)\b", ql)
    if m_hubs:
        constraints["mentioned_store_count"] = m_hubs.group(1)
    if re.search(r"\bscenario\s*b\b", ql) and re.search(r"\b(and|vs|versus|c)\b", ql) and re.search(r"\bscenario\s*c\b|\bb and c\b|\ba,\s*b", ql):
        constraints["compare_refund_scenarios"] = True
    return constraints


def route_question(
    question: str,
    *,
    city: str | None = None,
    store_id: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    refund_scenario: RefundScenario = "A",
    horizon_days: int = 7,
    context: list[ConversationTurn] | None = None,
) -> RoutePlan:
    """Resolve question intent, scope, explicit constraints, approved tools, and follow-up state."""
    q = question.strip()
    ql = normalize_query(q)

    # 0. Strict off-topic domain guard (prevents false hits on "weather in Mumbai", "Bitcoin", "marketing slogan")
    if re.search(
        r"\b(weather|rain|temperature|bitcoin|crypto|ethereum|stock price|zomato|swiggy stock|"
        r"movie|cricket|football|poem|translate|recipe|quantum|celebrity|horoscope|"
        r"marketing slogan|slogan|personal income tax|income tax|tax return|joke|essay|lyrics)\b",
        ql,
    ):
        return RoutePlan(
            intent="unsupported",
            scope=ResearchScope(city=city, store_id=store_id, refund_scenario=refund_scenario, horizon_days=horizon_days),
            unsupported_reason=(
                "This question falls outside the validated NightOwl Intelligence analytical scope "
                "(Zippto late-night profitability, A/B experiment, Phase 8A forecasts, Phase 8B optimizer, "
                "store portfolio, data quality, and official competition questions Q1–Q12)."
            ),
        )

    prev = context[-1] if context else None
    is_follow_up = bool(prev and re.search(r"^(what about|how about|and\s|compare (it|that)|show (it|that)|under scenario|now |in |also )", ql))

    eff_city = _detect_city(ql, city or (prev.scope.city if is_follow_up and prev and prev.scope else None))
    eff_store = _detect_store(q, store_id or (prev.scope.store_id if is_follow_up and prev and prev.scope else None))
    eff_scen = _detect_scenario(ql, refund_scenario)
    eff_hor = _detect_horizon(ql, horizon_days)
    eff_start = start_date or (prev.scope.start_date if is_follow_up and prev and prev.scope else "2026-09-28")
    eff_end = end_date or (prev.scope.end_date if is_follow_up and prev and prev.scope else "2026-11-22")

    scope = ResearchScope(
        city=eff_city,
        store_id=eff_store,
        start_date=eff_start,
        end_date=eff_end,
        refund_scenario=eff_scen,
        horizon_days=eff_hor,
    )
    premise_flags = _detect_premise_flags(ql)
    constraints = _extract_constraints(ql)
    base_scope_args = {
        "start_date": eff_start,
        "end_date": eff_end,
        "city": eff_city,
        "store_id": eff_store,
        "refund_scenario": eff_scen,
        "band": "night",
    }

    # 1. Explicit Official Business Questions (Q1–Q12)
    if re.search(r"\b(all 12|official 12|12 official|official business questions?|answer table)\b", ql):
        return RoutePlan(intent="official_business_questions", scope=scope, tools=[("get_business_question", {"question_id": None})], premise_flags=premise_flags, constraints=constraints)
    qm = Q_PATTERN.search(q)
    if qm:
        qid = f"Q{qm.group(1)}"
        return RoutePlan(intent="official_business_questions", scope=scope, tools=[("get_business_question", {"question_id": qid})], official_question_id=qid, premise_flags=premise_flags, constraints=constraints)
    for qid, pat in OFFICIAL_Q_ALIASES:
        if re.search(pat, ql):
            if qid in ("Q10", "Q11", "Q8", "Q5") or re.search(r"\bofficial\b", ql):
                extra: list[tuple[str, dict[str, Any]]] = [("get_business_question", {"question_id": qid})]
                if qid in ("Q10", "Q11"):
                    extra.append(("get_data_quality_summary", {}))
                return RoutePlan(
                    intent="official_business_questions" if qid not in ("Q10", "Q11") else "data_quality",
                    scope=scope,
                    tools=extra,
                    official_question_id=qid,
                    premise_flags=premise_flags,
                    constraints=constraints,
                )

    # 2. Compound locked-volume break-even optimization (highest constraint priority!)
    if constraints.get("locked_volume") and re.search(r"(break even|profitable|reach|cost|pricing|tweaks?|basket|fee|rider|fixed|viab|optimiz)", ql):
        return RoutePlan(
            intent="optimizer_locked_volume",
            scope=scope,
            tools=[
                ("get_overview_metrics", base_scope_args),
                ("run_strategy_optimization", {
                    "scope_level": "store" if eff_store else ("city" if eff_city else "overall"),
                    "entity_id": eff_store or eff_city,
                    "baseline_mode": "historical",
                    "forecast_horizon": eff_hor,
                    "refund_scenario": eff_scen,
                    "objective": "break_even",
                    "lock_orders_per_store_night": True,
                    "lock_store_nights": True,
                    "include_pareto": False,
                }),
                ("get_refund_sensitivity", {"city": eff_city}),
                ("get_stress_test_results", {}),
            ],
            lock_volume=True,
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 3. Store Portfolio / hubs / footprint changes (ahead of city comparison!)
    if re.search(r"\b(portfolio|hubs?|selective hub|core metro|dark stores?.*(half|shut|close|pause|reduce)|"
                 r"(keep|reduce|close|closing|shut|shutting|pause|pausing|exit|drop)\b.{0,28}\b(stores?|hubs?|dark stores?|outlets?)|"
                 r"half the (dark )?stores?|how many stores?|store configuration)\b", ql):
        return RoutePlan(
            intent="store_portfolio",
            scope=scope,
            tools=[
                ("get_overview_metrics", base_scope_args),
                ("evaluate_store_portfolio", {
                    "avoidable_fixed_cost_pct": 70.0,
                    "demand_transfer_pct": 0.0,
                    "refund_scenario": eff_scen,
                }),
                ("get_city_profitability", base_scope_args),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 4. Stress-test comparison / downside resilience / worst-case (ahead of generic break-even!)
    if re.search(r"\b(stress test|resilien\w*|2\s*/\s*10|survival|worst case|worst downside|hurts? least|downside scenario|downside shock|robust\w*)\b", ql):
        return RoutePlan(
            intent="stress_test_comparison",
            scope=scope,
            tools=[
                ("get_strategy_comparison", {}),
                ("get_stress_test_results", {}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 5. Pareto frontier
    if re.search(r"\b(pareto|frontier|non dominated|trade off curve)\b", ql):
        return RoutePlan(
            intent="pareto_frontier",
            scope=scope,
            tools=[
                ("get_pareto_frontier", {}),
                ("get_strategy_comparison", {}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 6. Forecasting & future projections (strictly ahead of historical weekly_performance!)
    if re.search(r"\b(forecast\w*|predict\w*|projection\w*|projected|next week|two weeks?|2 weeks?|fortnight|next 7|next 14|7 night|14 night|gbr|wape|backtest\w*|holdout|live prediction|today'?s orders|project\b.{0,24}\b(volume|demand|orders?))\b", ql):
        tools: list[tuple[str, dict[str, Any]]] = [
            ("get_forecast", {"horizon_days": eff_hor, "city": eff_city, "store_id": eff_store, "refund_scenario": eff_scen}),
        ]
        if re.search(r"(viable|cost structure|absorb|cover|break even|fixed|dark store|expense|risk)", ql):
            tools.append(("get_unit_economics", base_scope_args))
        return RoutePlan(intent="forecast_analysis", scope=scope, tools=tools, premise_flags=premise_flags, constraints=constraints)

    # 7. Strategy Optimization / fewest levers / archetypes
    if re.search(r"\b(best strategy|which strategy|lowest intervention|minimum intervention|fewer levers|fewest levers|balanced strategy|balanced options?|globally optimal|global optimum|optimiz\w*|demand led|basket led|rider efficiency|fee restoration|fixed cost reduction|reach break even|options?.*break even)\b", ql):
        return RoutePlan(
            intent="strategy_optimization",
            scope=scope,
            tools=[
                ("get_strategy_comparison", {}),
                ("get_stress_test_results", {}),
                ("get_pareto_frontier", {}),
                ("get_experiment_results", {}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 8. Experiment / A/B / free delivery / fee reinstatement / churn / elasticity
    if re.search(r"\b(experiment|a/b|free delivery|conversion|elasticity|fee restoration|restor\w*.*fee|reinstat\w*.*fee|churn|retention|keep ordering|cannibaliz\w*|itt|holm|cuped|sample ratio|srm|treatment|control|p value|profitable demand)\b", ql):
        return RoutePlan(
            intent="experiment_analysis",
            scope=scope,
            tools=[
                ("get_experiment_results", {}),
                ("get_business_question", {"question_id": "Q12"}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 9. Refund sensitivity / Scenario A vs B vs C
    if re.search(r"\b(refund\w*|scenario\s*a|scenario\s*b|scenario\s*c|sensitivity)\b", ql):
        return RoutePlan(
            intent="refund_sensitivity",
            scope=scope,
            tools=[
                ("get_refund_sensitivity", {"city": eff_city}),
                ("get_strategy_comparison", {}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 9b. Phase 8D Explainable Decision Intelligence (specific decision/driver/regret/reversal/monitoring queries)
    if re.search(r"\b(shapley|driver attribution|driver analysis|financial driver|contribution waterfall breakdown|why did contribution change)\b", ql):
        return RoutePlan(
            intent="decision_driver_analysis",
            scope=scope,
            tools=[("get_financial_driver_analysis", {"scope_level": "store" if eff_store else ("city" if eff_city else "overall"), "entity_id": eff_store or eff_city, "refund_scenario": eff_scen})],
            premise_flags=premise_flags,
            constraints=constraints,
        )
    if re.search(r"\b(regret analysis|minimax regret|risk register|what could go wrong|strategy risk)\b", ql):
        return RoutePlan(
            intent="decision_risk_assessment",
            scope=scope,
            tools=[("get_strategy_risk_assessment", {"scope_level": "overall", "refund_scenario": eff_scen})],
            premise_flags=premise_flags,
            constraints=constraints,
        )
    if re.search(r"\b(reversal condition|what would change (the )?decision|weight sensitivity|ranking flip|flip the rank)\b", ql):
        return RoutePlan(
            intent="decision_reversal_conditions",
            scope=scope,
            tools=[("get_decision_reversal_conditions", {"profile": "cfo", "refund_scenario": eff_scen})],
            premise_flags=premise_flags,
            constraints=constraints,
        )
    if re.search(r"\b(monitoring scorecard|kpi guardrail|decision trigger|early warning threshold)\b", ql):
        return RoutePlan(
            intent="decision_monitoring_scorecard",
            scope=scope,
            tools=[("get_monitoring_scorecard", {"refund_scenario": eff_scen})],
            premise_flags=premise_flags,
            constraints=constraints,
        )
    if re.search(r"\b(market action plan|store action register|city action plan|explainable decision|decision matrix|compare management strategies)\b", ql):
        return RoutePlan(
            intent="decision_intelligence_summary",
            scope=scope,
            tools=[
                ("get_decision_recommendation", {"scope_level": "overall", "refund_scenario": eff_scen, "profile": "cfo"}),
                ("get_market_action_plan", {"refund_scenario": eff_scen}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 10. Executive Decision Synthesis / expansion / scaling
    if re.search(r"\b(should zippto|should leadership|expand\w* night|scale up|roll out|more markets?|cfo|recommend\w*|executive decision|what should management|test next|action plan|next step|discontinue)\b", ql):
        return RoutePlan(
            intent="executive_synthesis",
            scope=scope,
            tools=[
                ("get_cfo_recommendation", {}),
                ("get_overview_metrics", base_scope_args),
                ("get_experiment_results", {}),
                ("get_strategy_comparison", {}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 10b. Explicit store-level comparison (takes precedence over generic break-even density when comparing stores)
    if eff_store or re.search(r"\b(store level|which (dark )?store|worst (dark )?store|best (dark )?store|closest to break even|individual (dark )?store|rest of the stores|16 (dark )?stores|compare.*stores?)\b", ql):
        return RoutePlan(
            intent="store_comparison",
            scope=scope,
            tools=[
                ("get_store_profitability", base_scope_args),
                ("get_city_profitability", base_scope_args),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 11. Break-even analysis
    if re.search(r"\b(break even|orders per store night|density|47\.22|48 orders|required basket)\b", ql):
        return RoutePlan(
            intent="break_even_analysis",
            scope=scope,
            tools=[
                ("get_break_even", base_scope_args),
                ("get_unit_economics", base_scope_args),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 12. Explicit hourly breakdown (distinct from overall "midnight to 4am" night window!)
    if re.search(r"\b(hourly|by hour|each hour|every hour|which hour|hour of the day|00:00 to 23:00|hour by hour|rider cost by hour|peak hour)\b", ql):
        return RoutePlan(
            intent="hourly_profitability",
            scope=scope,
            tools=[("get_hourly_profitability", {**base_scope_args, "band": "all"})],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 13. Historical weekly performance
    if re.search(r"\b(weekly|week by week|trend|pre launch|post launch|time series|over time)\b", ql):
        return RoutePlan(
            intent="weekly_performance",
            scope=scope,
            tools=[("get_weekly_profitability", {"start_date": "2026-08-03", "end_date": "2026-11-22", "city": eff_city})],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 14. Store comparison (explicit store ID or store-level comparison)
    if eff_store or re.search(r"\b(store level|which store|worst store|best store|individual store|rest of the stores|16 stores)\b", ql):
        return RoutePlan(
            intent="store_comparison",
            scope=scope,
            tools=[
                ("get_store_profitability", base_scope_args),
                ("get_city_profitability", base_scope_args),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 15. Data quality / methodology (ahead of generic city/financial terms)
    if re.search(r"\b(data quality|duplicate\w*|dedup\w*|utc|ist|timezone|sha 256|clean(ing|ed)|integrity|audit|orphan|test order)\b", ql):
        return RoutePlan(
            intent="data_quality",
            scope=scope,
            tools=[
                ("get_data_quality_summary", {}),
                ("get_business_question", {"question_id": "Q10"}),
                ("get_business_question", {"question_id": "Q11"}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    if re.search(r"\b(definition|formula|methodology|how is .* calculated|denominator|what is contribution)\b", ql):
        return RoutePlan(
            intent="metric_methodology",
            scope=scope,
            tools=[("get_metric_definition", {"metric_id": None})],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 16. City comparison (handles explicit city mentions, aliases, city pairs like BLR vs HYD, rankings)
    if eff_city or re.search(r"\b(city|cities|markets?|worst city|best city|bengaluru|bangalore|bengalore|blr|mumbai|bombay|bom|gurugram|gurgaon|ggn|hyderabad|hyd|hyderbad|regional|performs? worst|loses? the most|rank.*(markets?|cities))\b", ql):
        return RoutePlan(
            intent="city_comparison",
            scope=scope,
            tools=[
                ("get_city_profitability", base_scope_args),
                ("get_break_even", base_scope_args),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 17. Overall financial performance / night profitability / losses / late-night operating window
    if re.search(r"\b(viable|viability|lose money|losing money|making money|make money|loss\w*|profit\w*|unprofitable|contribution|margin|unit economics|waterfall|revenue|cost|aov|basket|packaging|rider|fixed cost|overview|kpi|summary|night delivery|late night|midnight to 4am|midnight to 04:00|night owl)\b", ql):
        return RoutePlan(
            intent="financial_performance",
            scope=scope,
            tools=[
                ("get_overview_metrics", base_scope_args),
                ("get_unit_economics", base_scope_args),
                ("get_refund_sensitivity", {"city": eff_city}),
            ],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 18. Scenario simulation
    if re.search(r"\b(simulat\w*|what if|scenario)\b", ql):
        return RoutePlan(
            intent="scenario_simulation",
            scope=scope,
            tools=[("run_profitability_scenario", {"refund_scenario": eff_scen})],
            premise_flags=premise_flags,
            constraints=constraints,
        )

    # 19. Contextual follow-up without new keywords
    if is_follow_up and prev and prev.intent:
        return route_question(
            prev.question + " " + q,
            city=eff_city,
            store_id=eff_store,
            start_date=eff_start,
            end_date=eff_end,
            refund_scenario=eff_scen,
            horizon_days=eff_hor,
            context=[],
        )

    # 20. Honest UNSUPPORTED
    return RoutePlan(
        intent="unsupported",
        scope=scope,
        unsupported_reason=(
            "This question falls outside the validated NightOwl Intelligence analytical scope "
            "(Zippto late-night profitability, A/B experiment, Phase 8A forecasts, Phase 8B optimizer, "
            "store portfolio, data quality, and official competition questions Q1–Q12)."
        ),
    )

"""Structured risk register, deterministic stress resilience & scenario-based regret analysis.

IMPORTANT:
- Stress survival counts (e.g., X/10 viable) reflect deterministic assumption shocks,
  NOT statistical probabilities.
- Regret analysis compares FIXED candidate strategies across the 10 deterministic
  shocks (`regret(s, k) = max_s' CM(s', k) - CM(s, k)`).
"""

from __future__ import annotations

from typing import Any

from src.decision_intelligence.schemas import RiskRegisterItem
from src.optimization.stress_testing import STRESS_SUITE, evaluate_stress_suite


def build_risk_register(
    baseline_cm_a: float,
    baseline_cm_c: float,
    refund_exposure_gap: float,
    worst_city_loss: str,
    worst_city_po: str,
    experiment_summary: dict[str, Any] | None = None,
    forecast_meta: dict[str, Any] | None = None,
) -> list[RiskRegisterItem]:
    """Build evidence-backed 12-item strategic risk register dynamically grounded in actual values."""
    exp_lift = experiment_summary.get("orders_lift_pct", 14.85) if experiment_summary else 14.85
    exp_cm_delta = experiment_summary.get("var_cm_diff_inr", -12.48) if experiment_summary else -12.48
    fc_wape = forecast_meta.get("holdout_7d", {}).get("wape_pct", 14.53) if forecast_meta else 14.53
    fc_cov80 = forecast_meta.get("holdout_coverage_80_pct", 83.93) if forecast_meta else 83.93

    return [
        RiskRegisterItem(
            risk_id="RSK-01",
            title="Refund Accounting Ambiguity (Scenarios A vs. B vs. C)",
            category="Financial",
            severity="CRITICAL",
            evidence_basis="Official cost_sheet.json leaves refund reversal unspecified; Scen A/B/C span ₹3.79L exposure.",
            exposure_estimate=f"₹{refund_exposure_gap:,.2f} swing (Scen A ₹{baseline_cm_a:,.0f} → Scen C ₹{baseline_cm_c:,.0f})",
            likelihood_note="Accounting policy risk (not probabilistic): depends on supplier/platform recovery terms.",
            mitigation="Confirm actual net refund loss rate with Finance before approving any expansion capital.",
            owner_role="CFO / Financial Controller",
            reversal_trigger="Verified net refund reversal > 40% of refunded GMV pushes even top cities deeper negative.",
        ),
        RiskRegisterItem(
            risk_id="RSK-02",
            title="Unobserved Fee Elasticity & Churn on Fee Restoration",
            category="Experiment",
            severity="CRITICAL",
            evidence_basis=f"Free-delivery experiment lifted orders +{exp_lift:.2f}% while cutting var CM by ₹{abs(exp_cm_delta):.2f}/user.",
            exposure_estimate="If 20% volume drops under ₹25 fee without basket lift, fixed-cost absorption deteriorates sharply.",
            likelihood_note="Behavioral risk: zero-price vs positive-fee effects are non-linear; ₹25+ untested.",
            mitigation="Run CFO Memo v1.1 proposed 3-arm pricing/MOV pilot (n=7,415/arm Bonferroni) before network rollout.",
            owner_role="Head of Growth & Pricing",
            reversal_trigger="Pilot retention falls below predefined margin-neutrality guardrail vs. control.",
        ),
        RiskRegisterItem(
            risk_id="RSK-03",
            title="Undocumented Experiment Randomization Mechanism",
            category="Experiment",
            severity="HIGH",
            evidence_basis="ITT assignment table contains 42,000 customers; assignment script/stratification log not included.",
            exposure_estimate="Potential hidden confounding in causal estimates despite balanced observed checks.",
            likelihood_note="Methodological caveat: SRM pass does not prove valid randomization.",
            mitigation="Require engineering audit of assignment code and deterministic hashing in future experiments.",
            owner_role="Data Engineering / Analytics Lead",
            reversal_trigger="Audit reveals non-random targeting or treatment leakage across customer cohorts.",
        ),
        RiskRegisterItem(
            risk_id="RSK-04",
            title="Fixed Dark-Store Cost Avoidability Overestimation",
            category="Financial",
            severity="HIGH",
            evidence_basis="₹2,300/store-night may include semi-fixed leases, security, and minimum staffing commitments.",
            exposure_estimate="Portfolio benefit flips significantly between 50%, 70%, and 100% avoidable fixed-cost assumptions.",
            likelihood_note="Contractual risk: varies by dark store and city lease structure.",
            mitigation="Audit store-level labor rosters, utility meters, and lease terms before pausing any hub.",
            owner_role="COO / Real Estate & Ops",
            reversal_trigger="Avoidable fixed cost verified < 40%, making selective pausing worse than continuing.",
        ),
        RiskRegisterItem(
            risk_id="RSK-05",
            title="Short 56-Night Forecast Horizon & Seasonality Blindness",
            category="Forecast",
            severity="MEDIUM",
            evidence_basis=f"Phase 8A gbr_pooled trained on 8 weeks (holdout 7d WAPE {fc_wape:.2f}%, 80% cov {fc_cov80:.1f}%).",
            exposure_estimate="Cannot detect annual festive, weather, exam-season, or competitor-promo regime shifts.",
            likelihood_note="Data-horizon limitation; residual intervals are empirical/exploratory only.",
            mitigation="Retrain rolling window weekly and trigger manual override during known festive/weather events.",
            owner_role="ML / Forecasting Lead",
            reversal_trigger="Rolling 14-day WAPE exceeds 22% or empirical 80% interval coverage drops below 65%.",
        ),
        RiskRegisterItem(
            risk_id="RSK-06",
            title="Last-Mile Night Rider Cost Inflation",
            category="Operational",
            severity="HIGH",
            evidence_basis="Baseline rider cost is ₹58.00/order (89.2% of variable cost, far above ₹7 packaging).",
            exposure_estimate="+15% rider surge (+₹8.70/order) adds ~₹2.55L deficit over 56 nights at current volume.",
            likelihood_note="Labor-supply sensitivity during 00:00–04:00 IST hours.",
            mitigation="Test multi-order batching and zone-based rider incentives without breaching SLA guardrails.",
            owner_role="COO / Fleet Operations",
            reversal_trigger="Sustained night rider cost > ₹63/order without compensating fee/basket gain.",
        ),
        RiskRegisterItem(
            risk_id="RSK-07",
            title="Regional Concentration & Uneven Store Performance",
            category="Operational",
            severity="HIGH",
            evidence_basis=f"Worst total loss: {worst_city_loss}; worst per-order loss: {worst_city_po}; only 1/16 stores positive.",
            exposure_estimate="Loss-making outer hubs drag aggregate viability even when Bengaluru approaches break-even.",
            likelihood_note="Observed historical dispersion across 16 night-enabled stores.",
            mitigation="Differentiate city playbooks (pilot growth in Bengaluru/Mumbai; diagnostic review in Gurugram/Hyderabad).",
            owner_role="City Ops Leads",
            reversal_trigger="Same-city demand transfer falls to 0% or cannibalizes daytime loyalty.",
        ),
        RiskRegisterItem(
            risk_id="RSK-08",
            title="Basket Compression & Low-MOV Subsidization",
            category="Financial",
            severity="MEDIUM",
            evidence_basis="Night AOV (₹475.08) trails Day AOV (₹575.30) by ₹100.22; small orders fail to cover ₹65 variable cost.",
            exposure_estimate="13.6% of night orders currently generate negative variable contribution even before fixed costs.",
            likelihood_note="Observed product-mix behavior during late-night convenience missions.",
            mitigation="Test ₹550–₹700 MOV threshold hypotheses for waived fees (label as untested hypotheses).",
            owner_role="Category & Pricing Lead",
            reversal_trigger="MOV threshold reduces total night net contribution due to basket abandonment.",
        ),
        RiskRegisterItem(
            risk_id="RSK-09",
            title="Cross-Channel Daytime Retention / Cannibalization Risk",
            category="Experiment",
            severity="MEDIUM",
            evidence_basis="Experiment showed no statistically significant daytime cannibalization (does not prove zero effect).",
            exposure_estimate="Unobserved indirect churn if night-service pauses disappoint high-LTV daytime customers.",
            likelihood_note="Long-term cohort effect outside 8-week observation window.",
            mitigation="Track 30-day daytime order frequency and retention for cohorts affected by any pilot.",
            owner_role="Head of Growth & CRM",
            reversal_trigger="Affected-cohort daytime orders drop > 3% vs. matched control hubs.",
        ),
        RiskRegisterItem(
            risk_id="RSK-10",
            title="Nonconvex Local Optimization Limitation",
            category="Optimization",
            severity="MEDIUM",
            evidence_basis="Phase 8B multi-start SLSQP solves bilinear/trilinear revenue-cost formulas locally (FEASIBLE_LOCAL).",
            exposure_estimate="Global optimality is not mathematically guaranteed for arbitrary bound configurations.",
            likelihood_note="Numerical optimization property (mitigated via 8 multi-starts + corner check).",
            mitigation="Inspect binding constraints and cross-check critical recommendations with exhaustive grid / sensitivity.",
            owner_role="Quantitative Strategy Lead",
            reversal_trigger="Solver reports INFEASIBLE or binding constraints conflict with operational reality.",
        ),
        RiskRegisterItem(
            risk_id="RSK-11",
            title="Missing Operational Covariates (Distances, Leases, Stockouts)",
            category="Data & Governance",
            severity="MEDIUM",
            evidence_basis="Dataset omits store catchments, kitchen capacity, stockout logs, and corporate overhead.",
            exposure_estimate="Contribution margin overstates company-wide net profit; transfer assumptions unverified.",
            likelihood_note="Structural dataset limitation.",
            mitigation="Collect store-level P&L, catchment maps, and capacity telemetry prior to structural footprint changes.",
            owner_role="Finance & Data Engineering",
            reversal_trigger="Allocated corporate overhead eliminates projected hub-level break-even margin.",
        ),
        RiskRegisterItem(
            risk_id="RSK-12",
            title="Data Cutoff Staleness (Static 2026-11-22 IST Snapshot)",
            category="Data & Governance",
            severity="LOW",
            evidence_basis="All analytical tables end 2026-11-22 IST; no live production feed is connected.",
            exposure_estimate="Post-cutoff demand shifts or pricing changes are outside this evaluation.",
            likelihood_note="Known hackathon dataset boundary.",
            mitigation="Refresh DuckDB warehouse pipeline and rerun validation suite before real-world capital decisions.",
            owner_role="Data Platform Lead",
            reversal_trigger="Fresh live-data refresh materially shifts baseline density or refund rate.",
        ),
    ]


def compute_regret_analysis(
    candidates: list[dict[str, Any]],
    refund_scenario: str = "A",
    gross_margin_rate: float = 0.22,
) -> dict[str, Any]:
    """Compute stress suites and deterministic scenario-based regret across candidates.

    For each deterministic shock k in STRESS_SUITE:
        best_cm[k] = max_{s in candidates} CM(s, k)
        regret(s, k) = best_cm[k] - CM(s, k)   (>= 0)
    Note: Minimax regret selects the strategy minimizing max_k regret(s, k).
    These are FIXED-STRATEGY deterministic comparisons — NOT probabilities.
    """
    valid = [c for c in candidates if c.get("values")]
    if not valid:
        return {
            "method": "Scenario-based regret across 10 deterministic shocks",
            "disclaimer": "No valid candidate strategies with variable vectors available.",
            "strategies": [],
            "scenarios": [],
            "minimax_regret_strategy_id": None,
        }

    stress_map: dict[str, dict[str, Any]] = {}
    for c in valid:
        sid = str(c["strategy_id"])
        stress_map[sid] = evaluate_stress_suite(
            strategy_id=sid,
            strategy_label=str(c.get("label", sid)),
            values={k: float(v) for k, v in c["values"].items()},
            refund_scenario=refund_scenario,
            gross_margin_rate=gross_margin_rate,
        )

    scenario_ids = [s["id"] for s in STRESS_SUITE]
    scenario_labels = {s["id"]: s["label"] for s in STRESS_SUITE}

    best_by_scenario: dict[str, float] = {}
    for sc_id in scenario_ids:
        vals = [
            next(r["cm_after_store"] for r in stress_map[sid]["results"] if r["stress_id"] == sc_id)
            for sid in stress_map
        ]
        best_by_scenario[sc_id] = max(vals)

    strategy_rows: list[dict[str, Any]] = []
    for c in valid:
        sid = str(c["strategy_id"])
        st = stress_map[sid]
        regrets: dict[str, float] = {}
        for r in st["results"]:
            sc_id = r["stress_id"]
            regrets[sc_id] = round(max(0.0, best_by_scenario[sc_id] - float(r["cm_after_store"])), 2)
        max_reg_sc = max(regrets, key=lambda k: regrets[k])
        mean_reg = sum(regrets.values()) / len(regrets) if regrets else 0.0
        strategy_rows.append({
            "strategy_id": sid,
            "label": st["label"],
            "classification": st["classification"],
            "scenarios_viable_count": st["scenarios_viable_count"],
            "scenarios_total": st["scenarios_total"],
            "worst_case_cm_inr": st["worst_case_cm_inr"],
            "worst_case_label": st["worst_case_label"],
            "max_regret_inr": round(regrets[max_reg_sc], 2),
            "max_regret_scenario": scenario_labels[max_reg_sc],
            "mean_regret_inr": round(mean_reg, 2),
            "regret_by_scenario": regrets,
            "stress_results": st["results"],
        })

    strategy_rows.sort(key=lambda r: (r["max_regret_inr"], -r["worst_case_cm_inr"]))
    return {
        "method": "Fixed-strategy minimax & mean regret over 10 deterministic shocks",
        "disclaimer": (
            "Stress survival counts (X/10) and regret figures are deterministic shock comparisons — "
            "NOT statistical probabilities or expected-value distributions."
        ),
        "best_by_scenario_cm_inr": {k: round(v, 2) for k, v in best_by_scenario.items()},
        "scenarios": [{"id": s["id"], "label": s["label"], "is_core": bool(s["core"])} for s in STRESS_SUITE],
        "strategies": strategy_rows,
        "minimax_regret_strategy_id": strategy_rows[0]["strategy_id"] if strategy_rows else None,
        "minimax_regret_strategy_label": strategy_rows[0]["label"] if strategy_rows else None,
    }

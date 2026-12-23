"""End-to-end Phase 8B Strategic Profitability Optimizer pipeline & report generator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.optimization.constraints import (
    REPORTS_DIR,
    build_default_bounds,
    load_baseline_context,
    resolve_scope_baseline,
)
from src.optimization.pareto import compute_pareto_analysis
from src.optimization.portfolio import run_preset_portfolios
from src.optimization.solver import solve_optimization, solve_strategy_archetypes
from src.optimization.stress_testing import evaluate_stress_suite


def run_optimization_pipeline(reports_dir: Path = REPORTS_DIR) -> dict[str, Any]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    ctx = load_baseline_context()
    base_inputs, base_meta = resolve_scope_baseline(ctx, "overall", None, "historical", 7, "A")
    bounds = build_default_bounds(base_inputs)

    # 1. Core solves (break-even, max contribution)
    be_solve = solve_optimization("break_even", bounds, refund_scenario="A")
    max_solve = solve_optimization("max_contribution", bounds, refund_scenario="A")
    archetypes = solve_strategy_archetypes(bounds, refund_scenario="A", target_contribution_inr=0.0)

    # 2. Multi-objective Pareto frontier (contribution max, intervention min, downside min)
    pareto = compute_pareto_analysis(bounds, refund_scenario="A", seed_strategies=archetypes, n_samples=320)

    # 3. Stress tests on archetypes
    stress_results: list[dict[str, Any]] = []
    stress_rows_flat: list[dict[str, Any]] = []
    for s in archetypes:
        if s["values"]:
            st = evaluate_stress_suite(s["strategy_id"], s["label"], s["values"], refund_scenario="A")
            stress_results.append(st)
            for r in st["results"]:
                stress_rows_flat.append({
                    "strategy_id": s["strategy_id"],
                    "strategy_label": s["label"],
                    "classification": st["classification"],
                    **r,
                })

    # 4. Store portfolio preset comparison (70% avoidable fixed, 0% transfer illustrative)
    portfolios = run_preset_portfolios(
        ctx["panel"],
        avoidable_fixed_cost_pct=70.0,
        demand_transfer_pct=0.0,
        refund_scenario="A",
    )

    # 5. Persist CSV outputs
    strat_rows = []
    for s in archetypes:
        vals = s["values"] or {}
        strat_rows.append({
            "strategy_id": s["strategy_id"],
            "label": s["label"],
            "status": s["status"],
            "feasible": s["feasible"],
            "cm_after_store_inr": s["cm_after_store"],
            "cm_before_store_inr": s["cm_before_store"],
            "cm_per_order_inr": s["cm_per_order"],
            "delta_cm_after_inr": s["delta_cm_after_inr"],
            "intervention_pct_rms": s["intervention_pct_rms"],
            "downside_refund_exposure_inr": s["downside_refund_exposure_inr"],
            "orders_per_store_night": round(vals.get("orders_per_store_night", 0.0), 4),
            "avg_basket_gmv": round(vals.get("avg_basket_gmv", 0.0), 2),
            "avg_delivery_fee": round(vals.get("avg_delivery_fee", 0.0), 2),
            "avg_discount_per_order": round(vals.get("avg_discount_per_order", 0.0), 2),
            "rider_cost_per_order": round(vals.get("rider_cost_per_order", 0.0), 2),
            "fixed_cost_per_store_night": round(vals.get("fixed_cost_per_store_night", 0.0), 2),
            "infeasibility_reason": s["infeasibility_reason"] or "",
        })
    pd.DataFrame(strat_rows).to_csv(reports_dir / "optimization_strategy_comparison.csv", index=False)

    pareto_rows = [
        {
            "id": p["id"],
            "label": p["label"],
            "is_pareto": p["is_pareto"],
            "cm_after_store_inr": p["cm_after_store"],
            "cm_per_order_inr": p["cm_per_order"],
            "intervention_score": p["intervention_score"],
            "intervention_pct_rms": p["intervention_pct_rms"],
            "downside_refund_exposure_inr": p["downside_refund_exposure_inr"],
            "cm_scenario_c_inr": p["cm_scenario_c"],
            "orders_per_store_night": p["values"]["orders_per_store_night"],
            "avg_basket_gmv": p["values"]["avg_basket_gmv"],
            "avg_delivery_fee": p["values"]["avg_delivery_fee"],
            "avg_discount_per_order": p["values"]["avg_discount_per_order"],
            "rider_cost_per_order": p["values"]["rider_cost_per_order"],
            "fixed_cost_per_store_night": p["values"]["fixed_cost_per_store_night"],
        }
        for p in pareto["frontier"]
    ]
    pd.DataFrame(pareto_rows).to_csv(reports_dir / "optimization_pareto_frontier.csv", index=False)
    pd.DataFrame(stress_rows_flat).to_csv(reports_dir / "optimization_stress_tests.csv", index=False)

    port_rows = [
        {
            "config_name": p["config_name"],
            "active_stores": p["active_stores_count"],
            "paused_stores": p["paused_stores_count"],
            "avoidable_fixed_cost_pct": p["avoidable_fixed_cost_pct"],
            "demand_transfer_pct": p["demand_transfer_pct"],
            "retained_orders": p["retained_orders"],
            "transferred_orders": p["transferred_orders"],
            "lost_orders": p["lost_orders"],
            "avoided_fixed_cost_inr": p["avoided_fixed_cost_inr"],
            "lost_variable_cm_inr": p["lost_variable_cm_inr"],
            "portfolio_cm_after_inr": p["portfolio_cm_after_inr"],
            "delta_cm_vs_all16_inr": p["delta_cm_vs_all16_inr"],
            "cities_covered": p["cities_covered"],
            "order_coverage_pct": p["order_coverage_pct"],
        }
        for p in portfolios
    ]
    pd.DataFrame(port_rows).to_csv(reports_dir / "optimization_portfolio_analysis.csv", index=False)

    summary = {
        "pipeline_status": "SUCCESS",
        "baseline_meta": base_meta,
        "baseline_financials": be_solve["baseline"]["financials"],
        "break_even_solution": {
            "status": be_solve["status"],
            "solver_method": be_solve["solver_method"],
            "optimality_note": be_solve["optimality_note"],
            "cm_after_store": 0.0 if abs(float(be_solve["best_solution"]["financials"]["cm_after_store"])) < 0.005 else round(float(be_solve["best_solution"]["financials"]["cm_after_store"]), 2),
            "intervention_pct_rms": round(float(be_solve["best_solution"]["intervention_pct_rms"]), 2),
            "values": be_solve["best_solution"]["values"],
            "binding_constraints": be_solve["binding_constraints"],
        },
        "max_contribution_solution": {
            "status": max_solve["status"],
            "cm_after_store": round(float(max_solve["best_solution"]["financials"]["cm_after_store"]), 2),
            "intervention_pct_rms": round(float(max_solve["best_solution"]["intervention_pct_rms"]), 2),
            "values": max_solve["best_solution"]["values"],
        },
        "strategies": archetypes,
        "pareto_summary": {
            "total_evaluated": pareto["total_evaluated"],
            "frontier_count": pareto["frontier_count"],
            "method_note": pareto["method_note"],
        },
        "stress_summary": [
            {
                "strategy_id": s["strategy_id"],
                "label": s["label"],
                "classification": s["classification"],
                "scenarios_viable_count": s["scenarios_viable_count"],
                "scenarios_total": s["scenarios_total"],
                "worst_case_cm_inr": s["worst_case_cm_inr"],
            }
            for s in stress_results
        ],
        "portfolio_presets": portfolios,
        "experiment_evidence": ctx["experiment_evidence"],
        "forecast_meta": ctx["forecast_meta"],
    }
    (reports_dir / "optimization_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 6. Human-readable Markdown report
    base_fin = be_solve["baseline"]["financials"]
    lines = [
        "# Phase 8B — Strategic Profitability Optimization Report",
        "",
        "## 1. Historical Baseline Reconciliation (Scenario A, Official Pre-Refund)",
        "",
        f"- **Scope:** {base_meta['label']} (`{base_fin['total_orders']:.0f}` delivered orders across `{base_meta['historical_store_nights']}` eligible store-nights)",
        f"- **Average Order Density:** `{base_inputs.orders_per_store_night:.4f}` orders/store-night",
        f"- **Average Basket (Gross GMV):** `INR {base_inputs.avg_basket_gmv:,.2f}`",
        f"- **Variable Contribution / Order:** `INR {base_fin['cm_before_per_order']:,.2f}`",
        f"- **Fixed Cost / Store-Night:** `INR {base_inputs.fixed_cost_per_store_night:,.2f}` (Total: `INR {base_fin['fixed_costs']:,.2f}`)",
        f"- **Contribution After Fixed Costs:** `INR {base_fin['cm_after_store']:,.2f}` (`INR {base_fin['cm_after_per_order']:,.2f}` / order)",
        f"- **Continuous Break-Even Density:** `{base_fin['break_even_orders_continuous']:.2f}` orders/store-night (integer target: `{base_fin['break_even_orders_rounded']}`)",
        "",
        "> Contribution margin excludes corporate overhead, marketing, technology, and taxes — it is **not** company-wide net profit.",
        "",
        "## 2. Strategy Archetype Comparison (Target: Break-Even, Scenario A)",
        "",
        "| Strategy | Status | Post-Fixed CM (INR) | CM / Order (INR) | Intervention (RMS %) | Refund Exposure A−C |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for s in archetypes:
        cm_s = f"{s['cm_after_store']:,.2f}" if s["cm_after_store"] is not None else "N/A"
        cmo_s = f"{s['cm_per_order']:,.2f}" if s["cm_per_order"] is not None else "N/A"
        int_s = f"{s['intervention_pct_rms']:.2f}%" if s["intervention_pct_rms"] is not None else "N/A"
        exp_s = f"{s['downside_refund_exposure_inr']:,.2f}" if s["downside_refund_exposure_inr"] is not None else "N/A"
        lines.append(f"| {s['label']} | {s['status']} | {cm_s} | {cmo_s} | {int_s} | {exp_s} |")

    lines.extend([
        "",
        "## 3. Pareto Frontier & Stress-Test Summary",
        "",
        f"- **Pareto Evaluation:** `{pareto['frontier_count']}` non-dominated points identified out of `{pareto['total_evaluated']}` deterministic candidates.",
        f"- **Solver Method:** `{be_solve['solver_method']}`",
        f"- **Optimality Disclosure:** {be_solve['optimality_note']}",
        "",
        "| Strategy | Stress Classification | Viable Scenarios (not prob.) | Worst-Case CM (INR) |",
        "| --- | --- | ---: | ---: |",
    ])
    for st in stress_results:
        lines.append(
            f"| {st['label']} | {st['classification']} | {st['scenarios_viable_count']}/{st['scenarios_total']} | {st['worst_case_cm_inr']:,.2f} |"
        )

    lines.extend([
        "",
        "## 4. Conditional Store Portfolio Scenarios (70% Avoidable Fixed, 0% Transfer — Illustrative)",
        "",
        "| Configuration | Active Stores | Cities | Avoided Fixed (INR) | Lost Var. CM (INR) | Portfolio CM (INR) | Δ vs All 16 (INR) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for p in portfolios:
        lines.append(
            f"| {p['config_name']} | {p['active_stores_count']} | {p['cities_covered']}/{p['cities_total']} "
            f"| {p['avoided_fixed_cost_inr']:,.2f} | {p['lost_variable_cm_inr']:,.2f} "
            f"| {p['portfolio_cm_after_inr']:,.2f} | {p['delta_cm_vs_all16_inr']:+,.2f} |"
        )

    lines.extend([
        "",
        "## 5. Experiment Evidence & Methodological Disclosures",
        "",
        "- Default bounds are **illustrative scenario assumptions**, not verified operational limits.",
        "- Intervention weights reflect **management preferences**, not observed implementation costs.",
        "- Two-arm experiment (`₹0` vs `₹25`) cannot identify a full demand elasticity curve; restoring `₹25` does not guarantee retention of free-delivery demand.",
        "- Forecast baselines originate from `2026-11-22 IST` (not a live feed) and do not incorporate untested pricing changes.",
        "- Store portfolio scenarios are not automatic closure directives; geographic/capacity data are unavailable.",
        "",
    ])
    (reports_dir / "optimization_report.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_optimization_pipeline()
    print(f"STATUS={res['pipeline_status']}")
    print(f"BREAK_EVEN={res['break_even_solution']['status']} CM={res['break_even_solution']['cm_after_store']} INT={res['break_even_solution']['intervention_pct_rms']}%")
    print(f"MAX_CM={res['max_contribution_solution']['cm_after_store']}")
    print(f"PARETO={res['pareto_summary']['frontier_count']}/{res['pareto_summary']['total_evaluated']}")
    for s in res["strategies"]:
        print(f"  - {s['strategy_id']}: {s['status']} CM={s['cm_after_store']} INT={s['intervention_pct_rms']}%")

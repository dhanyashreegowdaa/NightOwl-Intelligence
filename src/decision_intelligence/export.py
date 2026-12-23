"""Safe exporters for Phase 8D Decision Intelligence (Markdown, XSS-safe HTML, formula-safe CSV)."""

from __future__ import annotations

import csv
import html
import io

from src.decision_intelligence.schemas import DecisionResponse
from src.research.query_guard import sanitize_csv_cell


def render_decision_markdown(res: DecisionResponse) -> str:
    lines = [
        f"# NightOwl Decision Intelligence Brief — {res.request_id}",
        "",
        f"- **Decision Status:** `{res.status}` — {res.status_label}",
        f"- **Recommended Strategy:** {res.recommended_strategy_label}",
        f"- **Scope:** {res.scope_meta.get('label', 'All 4 Markets')} · Scenario `{res.scope_meta.get('refund_scenario', 'A')}`",
        f"- **Objective:** {res.objective_meta.get('label', '')}",
        f"- **Management Profile:** {res.profile_meta.get('label', '')}",
        f"- **Data Cutoff:** {res.data_cutoff}",
        f"- **Governance:** Human management approval required before execution.",
        "",
        "## Executive Recommendation",
        "",
        res.recommendation_headline,
        "",
        "## 7-Part Explainability Summary",
        "",
        f"- **What happened:** {res.explanation.what_happened}",
        f"- **Why it happened:** {res.explanation.why_it_happened}",
        f"- **Why not alternatives:** {res.explanation.why_not_alternatives}",
        "",
        "### What Must Be True",
        *[f"- {x}" for x in res.explanation.what_must_be_true],
        "",
        "### What Could Go Wrong",
        *[f"- {x}" for x in res.explanation.what_could_go_wrong],
        "",
        "### What Would Change the Decision",
        *[f"- {x}" for x in res.explanation.what_would_change_decision],
        "",
        "### What To Do Next",
        *[f"- {x}" for x in res.explanation.what_to_do_next],
        "",
        "## Strategy Decision Matrix (Feasible Ranked Alternatives)",
        "",
        "| Rank | Strategy | Score | Base CM (INR) | Worst-Case CM (INR) | Stress Viable | Max Regret (INR) | Intervention % |",
        "| ---: | --- | ---: | ---: | ---: | :---: | ---: | ---: |",
    ]
    for r in res.decision_matrix:
        lbl = str(r["label"]).replace("|", "\\|")
        lines.append(
            f"| {r['rank']} | {lbl} | {r['composite_score']:.1f} | "
            f"{r['base_cm_after']:,.2f} | {r['worst_case_cm_inr']:,.2f} | "
            f"{r['stress_viable_count']}/{r['stress_total']} | {r['max_regret_inr']:,.2f} | "
            f"{r['intervention_pct_rms']:.2f}% |"
        )
    if res.excluded_alternatives:
        lines.extend(["", "### Excluded Alternatives (Hard Constraint Violations)", ""])
        for ex in res.excluded_alternatives:
            lines.append(f"- **{ex['label']}**: {'; '.join(ex['violations'])}")

    lines.extend([
        "",
        "## Proposed Phased Action Plan",
        "",
        "| ID | Window | Action | Owner | Exit Gate |",
        "| --- | --- | --- | --- | --- |",
    ])
    for a in res.action_plan:
        lines.append(
            f"| {a.action_id} | {a.phase_window} | {a.title.replace('|','\\|')} | {a.owner_role} | {a.measurable_exit_gate.replace('|','\\|')} |"
        )

    lines.extend(["", "## Disclosures & Governance", *[f"- {d}" for d in res.disclosures]])
    return "\n".join(lines)


def render_decision_html(res: DecisionResponse) -> str:
    esc = html.escape
    mat_rows = "".join(
        f"<tr><td>{r['rank']}</td><td>{esc(str(r['label']))}</td>"
        f"<td style='text-align:right'>{r['composite_score']:.1f}</td>"
        f"<td style='text-align:right'>₹{r['base_cm_after']:,.2f}</td>"
        f"<td style='text-align:right'>₹{r['worst_case_cm_inr']:,.2f}</td>"
        f"<td style='text-align:center'>{r['stress_viable_count']}/{r['stress_total']}</td>"
        f"<td style='text-align:right'>₹{r['max_regret_inr']:,.2f}</td></tr>"
        for r in res.decision_matrix
    )
    act_rows = "".join(
        f"<tr><td>{esc(a.action_id)}</td><td>{esc(a.phase_window)}</td><td>{esc(a.title)}</td><td>{esc(a.owner_role)}</td><td>{esc(a.measurable_exit_gate)}</td></tr>"
        for a in res.action_plan
    )
    disc_html = "".join(f"<li>{esc(d)}</li>" for d in res.disclosures)
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>NightOwl Decision Brief — {esc(res.request_id)}</title>"
        "<style>body{font-family:Inter,Arial,sans-serif;color:#101C2B;max-width:900px;margin:24px auto;font-size:12px;line-height:1.45}"
        "h1{font-size:19px;margin:0 0 4px}h2{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:#173B49;border-bottom:1px solid #DDD9CE;padding-bottom:3px;margin-top:18px}"
        "table{width:100%;border-collapse:collapse;font-size:11px;margin-top:6px}th,td{border:1px solid #DDD9CE;padding:5px 7px;text-align:left}th{background:#F4F3EF}"
        ".box{background:#F4F3EF;border-left:3px solid #101C2B;padding:10px 12px;margin:10px 0}</style></head><body>"
        f"<h1>NightOwl Intelligence — Explainable Decision Brief ({esc(res.request_id)})</h1>"
        f"<div>Status: <strong>{esc(res.status_label)}</strong> · Scope: {esc(str(res.scope_meta.get('label','')))} · Data cutoff: {esc(res.data_cutoff)}</div>"
        f"<div class='box'><strong>{esc(res.recommendation_headline)}</strong></div>"
        f"<h2>What Happened &amp; Why</h2><p>{esc(res.explanation.what_happened)} {esc(res.explanation.why_it_happened)}</p>"
        f"<p><strong>Why not alternatives:</strong> {esc(res.explanation.why_not_alternatives)}</p>"
        f"<h2>Strategy Decision Matrix</h2><table><thead><tr><th>Rank</th><th>Strategy</th><th>Score</th><th>Base CM</th><th>Worst-Case CM</th><th>Stress</th><th>Max Regret</th></tr></thead><tbody>{mat_rows}</tbody></table>"
        f"<h2>Proposed 90-Day Action Plan (Human Approval Required)</h2><table><thead><tr><th>ID</th><th>Window</th><th>Action</th><th>Owner</th><th>Exit Gate</th></tr></thead><tbody>{act_rows}</tbody></table>"
        f"<h2>Disclosures</h2><ul>{disc_html}</ul></body></html>"
    )


def render_strategy_csv(res: DecisionResponse) -> str:
    buf = io.StringIO()
    cols = [
        "eligible",
        "rank",
        "strategy_id",
        "label",
        "strategy_type",
        "composite_score",
        "base_cm_after_inr",
        "cm_per_order_inr",
        "worst_case_cm_inr",
        "stress_viable_count",
        "stress_total",
        "max_regret_inr",
        "mean_regret_inr",
        "intervention_pct_rms",
        "downside_refund_exposure_inr",
        "cities_covered",
        "order_coverage_pct",
        "violations",
    ]
    w = csv.writer(buf)
    w.writerow(cols)
    for r in res.decision_matrix + res.excluded_alternatives:
        w.writerow([
            sanitize_csv_cell(x)
            for x in [
                r.get("eligible"),
                r.get("rank"),
                r.get("strategy_id"),
                r.get("label"),
                r.get("strategy_type"),
                r.get("composite_score"),
                r.get("base_cm_after"),
                r.get("cm_per_order"),
                r.get("worst_case_cm_inr"),
                r.get("stress_viable_count"),
                r.get("stress_total"),
                r.get("max_regret_inr"),
                r.get("mean_regret_inr"),
                r.get("intervention_pct_rms"),
                r.get("downside_refund_exposure_inr"),
                r.get("cities_covered"),
                r.get("order_coverage_pct"),
                "; ".join(r.get("violations", [])),
            ]
        ])
    return buf.getvalue()


def render_risk_csv(res: DecisionResponse) -> str:
    buf = io.StringIO()
    cols = ["risk_id", "title", "category", "severity", "exposure_estimate", "owner_role", "mitigation", "reversal_trigger"]
    w = csv.writer(buf)
    w.writerow(cols)
    for r in res.risk_summary["register"]:
        w.writerow([sanitize_csv_cell(r.get(c)) for c in cols])
    return buf.getvalue()


def render_action_csv(res: DecisionResponse) -> str:
    buf = io.StringIO()
    cols = ["action_id", "phase_window", "title", "owner_role", "approval_required", "approval_level", "measurable_exit_gate", "classification"]
    w = csv.writer(buf)
    w.writerow(cols)
    for a in res.action_plan:
        d = a.model_dump()
        w.writerow([sanitize_csv_cell(d.get(c)) for c in cols])
    return buf.getvalue()

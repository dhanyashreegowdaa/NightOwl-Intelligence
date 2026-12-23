"""Research brief exporters (Markdown & formula-safe CSV) for Phase 8C."""

from __future__ import annotations

import csv
import html
import io

from src.research.query_guard import sanitize_csv_cell
from src.research.schemas import ResearchResponse


def render_printable_html(res: ResearchResponse) -> str:
    """Render XSS-safe printable HTML research brief (ready for browser Print-to-PDF)."""
    esc = html.escape
    findings_html = "".join(
        f"<tr><td>{esc(f.label)}</td><td style='text-align:right;font-variant-numeric:tabular-nums'>{esc(f.display_value)}</td>"
        f"<td>{esc(f.scope)}</td><td>{esc(', '.join(f.evidence_ids))}</td><td>{'VERIFIED' if f.verified else 'UNVERIFIED'}</td></tr>"
        for f in res.key_findings
    )
    ev_html = "".join(
        f"<tr><td><code>{esc(ev.evidence_id)}</code></td><td>{esc(ev.source_name)}</td>"
        f"<td>{esc(str(ev.metric_value if ev.metric_value is not None else '—'))}</td><td>{esc(ev.executed_query_or_tool)}</td></tr>"
        for ev in res.evidence
    )
    lim_html = "".join(f"<li>{esc(x)}</li>" for x in res.limitations)
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>NightOwl Research Brief — {esc(res.request_id)}</title>"
        "<style>body{font-family:Inter,Arial,sans-serif;color:#101C2C;max-width:860px;margin:28px auto;font-size:12.5px;line-height:1.5}"
        "h1{font-size:19px;margin:0 0 4px}h2{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:#173B49;border-bottom:1px solid #DDD9CE;padding-bottom:4px;margin-top:20px}"
        "table{width:100%;border-collapse:collapse;font-size:11.5px;margin-top:8px}th,td{border:1px solid #DDD9CE;padding:5px 7px;text-align:left}th{background:#F5F6F8}"
        ".meta{color:#64748B;font-size:11px;margin-bottom:16px}.box{background:#F5F6F8;border-left:3px solid #173B49;padding:10px 12px}</style></head><body>"
        f"<h1>NightOwl Intelligence — Research Brief ({esc(res.request_id)})</h1>"
        f"<div class='meta'>Provider: {esc(res.provider_mode)} · Classification: {esc(res.classification)} · Scope: {esc(res.scope.city or 'All 4 Markets')} · Scenario {esc(res.scope.refund_scenario)} · Data: {esc(res.execution.data_version)}</div>"
        f"<h2>Question</h2><p>{esc(res.question)}</p>"
        f"<h2>Direct Answer</h2><div class='box'>{esc(res.direct_answer.replace('**',''))}</div>"
        f"<h2>Executive Assessment</h2><p>{esc(res.executive_assessment.replace('**',''))}</p>"
        + (f"<h2>Key Findings</h2><table><thead><tr><th>Claim</th><th>Value</th><th>Scope</th><th>Evidence</th><th>Status</th></tr></thead><tbody>{findings_html}</tbody></table>" if findings_html else "")
        + (f"<h2>Limitations &amp; Guardrails</h2><ul>{lim_html}</ul>" if lim_html else "")
        + (f"<h2>Evidence Register</h2><table><thead><tr><th>ID</th><th>Source</th><th>Value</th><th>Tool</th></tr></thead><tbody>{ev_html}</tbody></table>" if ev_html else "")
        + "<p class='meta' style='margin-top:22px'>Saved brief reflects the historical snapshot at export time — not a live recomputation.</p></body></html>"
    )


def render_markdown_brief(res: ResearchResponse) -> str:
    lines = [
        f"# NightOwl Research Brief — {res.request_id}",
        "",
        f"- **Question:** {res.question}",
        f"- **Status:** {res.status} · **Classification:** `{res.classification}`",
        f"- **Provider Mode:** {res.provider_mode}",
        f"- **Scope:** {res.scope.city or 'All 4 Markets'}{f' · {res.scope.store_id}' if res.scope.store_id else ''} · `{res.scope.start_date}` to `{res.scope.end_date}` IST · Scenario `{res.scope.refund_scenario}`",
        f"- **Data Version:** `{res.execution.data_version}`",
        "",
        "## Direct Answer",
        "",
        res.direct_answer,
        "",
        "## Executive Assessment",
        "",
        res.executive_assessment,
        "",
    ]

    if res.key_findings:
        lines.extend([
            "## Key Quantitative Findings",
            "",
            "| Claim | Value | Scope | Scenario | Evidence IDs | Verified |",
            "| --- | ---: | --- | --- | --- | --- |",
        ])
        for f in res.key_findings:
            esc_lbl = f.label.replace("|", "\\|")
            esc_val = f.display_value.replace("|", "\\|")
            lines.append(
                f"| {esc_lbl} | {esc_val} | {f.scope} | {f.scenario or '—'} | {', '.join(f.evidence_ids)} | {'YES' if f.verified else 'NO'} |"
            )
        lines.append("")

    if res.business_implications:
        lines.extend(["## Business Implications", ""])
        for b in res.business_implications:
            lines.append(f"- {b}")
        lines.append("")

    if res.limitations:
        lines.extend(["## Assumptions & Limitations", ""])
        for lim in res.limitations:
            lines.append(f"- {lim}")
        lines.append("")

    if res.evidence:
        lines.extend([
            "## Supporting Evidence Registry",
            "",
            "| Evidence ID | Source | Metric | Value | Period | Tool / Query |",
            "| --- | --- | --- | ---: | --- | --- |",
        ])
        for ev in res.evidence:
            lines.append(
                f"| `{ev.evidence_id}` | {ev.source_name} | {ev.metric_id or '—'} | {ev.metric_value if ev.metric_value is not None else '—'} | {ev.observation_period} | `{ev.executed_query_or_tool}` |"
            )
        lines.append("")

    lines.extend([
        "---",
        "*Generated by NightOwl Intelligence Research Intelligence. Saved briefs reflect the data snapshot at export time and are not live recomputations.*",
    ])
    return "\n".join(lines)


def render_evidence_csv(res: ResearchResponse) -> str:
    """Export findings + evidence rows as formula-safe CSV (zero PII)."""
    buf = io.StringIO()
    cols = [
        "record_type",
        "id",
        "label_or_source",
        "metric_id",
        "value",
        "unit",
        "scope",
        "period",
        "scenario",
        "evidence_ids_or_tool",
        "verified_or_status",
    ]
    writer = csv.writer(buf)
    writer.writerow(cols)

    for f in res.key_findings:
        writer.writerow([
            sanitize_csv_cell(x)
            for x in [
                "FINDING",
                f.claim_id,
                f.label,
                f.metric_id,
                f.value,
                f.unit,
                f.scope,
                f.period,
                f.scenario,
                ";".join(f.evidence_ids),
                "VERIFIED" if f.verified else "UNVERIFIED",
            ]
        ])

    for ev in res.evidence:
        writer.writerow([
            sanitize_csv_cell(x)
            for x in [
                "EVIDENCE",
                ev.evidence_id,
                ev.source_name,
                ev.metric_id,
                ev.metric_value,
                ev.unit,
                ev.scope,
                ev.observation_period,
                ev.refund_scenario,
                ev.executed_query_or_tool,
                ev.source_version,
            ]
        ])

    return buf.getvalue()

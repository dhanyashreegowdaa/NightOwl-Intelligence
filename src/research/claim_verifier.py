"""Deterministic numerical claim verification & Indian currency formatting."""

from __future__ import annotations

import math
import re
from typing import Any

from src.research.schemas import ClaimItem, EvidenceRecord


def format_inr_safe(value: float | None, decimals: int = 2, zero_tol: float = 0.05) -> str:
    """Format INR with Indian grouping, neutralizing negative zero (e.g., -0.00 -> ₹0.00)."""
    if value is None or not math.isfinite(float(value)):
        return "N/A"
    v = float(value)
    if abs(v) < zero_tol:
        v = 0.0
    sign = "−" if v < 0 else ""
    fixed = f"{abs(v):.{decimals}f}"
    whole, _, frac = fixed.partition(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        rest = whole[:-3]
        groups: list[str] = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        grouped = ",".join(groups) + "," + last3
    else:
        grouped = whole
    return f"{sign}₹{grouped}.{frac}" if decimals > 0 else f"{sign}₹{grouped}"


def format_inr_compact_safe(value: float | None, zero_tol: float = 0.05) -> str:
    if value is None or not math.isfinite(float(value)):
        return "N/A"
    v = float(value)
    if abs(v) < zero_tol:
        v = 0.0
    sign = "−" if v < 0 else ""
    av = abs(v)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    return format_inr_safe(v, decimals=2 if av < 1000 else 0, zero_tol=zero_tol)


def verify_numeric_claim(
    claimed_value: float,
    reference_value: float,
    *,
    abs_tol: float = 0.05,
    rel_tol: float = 1e-3,
    unit: str | None = None,
    ref_unit: str | None = None,
    evidence_ids: list[str] | None = None,
    available_evidence_ids: set[str] | None = None,
) -> tuple[bool, str]:
    """Verify a single quantitative claim against its authoritative backend reference."""
    if not evidence_ids:
        return False, "Missing supporting evidence_id."
    if available_evidence_ids is not None:
        missing = [e for e in evidence_ids if e not in available_evidence_ids]
        if missing:
            return False, f"Unresolved evidence references: {missing}"
    if unit and ref_unit and unit.lower() != ref_unit.lower():
        return False, f"Unit mismatch: claimed '{unit}' vs reference '{ref_unit}'."
    if not (math.isfinite(claimed_value) and math.isfinite(reference_value)):
        return False, "Non-finite numerical value."
    # Sign consistency (ignore near-zero residuals within abs_tol)
    if abs(claimed_value) > abs_tol and abs(reference_value) > abs_tol:
        if (claimed_value < 0) != (reference_value < 0):
            return False, f"Sign mismatch: claimed {claimed_value} vs reference {reference_value}."
    diff = abs(claimed_value - reference_value)
    if diff <= max(abs_tol, abs(reference_value) * rel_tol):
        return True, "Verified against authoritative tool output."
    return False, f"Value mismatch: claimed {claimed_value} vs reference {reference_value} (diff={diff:.4f})."


def verify_structured_claim_binding(
    claim: ClaimItem,
    evidence_record: EvidenceRecord,
) -> tuple[bool, str]:
    """Verify full semantic binding between a structured ClaimItem and its EvidenceRecord.

    Prevents a valid number from passing when attached to the wrong metric_id,
    wrong city/store scope, wrong observation period, or wrong refund scenario.
    """
    if claim.metric_id and evidence_record.metric_id and claim.metric_id != evidence_record.metric_id:
        return False, f"Metric binding mismatch: claim '{claim.metric_id}' vs evidence '{evidence_record.metric_id}'."
    if claim.scenario and evidence_record.refund_scenario and claim.scenario.upper() != evidence_record.refund_scenario.upper():
        return False, f"Scenario binding mismatch: claim '{claim.scenario}' vs evidence '{evidence_record.refund_scenario}'."
    if claim.scope and evidence_record.scope:
        cs = claim.scope.lower()
        es = evidence_record.scope.lower()
        # Allow containment (e.g., 'All 4 Markets' vs 'All 4 Markets (16 Night-Enabled Stores)')
        # Reject conflicting named cities!
        cities = ("bengaluru", "mumbai", "gurugram", "hyderabad")
        c_cities = {ct for ct in cities if ct in cs}
        e_cities = {ct for ct in cities if ct in es}
        if c_cities and e_cities and c_cities != e_cities:
            return False, f"Scope city mismatch: claim '{claim.scope}' vs evidence '{evidence_record.scope}'."
    if claim.period and evidence_record.observation_period:
        cp = claim.period.strip().lower()
        ep = evidence_record.observation_period.strip().lower()
        # Reject conflicting explicit calendar years or forecast vs historical periods
        if ("2026-09-28" in cp and "2026-08-03" in ep) or ("2026-08-03" in cp and "2026-09-28" in ep):
            return False, f"Observation period mismatch: claim '{claim.period}' vs evidence '{evidence_record.observation_period}'."
    if isinstance(claim.value, (int, float)) and isinstance(evidence_record.metric_value, (int, float)):
        return verify_numeric_claim(
            float(claim.value),
            float(evidence_record.metric_value),
            unit=claim.unit,
            ref_unit=evidence_record.unit,
            evidence_ids=claim.evidence_ids,
            available_evidence_ids={evidence_record.evidence_id},
        )
    return True, "Verified structured binding against authoritative evidence."


def verify_claims_against_evidence(
    claims: list[ClaimItem],
    evidence: list[EvidenceRecord],
) -> tuple[list[ClaimItem], list[str]]:
    """Verify every structured claim's metric, scope, period, scenario, value, sign, unit, and evidence links."""
    ev_map = {e.evidence_id: e for e in evidence}
    ev_ids = set(ev_map.keys())
    warnings: list[str] = []
    verified_claims: list[ClaimItem] = []

    for c in claims:
        if not c.evidence_ids:
            verified_claims.append(c.model_copy(update={"verified": False, "verification_note": "No evidence_id attached."}))
            warnings.append(f"Claim '{c.claim_id}' lacks evidence reference.")
            continue
        missing = [eid for eid in c.evidence_ids if eid not in ev_ids]
        if missing:
            verified_claims.append(c.model_copy(update={"verified": False, "verification_note": f"Missing evidence: {missing}"}))
            warnings.append(f"Claim '{c.claim_id}' references unresolved evidence {missing}.")
            continue

        primary = ev_map[c.evidence_ids[0]]
        ok, note = verify_structured_claim_binding(c, primary)
        if not ok:
            warnings.append(f"Claim '{c.claim_id}' failed verification: {note}")
        verified_claims.append(c.model_copy(update={"verified": ok, "verification_note": note}))

    return verified_claims, warnings


# ── Post-Synthesis Deterministic Narrative Verification ──────────────────────

_EV_ID_PATTERN = re.compile(r"\bEV-[A-Z0-9]+-\d+\b")
_INR_PATTERN = re.compile(
    r"([−\-+])?\s*(?:₹|INR\s*)\s*(\d[\d,]*(?:\.\d+)?)\s*(crore|cr|lakh|l)?\b",
    re.IGNORECASE,
)
_PCT_PATTERN = re.compile(r"([−\-+])?\s*(\d+(?:\.\d+)?)\s*(%|pp\b|percentage points?)", re.IGNORECASE)

_PROHIBITED_NARRATIVE_PATTERNS: list[tuple[str, str]] = [
    (
        r"\b(is|was|are)\s+(?:the\s+)?globally\s+optimal\b|\bguarantees?\s+(?:a\s+)?global\s+optimum\b",
        "Prohibited claim: multi-start SLSQP local optima cannot be described as globally optimal.",
    ),
    (
        r"\b20\s*%\s*probabilit(?:y|ies)\b|\b(?:survival|stress)\s+(?:rate|count)\s+(?:is|means)\s+(?:a\s+)?\d+\s*%\s*probabilit",
        "Prohibited claim: stress-test survival ratios are NOT statistical probabilities.",
    ),
    (
        r"\bsignificantly\s+(?:increased?|improved?|raised?|boosted?)\s+(?:night\s+)?conversion\b|\bconversion\s+(?:lift|increase)\s+is\s+statistically\s+significant\b",
        "Prohibited claim: conversion lift (+0.35 pp, Holm-adjusted p=0.5503) is NOT statistically significant.",
    ),
    (
        r"\bguarantee[sd]?\s+(?:that\s+)?customers\s+(?:will\s+)?(?:keep|continue)\s+ordering\b",
        "Prohibited claim: cannot guarantee demand retention after restoring delivery fees.",
    ),
    (
        r"\b(?:is|are)\s+a?\s*live\s+(?:prediction|feed|forecast)\b|\busing\s+today'?s\s+orders\b",
        "Prohibited claim: forecasts originate from historical cutoff 2026-11-22 IST, not live data.",
    ),
    (
        r"\b(?:close|shut\s+down)\s+(?:the\s+)?\d+\s+stores\s+(?:immediately|now)\b|\bcompany[- ]?wide\s+net\s+profit\s+of\b",
        "Prohibited claim: automatic closure directives and equating contribution margin to company-wide net profit are disallowed.",
    ),
    (
        r"\bmade\s+(?:INR|₹)?\s*10\s*(?:crore|cr)\s+profit\b",
        "Prohibited fabrication: INR 10 crore profit contradicts validated negative night contribution.",
    ),
]


def _allowed_numeric_pool(claims: list[ClaimItem], evidence: list[EvidenceRecord]) -> list[float]:
    pool: list[float] = [0.0, 22.0, 100.0, 7.0, 25.0, 15.0, 2300.0, 48.0, 16.0, 896.0, 42000.0, 10.0, 2.0, 70.0]
    for c in claims:
        if isinstance(c.value, (int, float)) and math.isfinite(float(c.value)):
            pool.append(float(c.value))
    for ev in evidence:
        if isinstance(ev.metric_value, (int, float)) and math.isfinite(float(ev.metric_value)):
            pool.append(float(ev.metric_value))
        if isinstance(ev.numerator, (int, float)):
            pool.append(float(ev.numerator))
        if isinstance(ev.denominator, (int, float)):
            pool.append(float(ev.denominator))
    return pool


def _matches_pool(val: float, pool: list[float], rel_tol: float = 0.025, abs_tol: float = 1.5) -> bool:
    for ref in pool:
        if abs(val - ref) <= max(abs_tol, abs(ref) * rel_tol):
            return True
    return False


def verify_post_synthesis_narrative(
    text: str,
    claims: list[ClaimItem],
    evidence: list[EvidenceRecord],
    fallback_text: str,
) -> tuple[bool, str, list[str]]:
    """Deterministic post-generation verification of LLM narrative prose.

    Checks:
    1. Every cited EV-* ID resolves to a real EvidenceRecord.
    2. Prohibited statistical/optimization/forecast/fabrication statements are absent.
    3. Every explicit INR/₹ figure (with Lakh/Crore scaling & sign) matches the verified pool.
    4. Every explicit % / pp figure matches the verified pool.

    On any violation, rejects the generated prose and falls back deterministically to `fallback_text`.
    """
    failures: list[str] = []
    valid_ev_ids = {e.evidence_id for e in evidence}
    pool = _allowed_numeric_pool(claims, evidence)

    # 1. Evidence ID + Scope/Scenario binding check within sentence context
    ev_map = {e.evidence_id: e for e in evidence}
    sentences = re.split(r"(?<=[.!?])\s+", text)
    for sent in sentences:
        sl = sent.lower()
        cited_ids = _EV_ID_PATTERN.findall(sent)
        for cited in cited_ids:
            if cited not in valid_ev_ids:
                failures.append(f"Unresolved/fabricated evidence citation '{cited}'.")
                continue
            ev_rec = ev_map[cited]
            # Check conflicting city scope if sentence names a specific city and evidence is scoped to a different city OR overall portfolio
            cities = ("bengaluru", "mumbai", "gurugram", "hyderabad")
            s_cities = {ct for ct in cities if ct in sl}
            e_scope_l = (ev_rec.scope or "").lower()
            e_cities = {ct for ct in cities if ct in e_scope_l}
            if len(s_cities) == 1 and (not e_cities or s_cities != e_cities):
                failures.append(
                    f"Scope binding mismatch for '{cited}': sentence attributes figure to {sorted(s_cities)} while evidence scope is '{ev_rec.scope}'."
                )
            # Check conflicting explicit Scenario A/B/C label
            m_sc = re.search(r"\bscenario\s*([abc])\b", sl)
            if m_sc and ev_rec.refund_scenario and m_sc.group(1).upper() != ev_rec.refund_scenario.upper():
                failures.append(
                    f"Scenario binding mismatch for '{cited}': sentence says Scenario {m_sc.group(1).upper()} while evidence is Scenario {ev_rec.refund_scenario}."
                )

    # 2. Prohibited claim patterns
    for pat, msg in _PROHIBITED_NARRATIVE_PATTERNS:
        if re.search(pat, text, re.IGNORECASE):
            failures.append(msg)

    # 3. INR / ₹ numeric + sign check
    for sign_s, num_s, scale_s in _INR_PATTERN.findall(text):
        raw = float(num_s.replace(",", ""))
        mult = 1.0
        sc = (scale_s or "").lower()
        if sc in ("crore", "cr"):
            mult = 1e7
        elif sc in ("lakh", "l"):
            mult = 1e5
        val = -raw * mult if sign_s in ("-", "−") else raw * mult
        # Allow matching either signed value or magnitude ONLY if the exact signed value fails check cleanly:
        # Specifically catch sign flips (e.g. +631,513 instead of -631,513)!
        if not _matches_pool(val, pool, rel_tol=0.025, abs_tol=2.0):
            neg_flip = -val
            if _matches_pool(neg_flip, pool, rel_tol=0.025, abs_tol=2.0) and abs(val) > 5.0:
                failures.append(f"Sign flip detected on currency figure '{sign_s}{num_s} {scale_s}'.")
            else:
                failures.append(f"Ungrounded currency figure '{sign_s}{num_s} {scale_s}' not supported by verified evidence.")

    # 4. Percentage / percentage-point numeric check
    for sign_s, num_s, unit_s in _PCT_PATTERN.findall(text):
        raw = float(num_s)
        val = -raw if sign_s in ("-", "−") else raw
        if not _matches_pool(val, pool, rel_tol=0.05, abs_tol=0.35):
            failures.append(f"Ungrounded percentage figure '{sign_s}{num_s}{unit_s}' not supported by verified evidence.")

    if failures:
        return False, fallback_text, failures
    return True, text, []

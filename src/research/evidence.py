"""Structured evidence provenance store & thread-safe lookup cache."""

from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone
from threading import Lock
from typing import Any

from src.research.schemas import EvidenceRecord


DATA_VERSION = "nightowl_duckdb_v1.0_cutoff_2026-11-22"

_STORE_LOCK = Lock()
_EVIDENCE_CACHE: OrderedDict[str, EvidenceRecord] = OrderedDict()
_MAX_CACHE = 2000


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def register_evidence(records: list[EvidenceRecord]) -> None:
    """Store evidence records in bounded in-memory provenance lookup."""
    with _STORE_LOCK:
        for r in records:
            _EVIDENCE_CACHE[r.evidence_id] = r
            _EVIDENCE_CACHE.move_to_end(r.evidence_id)
        while len(_EVIDENCE_CACHE) > _MAX_CACHE:
            _EVIDENCE_CACHE.popitem(last=False)


def get_evidence_by_id(evidence_id: str) -> EvidenceRecord | None:
    with _STORE_LOCK:
        return _EVIDENCE_CACHE.get(evidence_id)


def make_evidence(
    *,
    prefix: str,
    idx: int,
    source_type: str,
    source_name: str,
    source_location: str,
    executed_query_or_tool: str,
    metric_id: str | None = None,
    metric_value: float | int | str | None = None,
    unit: str | None = None,
    scope: str = "All 4 Markets (16 Night-Enabled Stores)",
    observation_period: str = "2026-09-28 to 2026-11-22 IST",
    refund_scenario: str | None = None,
    numerator: float | int | None = None,
    denominator: float | int | None = None,
    formula: str | None = None,
    limitations: str | None = None,
    source_version: str = DATA_VERSION,
) -> EvidenceRecord:
    """Build a portable, verified EvidenceRecord (never exposes absolute OS paths)."""
    safe_loc = source_location.replace("\\", "/")
    if ":" in safe_loc[:3]:
        # Strip any accidental Windows drive prefix
        safe_loc = safe_loc.split("/")[-1]
    ev_id = f"EV-{prefix}-{idx:03d}"
    rec = EvidenceRecord(
        evidence_id=ev_id,
        source_type=source_type,
        source_name=source_name,
        source_version=source_version,
        source_location=safe_loc,
        metric_id=metric_id,
        metric_value=metric_value,
        unit=unit,
        scope=scope,
        observation_period=observation_period,
        refund_scenario=refund_scenario,
        numerator=numerator,
        denominator=denominator,
        formula=formula,
        executed_query_or_tool=executed_query_or_tool,
        limitations=limitations,
        generated_at=utc_now_iso(),
    )
    return rec


def list_recent_evidence(limit: int = 50) -> list[dict[str, Any]]:
    with _STORE_LOCK:
        items = list(_EVIDENCE_CACHE.values())[-limit:]
    return [x.model_dump() for x in reversed(items)]

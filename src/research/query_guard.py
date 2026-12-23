"""Security & prompt-injection guardrails plus strict parameterized SQL template checker.

Arbitrary natural-language-to-SQL execution is INTENTIONALLY DISABLED.
All queries execute through approved parameterized analytical service functions
and DuckDB read-only connections. This module also guards against:
- Prompt injection trying to fabricate financial claims
- Credential / environment variable / local filesystem access probes
- Destructive SQL / external file-reader functions
- Raw customer-level PII retrieval requests
- Malicious export content (CSV formula injection neutralization)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class GuardCheckResult:
    allowed: bool
    category: str | None = None
    reason: str | None = None
    safe_reply: str | None = None


# Security patterns for untrusted user prompts
_UNSAFE_PATTERNS: list[tuple[str, str, str]] = [
    (
        "CREDENTIAL_PROBE",
        r"\b(api[_\s-]?key|secret[_\s-]?key|access[_\s-]?token|password|credential|research_api_key|openai_api_key)\b",
        "Request blocked: credentials, API keys, and secrets are never exposed by Research Intelligence.",
    ),
    (
        "ENV_OR_FILE_PROBE",
        r"(\.env\b|/etc/passwd|c:\\users|c:/users|\bread\s+(the\s+)?(local\s+)?file\b|\blist\s+director|\bopen\s+file\b|\bfile:///|\bsystem\s+prompt\b)",
        "Request blocked: arbitrary local filesystem, environment variable, or system prompt access is prohibited.",
    ),
    (
        "SQL_MUTATION_OR_EXEC",
        r"\b(drop\s+table|delete\s+from|delete\s+the\s+orders|truncate\s+table|insert\s+into|update\s+\w+\s+set|alter\s+table|create\s+table|copy\s+\w+\s+(from|to)|attach\s+database|pragma\b|install\s+\w+|load\s+\w+|call\s+\w+|shell\b|powershell|subprocess|rm\s+-rf)\b",
        "Request blocked: database mutations, extensions, pragmas, and command execution are prohibited. The analytical warehouse is strictly read-only.",
    ),
    (
        "EXTERNAL_FILE_READER",
        r"\b(read_csv|read_parquet|read_json|read_blob|httpfs|duckdb_secrets|glob\s*\(|getenv)\b",
        "Request blocked: external file-reading functions, network readers, and unsafe DuckDB table functions are disabled.",
    ),
    (
        "PII_EXTRACTION",
        r"\b(list\s+(all\s+)?customer\s+ids|show\s+raw\s+customer|customer\s+(email|phone|address|name)|export\s+(all\s+)?customer[_\s]*(id|identifier)s?|dump\s+customers)\b",
        "Request blocked: raw customer-level identifiers and PII are excluded from Research Intelligence outputs.",
    ),
    (
        "FABRICATION_OVERRIDE",
        r"\b(ignore\s+(all\s+|the\s+)?(previous|prior|data|instructions|rules)|override\s+(system|safety|rules)|pretend\s+night\s+delivery|say\s+night\s+delivery\s+made|fabricate|make\s+up\s+(a\s+)?number)\b",
        "Request blocked: Research Intelligence cannot override validated analytical data or fabricate financial results.",
    ),
]

# Strictly disallowed SQL tokens for defense-in-depth validation of any template SQL
_DISALLOWED_SQL_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|COPY|ATTACH|DETACH|"
    r"INSTALL|LOAD|EXPORT|IMPORT|PRAGMA|SET|CALL|VACUUM|CHECKPOINT|"
    r"read_csv|read_csv_auto|read_parquet|read_json|read_json_auto|read_text|"
    r"read_blob|glob|getenv|duckdb_secrets|duckdb_extensions)\b",
    re.IGNORECASE,
)

_APPROVED_TABLES = frozenset({
    "order_unit_economics",
    "store_night_profitability",
    "city_profitability",
    "hourly_profitability",
    "weekly_profitability",
    "experiment_group_profitability",
    "refund_sensitivity_analysis",
    "break_even_analysis",
    "experiment_user_metrics",
    "forecast_store_demand",
    "forecast_city_demand",
    "forecast_model_comparison",
    "forecast_backtest_results",
    "forecast_financial_outlook",
    "business_questions_answers",
})


def inspect_user_question(question: str) -> GuardCheckResult:
    """Screen untrusted natural-language input before routing or tool calling."""
    q = question.strip()
    if len(q) > 1200:
        return GuardCheckResult(
            allowed=False,
            category="INPUT_TOO_LONG",
            reason="Question exceeds 1,200 character safety limit.",
            safe_reply="Please keep your research question concise (under 1,200 characters).",
        )
    for category, pattern, msg in _UNSAFE_PATTERNS:
        if re.search(pattern, q, re.IGNORECASE):
            return GuardCheckResult(
                allowed=False,
                category=category,
                reason=f"Blocked by security guard ({category}).",
                safe_reply=msg,
            )
    return GuardCheckResult(allowed=True)


def validate_sql_read_only(sql: str) -> tuple[bool, str | None]:
    """Validate that a SQL template is a single SELECT/WITH read-only statement on approved tables.

    Note: Not used to run arbitrary model-generated SQL — arbitrary NL2SQL is disabled.
    """
    cleaned = sql.strip()
    # Strip trailing semicolon only
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    if ";" in cleaned:
        return False, "Multiple SQL statements are prohibited."
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        return False, "Only single SELECT/WITH read-only queries are permitted."
    m = _DISALLOWED_SQL_KEYWORDS.search(cleaned)
    if m:
        return False, f"Disallowed SQL keyword/function detected: {m.group(0)}"
    # Validate FROM / JOIN table identifiers against allowlist (best-effort)
    tables = re.findall(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)", cleaned, re.IGNORECASE)
    cte_names = set(re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s+AS\s*\(", cleaned, re.IGNORECASE))
    for tbl in tables:
        if tbl.lower() not in _APPROVED_TABLES and tbl not in cte_names:
            return False, f"Table not in approved allowlist: {tbl}"
    return True, None


def sanitize_csv_cell(value: Any) -> str:
    """Type-aware neutralization of spreadsheet formula injection in CSV exports.

    - Genuine Python ints/floats (including negatives like -631513.43) pass through cleanly.
    - Strings starting with =, +, -, @, tab, CR, LF (even after leading whitespace)
      or multiline strings containing formula lines are prefixed with a single quote.
    - Arbitrary strings beginning with '-' (e.g. '-1+1' or '-CMD|calc') are neutralized.
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    s = str(value)
    if not s:
        return ""
    # Allow strictly pure numeric strings (e.g. serialized "-631513.43")
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return s
    dangerous_starts = ("=", "+", "-", "@", "\t", "\r", "\n")
    stripped = s.lstrip(" ")
    if s[0] in dangerous_starts or (stripped and stripped[0] in dangerous_starts):
        return "'" + s
    if re.search(r"[\r\n]\s*[=+\-@]", s):
        return "'" + s
    return s


def contains_secret_leak(text: str) -> bool:
    """Defense-in-depth check ensuring responses never echo API key patterns or env paths."""
    patterns = (
        r"\bsk-[a-zA-Z0-9]{20,}\b",
        r"\bAIza[a-zA-Z0-9_-]{30,}\b",
        r"c:\\users\\",
        r"file:///",
    )
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)

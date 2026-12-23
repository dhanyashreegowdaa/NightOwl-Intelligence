"""Indian currency, numeric, percentage, and statistical formatting utilities."""

from __future__ import annotations

import math


def _indian_group_int(n: int) -> str:
    """Format a non-negative integer using Indian numbering (12,34,567)."""
    s = str(abs(n))
    if len(s) <= 3:
        return s
    last3 = s[-3:]
    rest = s[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    groups.reverse()
    return ",".join(groups) + "," + last3


def format_inr(value: float | int | None, decimals: int = 2, show_sign: bool = False) -> str:
    """Format a value in full Indian Rupee notation (e.g., ₹1,23,456.78)."""
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    v = float(value)
    sign = "-" if v < 0 else ("+" if show_sign and v > 0 else "")
    rounded = round(abs(v), decimals)
    if decimals == 0:
        return f"{sign}₹{_indian_group_int(int(rounded))}"
    whole_str, frac_str = f"{rounded:.{decimals}f}".split(".")
    return f"{sign}₹{_indian_group_int(int(whole_str))}.{frac_str}"


def format_inr_compact(value: float | int | None, show_sign: bool = False) -> str:
    """Format INR compactly using crore (Cr) and lakh (L) conventions."""
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    v = float(value)
    sign = "-" if v < 0 else ("+" if show_sign and v > 0 else "")
    av = abs(v)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    if av >= 1e3:
        return f"{sign}₹{_indian_group_int(int(round(av)))}"
    return f"{sign}₹{av:.2f}"


def format_count(value: float | int | None) -> str:
    """Format an integer count with standard commas."""
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    return f"{int(round(float(value))):,}"


def format_pct(value: float | int | None, decimals: int = 2, show_sign: bool = False) -> str:
    """Format a percentage value (already on 0-100 scale)."""
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    v = float(value)
    sign = "+" if show_sign and v > 0 else ""
    return f"{sign}{v:.{decimals}f}%"


def format_p_value(p: float | None) -> str:
    """Format p-value safely, avoiding exact-zero display for float64 underflow."""
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "N/A"
    if p == 0.0 or p < 1e-300:
        return "< 1e-300"
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def status_badge_text(value: float | None) -> tuple[str, str]:
    """Return accessible (label, tone) without relying solely on color."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ("N/A", "amber")
    if value > 0:
        return ("Profitable (+)", "green")
    if value < 0:
        return ("Loss (−)", "red")
    return ("Break-even (0)", "amber")

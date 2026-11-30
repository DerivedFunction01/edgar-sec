"""Date normalization helpers for Form N-PX text-era filings."""

from __future__ import annotations

from edgar_sec.foundation.text.date_patterns import FULL_DATE_ANY_RE, SHORT_DATE_RE
from edgar_sec.foundation.text.dates import parse_date


def _canonical_date(value: str | None, reference_year: int | None = None) -> str | None:
    """Normalize a filed date string to the MM/DD/YYYY schema shape."""
    if not value:
        return None
    parsed = parse_date(value.strip(), reference_year=reference_year)
    if parsed is None:
        return value.strip()
    components = parsed.components
    return f"{components.month:02d}/{components.day:02d}/{components.year:04d}"


def _full_dates(value: str) -> list[str]:
    """All complete date strings in a value, in order of appearance."""
    found = []
    for match in FULL_DATE_ANY_RE.finditer(value):
        parsed = parse_date(match.group(0))
        if parsed is not None and "2digit" not in parsed.format_id:
            found.append(match.group(0))
    return found


def _short_dates(value: str, reference_year: int | None = None) -> list[str]:
    """All two-digit-year date strings in a value, in order."""
    probe_year = reference_year if reference_year is not None else 2000
    found = []
    for match in SHORT_DATE_RE.finditer(value):
        parsed = parse_date(match.group(0), reference_year=probe_year)
        if parsed is not None and "2digit" in parsed.format_id:
            found.append(match.group(0))
    return found

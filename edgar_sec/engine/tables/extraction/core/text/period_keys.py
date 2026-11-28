"""Period keys over gate text lines.

The extraction evidence gates' shared line-level period vocabulary.
"""

from __future__ import annotations

import re
from functools import lru_cache

from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.foundation.text.date_patterns import (
    ISO_DATE_RE,
    MONTH_NAME_WORD_RE,
    MONTH_PATTERN,
    NUMERIC_DATE_RE,
    ORDINAL_SUFFIX_PATTERN,
    STRICT_MONTH_PATTERN,
    YEAR_TOKEN_PATTERN,
    YEAR_TOKEN_SEARCH_RE,
    month_name_to_index,
)
from edgar_sec.foundation.text.date_years import expand_2digit_year


def priced_years(line: str) -> list[str]:
    """The line's year tokens, the foundation's full-range shape."""
    return YEAR_TOKEN_SEARCH_RE.findall(line)


def numeric_dates(line: str) -> list[str]:
    """The line's numeric dates in the priced shape (slash only)."""
    return [
        match.group(0)
        for match in NUMERIC_DATE_RE.finditer(line)
        if len(match.group(0).split("/")) == 3
    ]


def period_keys(line: str) -> set:
    """Distinct period keys of one line: years, months, dates."""
    keys = set()
    for year in priced_years(line):
        keys.add(("y", year))
    for month in MONTH_NAME_WORD_RE.findall(line):
        keys.add(("m", month.lower()))
    for date in numeric_dates(line):
        keys.add(("d", date))
    return keys


def starts_with_numeric_date(stripped: str) -> bool:
    """A stripped line opening with a slash-separated numeric date."""
    date = NUMERIC_DATE_RE.match(stripped)
    return date is not None and len(date.group(0).split("/")) == 3


def starts_with_period(line: str) -> bool:
    """A bare line opening with a month, a year, or a date."""
    stripped = line.strip(" |")
    if MONTH_NAME_WORD_RE.match(stripped):
        return True
    if YEAR_TOKEN_SEARCH_RE.match(stripped):
        return True
    return starts_with_numeric_date(stripped)


@lru_cache(maxsize=None)
def _abbrev_month_re(abbrev_months: tuple[str, ...]) -> re.Pattern:
    return re.compile(
        rf"\b(?:{build_alternation(abbrev_months, auto_escape=True)})\b"
    )


def abbrev_month_pattern(abbrev_months) -> re.Pattern:
    """A caller's priced abbreviated-month alternation, compiled."""
    return _abbrev_month_re(tuple(abbrev_months))


def period_keys_with_abbrev(line: str, abbrev_months) -> set:
    """Period keys plus ("am", month) abbreviated-month keys."""
    keys = period_keys(line)
    for month in abbrev_month_pattern(abbrev_months).findall(line):
        keys.add(("am", month.lower()))
    return keys


def normalized_period_keys(content: str, reference_year: int | None) -> set:
    """Period keys with slash years read through the settled
    2-digit expansion against the reference year, so one date
    keys identically however it is written."""
    keys = set()
    for kind, value in period_keys(content):
        if kind == "d" and reference_year is not None:
            month, day, year = value.split("/")
            if len(year) < 4:
                year = str(
                    expand_2digit_year(int(year), reference_year=reference_year)
                )
            value = f"{month}/{day}/{year}"
        keys.add((kind, value))
    return keys


_STUB_PREFIX_ALT = build_alternation(
    ["balance", r"allowance(?:\s+for\s+[a-z ]+?)?", "alll", "acl"],
    sort_longest_first=False,
)
STUB_DATE_RE = re.compile(
    rf"^{_STUB_PREFIX_ALT}?\s*,?\s*"
    rf"({MONTH_PATTERN})\s+(\d{{1,2}})(?:{ORDINAL_SUFFIX_PATTERN})?\s*,?\s*"
    rf"({YEAR_TOKEN_PATTERN})?$"
)


def stub_date_key(cell: str) -> tuple[int, int] | None:
    """One stub cell's (month, day) key, or None when unparsed."""
    match = STUB_DATE_RE.match(cell)
    if not match:
        return None
    index = month_name_to_index(match.group(1))
    if index is None:
        return None
    return (index, int(match.group(2)))


_DATE_FULL_RE = re.compile(
    rf"\b({STRICT_MONTH_PATTERN})\s+\d{{1,2}}(?:{ORDINAL_SUFFIX_PATTERN})?,?\s+"
    rf"({YEAR_TOKEN_PATTERN})\b",
    re.IGNORECASE,
)
_DATE_MY_RE = re.compile(
    rf"\b({STRICT_MONTH_PATTERN})\s+({YEAR_TOKEN_PATTERN})\b", re.IGNORECASE
)


def year_month_keys(segment: str) -> set[tuple[int, int]]:
    """(year, month) keys in one segment, the priced date shapes."""
    out: set[tuple[int, int]] = set()
    for match in _DATE_FULL_RE.finditer(segment):
        index = month_name_to_index(match.group(1))
        if index is not None:
            out.add((int(match.group(2)), index))
    for match in _DATE_MY_RE.finditer(segment):
        index = month_name_to_index(match.group(1))
        if index is not None:
            out.add((int(match.group(2)), index))
    for match in NUMERIC_DATE_RE.finditer(segment):
        parts = match.group(0).split("/")
        if len(parts) == 3 and len(parts[2]) == 4:
            out.add((int(parts[2]), int(parts[0])))
    for match in ISO_DATE_RE.finditer(segment):
        year, month, _day = match.group(0).split("-")
        out.add((int(year), int(month)))
    return out

"""Cover extraction for Form N-PX text-era filings.

Cell-stream line extraction, the reporting-period recognizers, and
the registrant-name fallbacks.
"""

from __future__ import annotations

from html.parser import HTMLParser
import re

from edgar_sec.engine.forms.common.values.dates import reported_year
from edgar_sec.engine.forms.form_npx.text_dates import (
    _canonical_date,
    _full_dates,
    _short_dates,
)
from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.foundation.text.date_patterns import (
    DATE_CONTINUATION_RE,
    MONTH_PATTERN,
    PERIOD_PROSE_LEAD_PAT,
    REPORTING_PERIOD_LABEL_RE,
    REPORTING_PERIOD_VALUE_RE,
    YEAR_TOKEN_PATTERN,
)
from edgar_sec.foundation.text.dates import parse_date

_FILE_NUMBER_RE = re.compile(
    r"Investment Company Act file (?:number|no\.)\s*:?\s*([0-9][0-9-]*)",
    re.IGNORECASE,
)
_FILE_NUMBER_FALLBACK_RE = re.compile(
    r"file (?:number|no\.)\s*:?\s*(811-[0-9-]+)", re.IGNORECASE
)
_PERIOD_RE = REPORTING_PERIOD_VALUE_RE
_PERIOD_LABEL_RE = REPORTING_PERIOD_LABEL_RE
_RANGE_SEPARATOR_ALT = build_alternation(
    ("to", "through", "-", "\u2013", "\u2014"), auto_escape=True
)
_PERIOD_PROSE_RE = re.compile(
    rf"{PERIOD_PROSE_LEAD_PAT}\s+"
    rf"({MONTH_PATTERN}\s+\d{{1,2}},?\s+{YEAR_TOKEN_PATTERN}\s+"
    rf"{_RANGE_SEPARATOR_ALT}\s+"
    rf"{MONTH_PATTERN}\s+\d{{1,2}},?\s+{YEAR_TOKEN_PATTERN})",
    re.IGNORECASE,
)
_MONTH_DAY_FRAGMENT_RE = re.compile(r"^\s*([A-Za-z]+)\s+(\d{1,2})\s*,?\s*$")
_TRAILING_FRAGMENT_RE = re.compile(r"([A-Za-z]+)\s+(\d{1,2})\s*,?\s*$")
_DASH_LINE_RE = re.compile(r"^[-—\s]+$")
_CONFORMED_NAME_RE = re.compile(r"COMPANY CONFORMED NAME\s*:\s*(.+)$")
_NAME_LABEL_ALT = build_alternation(
    ("Name of Fund", "Registrant Name", "Name of Registrant")
)
_NAME_LABEL_RE = re.compile(rf"^{_NAME_LABEL_ALT}\s*:\s*(.+)$", re.IGNORECASE)
_NAME_CUT_ALT = build_alternation(("Fund Address", "Address", "Name and address"))
_NAME_CUT_RE = re.compile(rf"\s+{_NAME_CUT_ALT}\s*:.*$", re.IGNORECASE)
_AMENDMENT_TYPE_RE = re.compile(r"<TYPE>\s*(N-PX/A)\b")
_AMENDMENT_FORM_RE = re.compile(r"FORM\s+N-PX/A\b", re.IGNORECASE)
_AMENDMENT_TITLE_RE = re.compile(
    r"AMENDMENT\s+(?:NO\.\s*\d+\s+)?TO\s+(?:THE\s+)?ANNUAL REPORT OF PROXY VOTING",
    re.IGNORECASE,
)
_FUND_TITLE_RE = re.compile(
    r"PROXY VOTING RECORD OF REGISTERED MANAGEMENT INVESTMENT COMPAN",
    re.IGNORECASE,
)
_MANAGER_TITLE_RE = re.compile(
    r"PROXY VOTING RECORD OF (?:AN?\s+)?INSTITUTIONAL INVESTMENT MANAGER",
    re.IGNORECASE,
)


class _CellLineExtractor(HTMLParser):
    """Collect text lines with table cell boundaries as line breaks."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []

    def handle_starttag(self, tag: str, attrs: object) -> None:
        if tag in ("td", "th", "tr", "table", "p", "br"):
            self.lines.append("")

    def handle_data(self, data: str) -> None:
        for piece in data.split("\n"):
            piece = piece.strip()
            if piece:
                self.lines.append(piece)


def _text_lines(raw_bytes: bytes) -> list[str]:
    text = raw_bytes.decode("utf-8", errors="replace")
    if "<" in text:
        extractor = _CellLineExtractor()
        extractor.feed(text)
        return [line for line in extractor.lines if line]
    return [line.strip() for line in text.splitlines() if line.strip()]


def _period_end(lines: list[str], text: str) -> str | None:
    candidates: list[str] = []
    match = _PERIOD_RE.search(text)
    if match:
        candidates.append(match.group(1))
    prose = _PERIOD_PROSE_RE.search(text)
    for idx, line in enumerate(lines):
        label = _PERIOD_LABEL_RE.search(line)
        if label is None:
            continue
        value = label.group(1).strip()
        cursor = idx + 1
        if not value and cursor < len(lines):
            value = lines[cursor].strip()
            cursor += 1
        joins = 0
        while (
            joins < 2
            and cursor < len(lines)
            and len(_full_dates(value)) < 2
            and DATE_CONTINUATION_RE.match(lines[cursor].strip())
        ):
            value = f"{value} {lines[cursor].strip()}"
            cursor += 1
            joins += 1
        if value:
            candidates.append(value)
    if prose:
        candidates.append(prose.group(1))
    ordered = sorted(candidates, key=lambda c: -len(_full_dates(c)))
    for candidate in ordered:
        dates = _full_dates(candidate)
        if dates:
            trailing = _TRAILING_FRAGMENT_RE.search(candidate)
            if len(dates) == 1 and trailing:
                start = parse_date(dates[0])
                probe = parse_date(f"{trailing.group(1)} 1, 2000")
                if start is not None and probe is not None:
                    year = start.components.year
                    if (probe.components.month, int(trailing.group(2))) <= (
                        start.components.month,
                        start.components.day,
                    ):
                        year += 1
                    return _canonical_date(
                        f"{trailing.group(1)} {trailing.group(2)}, {year}"
                    )
            return _canonical_date(dates[-1])
        fragment = _MONTH_DAY_FRAGMENT_RE.match(candidate)
        if fragment:
            siblings = _full_dates(" ".join(candidates))
            if siblings:
                start = parse_date(siblings[0])
                probe = parse_date(f"{fragment.group(1)} 1, 2000")
                if start is not None and probe is not None:
                    year = start.components.year
                    if (probe.components.month, int(fragment.group(2))) <= (
                        start.components.month,
                        start.components.day,
                    ):
                        year += 1
                    return _canonical_date(
                        f"{fragment.group(1)} {fragment.group(2)}, {year}"
                    )
    anchor_year = reported_year(tuple(_full_dates(text)))
    if anchor_year is not None:
        for candidate in candidates:
            shorts = _short_dates(candidate, anchor_year)
            if shorts:
                resolved = _canonical_date(shorts[-1], anchor_year)
                if resolved and "/" in resolved and len(resolved) == 10:
                    return resolved
    for candidate in candidates:
        resolved = _canonical_date(candidate.split("-")[-1])
        if resolved:
            return resolved
    return None


def _name_fallbacks(lines: list[str], file_number: str | None) -> str | None:
    """Cover-name recognizers for layouts the primary heuristic misses."""
    for line in lines:
        conformed = _CONFORMED_NAME_RE.search(line)
        if conformed:
            return conformed.group(1).strip()
        labeled = _NAME_LABEL_RE.match(line.strip())
        if labeled:
            return _NAME_CUT_RE.sub("", labeled.group(1)).strip()
    for idx, line in enumerate(lines):
        if "exact name of registrant" in line.lower() and idx > 0:
            for back in range(idx - 1, max(idx - 3, -1), -1):
                candidate = lines[back].strip()
                if (
                    candidate
                    and ":" not in candidate
                    and not _DASH_LINE_RE.match(candidate)
                ):
                    return candidate
    if file_number:
        for idx, line in enumerate(lines):
            if line.strip() == file_number and idx + 1 < len(lines):
                for following in lines[idx + 1 : idx + 3]:
                    candidate = following.strip()
                    if not candidate or _DASH_LINE_RE.match(candidate):
                        continue
                    if ":" in candidate or "file" in candidate.lower():
                        continue
                    return candidate
    if file_number is None:
        for line in lines[:8]:
            candidate = line.strip()
            if (
                len(candidate) > 10
                and candidate == candidate.upper()
                and candidate.count(" ") >= 2
                and not any(
                    marker in candidate
                    for marker in (
                        "COMMISSION",
                        "UNITED STATES",
                        "FORM N-PX",
                        "PROXY VOTING",
                        "WASHINGTON",
                    )
                )
            ):
                return candidate
    return None


def _cover_fields(lines: list[str]) -> dict[str, str | None]:
    text = "\n".join(lines)
    collapsed = " ".join(text.split())
    file_number = None
    match = _FILE_NUMBER_RE.search(collapsed) or _FILE_NUMBER_FALLBACK_RE.search(
        collapsed
    )
    if match:
        file_number = match.group(1)
    period_end = _period_end(lines, text)
    name = None
    for idx, line in enumerate(lines):
        lowered = line.lower()
        if ("file number" in lowered or "file no." in lowered) and idx + 1 < len(lines):
            parts = []
            for following in lines[idx + 1 : idx + 3]:
                if "Exact name of registrant" in following:
                    break
                if any(char in following for char in '<>"'):
                    continue
                if _DASH_LINE_RE.match(following):
                    continue
                parts.append(following)
            if parts:
                name = " ".join(parts)
            break
    if name is None:
        name = _name_fallbacks(lines, file_number)
    return {
        "file_number": file_number,
        "period_of_report": period_end,
        "reporting_person_name": name,
    }


def _submission_type(text: str) -> str:
    """The amendment variant when the body's own header states it."""
    head = text[:8192]
    if (
        _AMENDMENT_TYPE_RE.search(head)
        or _AMENDMENT_FORM_RE.search(head)
        or _AMENDMENT_TITLE_RE.search(head)
    ):
        return "N-PX/A"
    return "N-PX"


def _report_type(lines: list[str]) -> str | None:
    """Report type from the cover title's registrant class language."""
    collapsed = " ".join(" ".join(lines).split())
    if _FUND_TITLE_RE.search(collapsed):
        return "FUND VOTING REPORT"
    if _MANAGER_TITLE_RE.search(collapsed):
        return "MANAGER VOTING REPORT"
    return None

"""Cover and summary extraction for Form 13F text-era filings."""

from __future__ import annotations

from dataclasses import dataclass
import re

from edgar_sec.domain.forms.families.form_13f.models import ManagerAddress
from edgar_sec.engine.forms.form_13f.text_values import _clean, _to_int
from edgar_sec.foundation.text.date_patterns import REPORT_QUARTER_ENDED_RE
from edgar_sec.foundation.text.patterns import RE_WHITESPACE

_DOCUMENT_RE = re.compile(
    r"<DOCUMENT>\s*<TYPE>([^<\n]+)(.*?)(?:</DOCUMENT>|\Z)",
    re.IGNORECASE | re.DOTALL,
)
_TEXT_RE = re.compile(r"<TEXT>(.*)", re.IGNORECASE | re.DOTALL)
_ADDRESS_RE = re.compile(r"Address:\s*(.+)\n\s*(.+)", re.IGNORECASE)
_CITY_STATE_RE = re.compile(r"(.+?)[,\s]+([A-Z]{2})\s+(\d{5}(?:-\d{4})?)?$")
_RESTATEMENT_RE = re.compile(r"\[\s*X\s*\]\s*is a restatement", re.IGNORECASE)
_NEW_HOLDINGS_RE = re.compile(r"\[\s*X\s*\]\s*adds new holdings", re.IGNORECASE)
_AMENDMENT_RE = re.compile(
    r"(?:Check here if Amendment\s*\[\s*X\s*\]"
    r"|If Amended report check here:\s*\|\s*X\s*\|)",
    re.IGNORECASE,
)
_PERIOD_RE = REPORT_QUARTER_ENDED_RE
_CAPTION_RES = (
    re.compile(r"^\(Name and Address of Institutional Investment Manager"),
    re.compile(r"^Name of Institutional Investment Manager\s*$"),
)
_TABLE_START_RE = re.compile(r"COLUMN 1", re.IGNORECASE)
_MANAGER_NAME_RE = re.compile(
    r"Institutional Investment Manager Filing this Report:\s*\n\s*Name:\s*(.+)",
    re.IGNORECASE,
)
_MANAGER_CAPTION_RE = re.compile(
    r"Institutional Investment Manager Filing this Report:\s*\n"
    r"(?:[ \t]*\n)*[ \t]*([^\n]+)",
    re.IGNORECASE,
)
_REPORTING_MANAGER_RE = re.compile(r"REPORTING MANAGER:\s*(.+)", re.IGNORECASE)
_NAMED_MANAGER_RE = re.compile(r"Name of Reporting Manager:\s*(.+)", re.IGNORECASE)
_NAME_LINE_RE = re.compile(r"^\s*Name:\s*(.+)", re.IGNORECASE | re.MULTILINE)
_FILE_NUMBER_RE = re.compile(r"Form 13F File Number:\s*([0-9]+-[0-9]+)", re.IGNORECASE)
_AMENDMENT_NUMBER_RE = re.compile(r"Amendment Number:\s*(\d+)", re.IGNORECASE)
_MANAGERS_COUNT_RE = re.compile(
    r"Number of Other Included Managers:\s*_*\s*([\d,]+)", re.IGNORECASE
)
_ENTRY_TOTAL_RE = re.compile(
    r"Information Table Entry Total:\s*_*\s*([\d,]+)", re.IGNORECASE
)
_VALUE_TOTAL_RE = re.compile(
    r"Information Table Value Total:[_\s]*\$?[_\s]*([\d,]+)", re.IGNORECASE
)
_CHECKED = r"(?:\[\s*X\s*\]|\(\s*X\s*\)|\|\s*X\s*\|)\s*"
_REPORT_TYPE_RES = tuple(
    (name, re.compile(_CHECKED + re.escape(name), re.IGNORECASE))
    for name in ("13F HOLDINGS REPORT", "13F NOTICE", "13F COMBINATION REPORT")
)
_REPORT_TYPE_FLEX_RES = tuple(
    (
        name,
        re.compile(
            r"\[\s*X\s*\]\s*13F\s+" + name.split(" ", 1)[1].replace(" ", r"\s+"),
            re.IGNORECASE,
        ),
    )
    for name in ("13F HOLDINGS REPORT", "13F NOTICE", "13F COMBINATION REPORT")
)


@dataclass(frozen=True, slots=True)
class _CoverFields:
    """Cover and summary values extracted from a text-era filing."""

    manager_name: str = ""
    address: ManagerAddress | None = None
    period: str | None = None
    file_number: str | None = None
    report_type: str | None = None
    is_amendment: bool = False
    amendment_number: int | None = None
    amendment_type: str | None = None
    managers_count: int | None = None
    entry_total: int | None = None
    value_total: int | None = None


def _search(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    if match is None:
        return None
    return _clean(match.group(1)) or None


def _filing_text(raw_bytes: bytes) -> tuple[str, str]:
    """Return (document text, submission type) unwrapping SEC envelopes."""
    text = raw_bytes.decode("utf-8", errors="replace")
    submission_type = ""
    doc_match = _DOCUMENT_RE.search(text)
    if doc_match is not None and doc_match.group(1).strip().upper().startswith("13F"):
        submission_type = doc_match.group(1).strip().upper()
        body = doc_match.group(2)
        text_match = _TEXT_RE.search(body)
        if text_match is not None:
            text = text_match.group(1)
    return text, submission_type


def _manager_from_caption(lines: list[str]) -> str | None:
    """Old covers put the manager name above its caption line."""
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not any(pattern.match(stripped) for pattern in _CAPTION_RES):
            continue
        above: list[str] = []
        cursor = index - 1
        while cursor >= 0 and len(above) < 2:
            candidate = lines[cursor].strip()
            cursor -= 1
            if not candidate or set(candidate) <= {"-", "_", "="}:
                continue
            above.append(candidate)
        if not above:
            return None
        if len(above) == 2 and "," in above[0] and any(ch.isdigit() for ch in above[0]):
            return _clean(above[1])
        return _clean(above[0])
    return None


def _manager_after_caption(text: str) -> str | None:
    """Some covers print the manager name under the filing caption."""
    match = _MANAGER_CAPTION_RE.search(text)
    if match is None:
        return None
    name = _clean(match.group(1))
    if not name or name.lower().startswith("name:"):
        return None
    return name


def _parse_cover(text: str) -> _CoverFields:
    period = _search(_PERIOD_RE, text)
    if period is None:
        period = _search(_PERIOD_RE, RE_WHITESPACE.sub(" ", text))
    manager_name = (
        _search(_MANAGER_NAME_RE, text)
        or _search(_NAME_LINE_RE, text)
        or _manager_from_caption(text.splitlines())
        or _manager_after_caption(text)
        or _search(_REPORTING_MANAGER_RE, text)
        or _search(_NAMED_MANAGER_RE, text)
    )
    table_start = _TABLE_START_RE.search(text)
    summary_scope = text[: table_start.start()] if table_start else text
    address = None
    address_match = _ADDRESS_RE.search(text)
    if address_match is not None:
        street = _clean(address_match.group(1))
        city_line = _clean(address_match.group(2))
        city_state = _CITY_STATE_RE.match(city_line)
        if city_state is not None:
            address = ManagerAddress(
                street,
                None,
                city_state.group(1).strip(),
                city_state.group(2),
                city_state.group(3),
            )
    report_type = None
    for candidate, pattern in _REPORT_TYPE_RES:
        if pattern.search(text):
            report_type = candidate
            break
    if report_type is None:
        for candidate, pattern in _REPORT_TYPE_FLEX_RES:
            if pattern.search(text):
                report_type = candidate
                break
    amendment_type = None
    if _RESTATEMENT_RE.search(text):
        amendment_type = "RESTATEMENT"
    elif _NEW_HOLDINGS_RE.search(text):
        amendment_type = "NEW HOLDINGS"
    return _CoverFields(
        manager_name=manager_name or "",
        address=address,
        period=period,
        file_number=_search(_FILE_NUMBER_RE, text),
        report_type=report_type,
        is_amendment=bool(_AMENDMENT_RE.search(text)),
        amendment_number=_to_int(_search(_AMENDMENT_NUMBER_RE, text)),
        amendment_type=amendment_type,
        managers_count=_to_int(_search(_MANAGERS_COUNT_RE, summary_scope)),
        entry_total=_to_int(_search(_ENTRY_TOTAL_RE, summary_scope)),
        value_total=_to_int(_search(_VALUE_TOTAL_RE, summary_scope)),
    )

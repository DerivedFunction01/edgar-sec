"""Issuer-block layouts for Form N-PX text-era filings.

The SGML meeting-date blocks and the generalized anchor-driven
block walk, with the block context they share.
"""

from __future__ import annotations

import re

from edgar_sec.domain.forms.families.form_npx.models import ProxyVoteRow
from edgar_sec.engine.forms.common.identity.entities import (
    CUSIP_TOKEN_PATTERN,
    CUSIP_TOKEN_RE,
    is_valid_cusip,
)
from edgar_sec.engine.forms.form_npx.cover import _DASH_LINE_RE
from edgar_sec.engine.forms.form_npx.text_dates import _canonical_date, _full_dates
from edgar_sec.engine.tables.numeric_cells import DECIMAL_AMOUNT_RE
from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.foundation.text.date_patterns import NUMERIC_SLASH_DATE_PAT

_MEETING_DATE_RE = re.compile(r"Meeting Date:?\s*(\S+)")
_CUSIP_LABEL_RE = re.compile(r"CUSIP/CINS:\s*(\S+)")
_SECURITY_TOKEN_RE = re.compile(r"Security\s+(\S+)")
_VOTE_CAST_ALT = build_alternation(
    (
        "For/Against",
        "For",
        "Against",
        "Withhold",
        "Withheld",
        "Abstain",
        "None",
        "Split",
    )
)
_MGMT_POSITION_ALT = build_alternation(("For", "Against", "None"))
_VOTE_LINE_RE = re.compile(
    r"^\s*\d+\s{2,}(.+?)\s{2,}"
    f"({_VOTE_CAST_ALT})"
    r"\s+"
    f"({_MGMT_POSITION_ALT})"
    r"\s*$",
    re.IGNORECASE,
)
_VOTE_TOKENS = frozenset({"FOR", "AGAINST", "WITHHOLD", "ABSTAIN", "NONE"})
_LABEL_LINES = frozenset(
    {
        "ISSUER NAME",
        "TICKER",
        "CUSIP",
        "MTG DATE",
        "PROPOSAL",
        "TYPE",
        "MTG TYPE",
        "VOTED?",
        "VOTE",
        "FOR/AGNST MGMT",
    }
)

_ISSUER_LABEL_RE = re.compile(r"^Issuer\s*:\s*(.+)$", re.IGNORECASE)
_CUSIP_VALUE_RE = re.compile(rf"\b(?:CUSIP|CINS)\s*:?\s*({CUSIP_TOKEN_PATTERN})\b")
_SECURITY_ID_RE = re.compile(rf"\bSecurity(?:\s+ID)?\s*:\s*({CUSIP_TOKEN_PATTERN})\b")
_SECURITY_ID_BARE_RE = re.compile(rf"\bSecurity ID\s+({CUSIP_TOKEN_PATTERN})\b")
_TICKER_LINE_RE = re.compile(r"\bTicker(?:\s+Symbol)?\s*:\s*(\S+)", re.IGNORECASE)
_MEETING_TERMINATOR_ALT = build_alternation(
    (r"\s{2,}", r"\s+Meeting Type", r"\s+Record Date", "$")
)
_MEETING_DATE_VALUE_RE = re.compile(
    rf"Meeting Date\s*:?\s*(.+?)(?:{_MEETING_TERMINATOR_ALT})",
    re.IGNORECASE,
)
_PROPONENT_ALT = build_alternation(
    ("Management", "Mgmt", "Shareholder", "Security Holder")
)
_PROPONENT_COMPANY_ALT = build_alternation(
    ("Management", "Mgmt", "Shareholder", "Security Holder", "Company")
)
_BLOCK_VOTE_LINE_RE = re.compile(
    r"^\s*(?:\d+(?:[.-]\d+)?[A-Za-z]?\.?|[A-Za-z]\.\d+)\s{2,}(.+?)\s{2,}"
    rf"(?:({_PROPONENT_ALT})\s{{2,}})?"
    rf"(?:---\s+)?({_VOTE_CAST_ALT})\*?"
    rf"(?:\s+({_VOTE_CAST_ALT})\*?)?"
    rf"(?:\s+{_PROPONENT_COMPANY_ALT})?"
    r"\s*$",
    re.IGNORECASE,
)
_SUMMARY_ISSUER_RE = re.compile(
    rf"^({NUMERIC_SLASH_DATE_PAT})\s+-\s+\w\s{{2,}}(.+?)\s+"
    rf"\*[A-Z.]+\*\s+({CUSIP_TOKEN_PATTERN})\b"
)
_EMBEDDED_LABEL_ALT = build_alternation(
    ("CUSIP", "CINS", "Security ID", "Ticker", "Meeting Date")
)
_EMBEDDED_LABEL_RE = re.compile(rf"\s+{_EMBEDDED_LABEL_ALT}\s*:")
_REC_WORD_RE = re.compile(r"\bRec\b")
_CAST_WORD_RE = re.compile(r"\bCast\b")
_PROPONENT_VOTE_ALT = build_alternation(
    ("Management", "Shareholder", "Security Holder")
)
_PROPONENT_VOTE_LINE_RE = re.compile(
    rf"^\s*{_PROPONENT_VOTE_ALT}\s{{2,}}"
    rf"(?:\d+[A-Za-z]?\.?|{DECIMAL_AMOUNT_RE.pattern})\s{{2,}}(.+?)\s{{2,}}"
    rf"({_MGMT_POSITION_ALT})\s+({_VOTE_CAST_ALT})"
    rf"(?:\s+(?:Yes|No)){{0,2}}\s*$",
    re.IGNORECASE,
)


def _issuer_before(lines: list[str], idx: int) -> str:
    for back in range(idx - 1, max(idx - 4, -1), -1):
        candidate = lines[back]
        if candidate and ":" not in candidate and "<" not in candidate:
            return candidate
    return ""


def _sgml_block_rows(
    lines: list[str], reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse issuer blocks anchored on Meeting Date lines (text layout)."""
    rows: list[ProxyVoteRow] = []
    issuer = ""
    cusip = None
    meeting_date = ""
    for idx, line in enumerate(lines):
        cusip_match = _CUSIP_LABEL_RE.search(line)
        if cusip_match is None:
            token = _SECURITY_TOKEN_RE.search(line)
            if token is not None and is_valid_cusip(token.group(1)):
                cusip_match = token
        if cusip_match:
            cusip = cusip_match.group(1)
            issuer = _issuer_before(lines, idx) or issuer
        date_match = _MEETING_DATE_RE.search(line)
        if date_match:
            meeting_date = _canonical_date(date_match.group(1), reference_year) or ""
            continue
        vote_match = _VOTE_LINE_RE.match(line)
        if vote_match and issuer:
            rows.append(
                ProxyVoteRow(
                    issuer_name=issuer,
                    meeting_date=meeting_date,
                    vote_description=vote_match.group(1).strip(),
                    cusip=cusip,
                    how_voted=(vote_match.group(2),),
                )
            )
    return rows


class _BlockContext:
    """Running issuer-block state for the generalized layouts."""

    def __init__(self) -> None:
        self.issuer = ""
        self.cusip: str | None = None
        self.meeting_date = ""
        self.armed = False
        self.pending_name = ""
        self.rec_first = False

    def arm(self) -> None:
        if not self.issuer and self.pending_name:
            self.issuer = self.pending_name
        if self.issuer:
            self.armed = True


_LABEL_WORDS = frozenset(
    {
        "SECURITY",
        "CUSIP",
        "TICKER",
        "SYMBOL",
        "MEETING",
        "DATE",
        "TYPE",
        "ITEM",
        "PROPOSAL",
        "VOTE",
        "ISIN",
        "AGENDA",
        "RECORD",
        "PROPONENT",
        "BALLOT",
        "STATUS",
        "MANAGEMENT",
        "RECOMMENDATION",
        "CAST",
    }
)
_LONE_LABELS = frozenset(
    {"security", "cusip", "cusip #", "meeting date", "ticker", "ticker symbol"}
)


def _set_meeting_date(
    ctx: _BlockContext, value: str, reference_year: int | None
) -> None:
    dates = _full_dates(value)
    if dates:
        ctx.meeting_date = _canonical_date(dates[0], reference_year) or ""
    elif value.split():
        ctx.meeting_date = _canonical_date(value.split()[0], reference_year) or ""


def _apply_block_anchor(
    ctx: _BlockContext,
    line: str,
    reference_year: int | None,
    next_line: str | None = None,
) -> bool:
    """Update block context from one line; True when it is an anchor."""
    stripped = line.strip()
    matched = False
    issuer_match = _ISSUER_LABEL_RE.match(stripped)
    if issuer_match:
        name = issuer_match.group(1).strip()
        cut = _EMBEDDED_LABEL_RE.search(name)
        if cut:
            name = name[: cut.start()].strip()
        ctx.issuer = name
        ctx.cusip = None
        ctx.meeting_date = ""
        ctx.armed = True
        matched = True
    cusip = None
    for pattern in (
        _CUSIP_LABEL_RE,
        _SECURITY_ID_RE,
        _SECURITY_ID_BARE_RE,
        _CUSIP_VALUE_RE,
    ):
        found = pattern.search(line)
        if found:
            cusip = found.group(1)
            break
    if cusip is None:
        token = _SECURITY_TOKEN_RE.search(line)
        if token is not None and is_valid_cusip(token.group(1)):
            cusip = token.group(1)
    if (
        cusip is None
        and next_line is not None
        and stripped.lower() in _LONE_LABELS
        and CUSIP_TOKEN_RE.fullmatch(next_line.strip())
    ):
        cusip = next_line.strip()
    if cusip is not None:
        ctx.cusip = cusip
        ctx.arm()
        matched = True
    if _TICKER_LINE_RE.search(line):
        ctx.arm()
        matched = True
    date_match = _MEETING_DATE_VALUE_RE.search(line)
    if date_match:
        _set_meeting_date(ctx, date_match.group(1).strip(), reference_year)
        ctx.arm()
        matched = True
    elif (
        next_line is not None
        and stripped.lower().rstrip(":") == "meeting date"
        and _full_dates(next_line.strip())
    ):
        _set_meeting_date(ctx, next_line.strip(), reference_year)
        ctx.arm()
        matched = True
    summary = _SUMMARY_ISSUER_RE.match(stripped)
    if summary:
        ctx.issuer = summary.group(2).strip()
        ctx.cusip = summary.group(3)
        ctx.meeting_date = _canonical_date(summary.group(1), reference_year) or ""
        ctx.armed = True
        return True
    if matched:
        return True
    lowered = stripped.lower()
    if _REC_WORD_RE.search(line) and _CAST_WORD_RE.search(line):
        ctx.rec_first = True
        return True
    if "proposal" in lowered and "vote" in lowered:
        ctx.rec_first = (
            "mgt rec" in lowered
            or "mgmt rec" in lowered
            or ("recommend" in lowered and "vote cast" in lowered)
        )
        return True
    if (
        stripped
        and ":" not in stripped
        and "<" not in stripped
        and not _DASH_LINE_RE.match(stripped)
        and len(stripped) > 2
        and any(char.isalpha() for char in stripped)
        and stripped.upper() not in _LABEL_LINES
        and stripped.upper() not in _LABEL_WORDS
    ):
        ctx.pending_name = stripped
    return False


def _block_rows(
    lines: list[str], reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse issuer-block text layouts beyond the two attested shapes."""
    rows: list[ProxyVoteRow] = []
    ctx = _BlockContext()
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        next_line = lines[idx + 1] if idx + 1 < len(lines) else None
        if _apply_block_anchor(ctx, line, reference_year, next_line):
            idx += 1
            continue
        if not (ctx.armed and ctx.issuer):
            idx += 1
            continue
        proponent = _PROPONENT_VOTE_LINE_RE.match(line)
        if proponent is None and next_line is not None:
            proponent = _PROPONENT_VOTE_LINE_RE.match(f"{line} {next_line}")
            if proponent is not None:
                idx += 1
        if proponent is not None:
            description = proponent.group(1).strip()
            if description:
                rows.append(
                    ProxyVoteRow(
                        issuer_name=ctx.issuer,
                        meeting_date=ctx.meeting_date,
                        vote_description=description,
                        cusip=ctx.cusip,
                        how_voted=(proponent.group(3),),
                    )
                )
            idx += 1
            continue
        vote_match = _BLOCK_VOTE_LINE_RE.match(line)
        if vote_match is None and next_line is not None:
            vote_match = _BLOCK_VOTE_LINE_RE.match(f"{line}  {next_line}")
            if vote_match is not None:
                idx += 1
        if vote_match:
            first, second = vote_match.group(3), vote_match.group(4)
            how = second if (ctx.rec_first and second) else first
            description = vote_match.group(1).strip()
            if description and description.upper() not in _LABEL_LINES:
                parts = [description]
                ahead = idx + 1
                while ahead < len(lines):
                    frag = lines[ahead].strip()
                    if (
                        not frag
                        or len(frag) > 95
                        or frag != frag.upper()
                        or not any(char.isalpha() for char in frag)
                        or _BLOCK_VOTE_LINE_RE.match(lines[ahead])
                        or _SUMMARY_ISSUER_RE.match(frag)
                        or _CUSIP_VALUE_RE.search(frag)
                    ):
                        break
                    parts.append(frag)
                    ahead += 1
                rows.append(
                    ProxyVoteRow(
                        issuer_name=ctx.issuer,
                        meeting_date=ctx.meeting_date,
                        vote_description=" ".join(parts),
                        cusip=ctx.cusip,
                        how_voted=(how,),
                    )
                )
                idx = ahead
                continue
        idx += 1
    return rows

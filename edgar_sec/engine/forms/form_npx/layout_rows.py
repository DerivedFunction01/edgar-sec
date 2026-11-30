"""Named text layouts for Form N-PX text-era filings.

The space-joined columnar scan (Hancock), the fixed-width
issuer-prefixed layout (Boulder), the two-part split-vote layout,
and the symbol-column layout (Kayne).
"""

from __future__ import annotations

import re

from edgar_sec.domain.forms.families.form_npx.models import ProxyVoteRow
from edgar_sec.engine.forms.common.identity.entities import CUSIP_TOKEN_PATTERN
from edgar_sec.engine.forms.form_npx.cover import _DASH_LINE_RE
from edgar_sec.engine.forms.form_npx.text_dates import _canonical_date
from edgar_sec.engine.tables.numeric_cells import DECIMAL_AMOUNT_RE
from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.foundation.text.date_patterns import (
    NUMERIC_SLASH_DATE_4Y_PAT,
    NUMERIC_SLASH_DATE_PAT,
)

_HANCOCK_VOTE_ALT = build_alternation(("FOR", "AGAINST", "WITHHOLD", "ABSTAIN", "NONE"))
_HANCOCK_REC_ALT = build_alternation(("FOR", "AGAINST", "NONE"))
_HANCOCK_ISSUER_RE = re.compile(
    rf"([A-Z][A-Za-z0-9&.,'() -]{{2,}}?)\s+([A-Z]{{1,5}})\s+({CUSIP_TOKEN_PATTERN})\s+"
    rf"({NUMERIC_SLASH_DATE_PAT})\s+(Annual|Special|Written Consent)\b"
)
_HANCOCK_PROPOSAL_RE = re.compile(
    rf"({DECIMAL_AMOUNT_RE.pattern})\s+(.+?)\s+(MGMT|SH)\s+(YES|NO)\s+"
    rf"({_HANCOCK_VOTE_ALT})\s+({_HANCOCK_REC_ALT})\b",
    re.IGNORECASE,
)
_HANCOCK_SCAN_RE = re.compile(
    rf"(?P<issuer>{_HANCOCK_ISSUER_RE.pattern})|"
    rf"(?P<proposal>{_HANCOCK_PROPOSAL_RE.pattern})"
)


def _hancock_rows(
    lines: list[str], reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse the space-joined columnar text layout by a global scan."""
    text = " ".join(" ".join(lines).split())
    if "ISSUER NAME" not in text or "MTG DATE" not in text:
        return []
    rows: list[ProxyVoteRow] = []
    issuer = ""
    cusip: str | None = None
    meeting_date = ""
    for match in _HANCOCK_SCAN_RE.finditer(text):
        if match.lastgroup == "issuer":
            issuer = match.group(1).strip()
            cusip = match.group(3)
            meeting_date = _canonical_date(match.group(4), reference_year) or ""
            continue
        if not issuer:
            continue
        rows.append(
            ProxyVoteRow(
                issuer_name=issuer,
                meeting_date=meeting_date,
                vote_description=match.group(7).strip(),
                cusip=cusip,
                how_voted=(match.group(10).upper(),),
            )
        )
    return rows


_MEETING_TYPE_ALT = build_alternation(("Annual", "Special", "Written Consent"))
_BOULDER_VOTE_ALT = build_alternation(("For", "Against", "Abstain", "Withhold", "None"))
_BOULDER_REC_ALT = build_alternation(("For", "Against", "Abstain", "None"))
_BOULDER_ISSUER_RE = re.compile(
    rf"^(.+?)\s{{2,}}([A-Z.]{{1,5}})\s+({CUSIP_TOKEN_PATTERN})\s+"
    rf"({NUMERIC_SLASH_DATE_4Y_PAT})\s+{NUMERIC_SLASH_DATE_4Y_PAT}\s+"
    rf"{_MEETING_TYPE_ALT}\s+(\d+)\s{{2,}}(.+)$"
)
_BOULDER_TAIL_RE = re.compile(
    rf"^(.+?)\s{{2,}}(Issuer|Holder)\s+(?:(Yes|No)\s+)?"
    rf"({_BOULDER_VOTE_ALT})\s+({_BOULDER_REC_ALT})\s*$",
    re.IGNORECASE,
)
_BOULDER_ITEM_RE = re.compile(r"^\s*(\d+)\s{2,}(.+)$")


def _fixedwidth_rows(
    lines: list[str], reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse the fixed-width issuer-prefixed layout (Boulder shape)."""
    starts = sum(1 for line in lines if _BOULDER_ISSUER_RE.match(line))
    if starts < 2:
        return []
    rows: list[ProxyVoteRow] = []
    issuer = ""
    cusip: str | None = None
    meeting_date = ""
    desc_parts: list[str] = []

    def flush(tail: re.Match[str]) -> None:
        description = " ".join([*desc_parts, tail.group(1)]).strip()
        if issuer and description:
            rows.append(
                ProxyVoteRow(
                    issuer_name=issuer,
                    meeting_date=meeting_date,
                    vote_description=description,
                    cusip=cusip,
                    how_voted=(tail.group(4),),
                )
            )

    for line in lines:
        start = _BOULDER_ISSUER_RE.match(line)
        if start:
            issuer = start.group(1).strip()
            cusip = start.group(3)
            meeting_date = _canonical_date(start.group(4), reference_year) or ""
            desc_parts = []
            tail = _BOULDER_TAIL_RE.match(start.group(6))
            if tail:
                flush(tail)
            else:
                desc_parts = [start.group(6).strip()]
            continue
        if not issuer:
            continue
        item = _BOULDER_ITEM_RE.match(line)
        if item:
            tail = _BOULDER_TAIL_RE.match(item.group(2))
            if tail:
                desc_parts = []
                flush(tail)
            else:
                desc_parts = [item.group(2).strip()]
            continue
        tail = _BOULDER_TAIL_RE.match(line.strip())
        if tail and desc_parts:
            flush(tail)
            desc_parts = []
        elif line.strip() and not _DASH_LINE_RE.match(line.strip()):
            desc_parts.append(line.strip())
    return rows


_SPLIT_VOTE_ALT = build_alternation(("For", "Against", "Abstain", "Withhold", "None"))
_SPLIT_REC_ALT = build_alternation(("For", "Against", "None"))
_SPLIT_MATTER_RE = re.compile(
    rf"^(.+?)\s{{2,}}(\S+)\s{{2,}}({CUSIP_TOKEN_PATTERN})\s+"
    rf"({NUMERIC_SLASH_DATE_4Y_PAT})\s+(.+?)\s{{2,}}(Issuer|Shareholder)\s*$"
)
_SPLIT_VALUES_RE = re.compile(
    rf"^(Yes|No)\s{{2,}}({_SPLIT_VOTE_ALT})\s{{2,}}"
    rf"({_SPLIT_REC_ALT})\s*$",
    re.IGNORECASE,
)


def _splitvote_rows(
    lines: list[str], reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse the two-part layout: matter lines, then a values line."""
    if not any(_SPLIT_MATTER_RE.match(line) for line in lines):
        return []
    rows: list[ProxyVoteRow] = []
    pending: tuple[str, str, str | None, str] | None = None
    for line in lines:
        matter = _SPLIT_MATTER_RE.match(line)
        if matter:
            pending = (
                matter.group(1).strip(),
                _canonical_date(matter.group(4), reference_year) or "",
                matter.group(3),
                matter.group(5).strip(),
            )
            continue
        values = _SPLIT_VALUES_RE.match(line.strip())
        if values and pending is not None:
            issuer, meeting_date, cusip, description = pending
            rows.append(
                ProxyVoteRow(
                    issuer_name=issuer,
                    meeting_date=meeting_date,
                    vote_description=description,
                    cusip=cusip,
                    how_voted=(values.group(2),),
                )
            )
            pending = None
    return rows


_KAYNE_ROW_RE = re.compile(
    rf"^(.+?)\s{{2,}}(\S{{1,6}})\s+({CUSIP_TOKEN_PATTERN})\s+"
    rf"({NUMERIC_SLASH_DATE_4Y_PAT})\s+(.+?)\s{{2,}}([IS])\s{{2,}}(yes|no)\s{{2,}}"
    rf"(\S+)\s{{2,}}(\S+)\s*$",
    re.IGNORECASE,
)


def _kayne_rows(
    lines: list[str], reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse the issuer-prefixed layout with a symbol column (Kayne)."""
    if sum(1 for line in lines if _KAYNE_ROW_RE.match(line)) < 2:
        return []
    rows: list[ProxyVoteRow] = []
    for idx, line in enumerate(lines):
        match = _KAYNE_ROW_RE.match(line)
        if not match:
            continue
        description = match.group(5).strip()
        ahead = idx + 1
        while ahead < len(lines):
            frag = lines[ahead].strip()
            if (
                not frag
                or len(frag) > 60
                or "  " in frag
                or _KAYNE_ROW_RE.match(lines[ahead])
            ):
                break
            description = f"{description} {frag}"
            ahead += 1
        cast = match.group(8).title() if match.group(7).lower() == "yes" else ""
        rows.append(
            ProxyVoteRow(
                issuer_name=match.group(1).strip(),
                meeting_date=_canonical_date(match.group(4), reference_year) or "",
                vote_description=description,
                cusip=match.group(3),
                how_voted=(cast,) if cast else (),
            )
        )
    return rows

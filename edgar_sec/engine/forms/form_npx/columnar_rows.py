"""Columnar HTML vote table layout for Form N-PX text-era filings."""

from __future__ import annotations

import re

from edgar_sec.domain.forms.families.form_npx.models import ProxyVoteRow
from edgar_sec.engine.forms.common.identity.entities import is_valid_cusip
from edgar_sec.engine.forms.form_npx.block_rows import _LABEL_LINES, _VOTE_TOKENS
from edgar_sec.engine.forms.form_npx.text_dates import _canonical_date
from edgar_sec.engine.tables.numeric_cells import DECIMAL_AMOUNT_RE
from edgar_sec.foundation.text.date_patterns import NUMERIC_DATE_RE
from edgar_sec.foundation.text.dates import parse_date

_PROPOSAL_NO_RE = re.compile(rf"^{DECIMAL_AMOUNT_RE.pattern}$")
_TICKER_CELL_RE = re.compile(r"[A-Z.]{1,5}")


def _columnar_rows(
    lines: list[str], reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse the columnar HTML vote table layout from its cell stream."""
    rows: list[ProxyVoteRow] = []
    idx = 0
    issuer_parts: list[str] = []
    while idx < len(lines):
        line = lines[idx]
        if len(line) == 9 and is_valid_cusip(line) and idx + 2 < len(lines):
            date = _canonical_date(lines[idx + 1], reference_year)
            if date and (
                parse_date(lines[idx + 1], reference_year=reference_year) is not None
                or NUMERIC_DATE_RE.fullmatch(lines[idx + 1].strip()) is not None
            ):
                name_parts = [
                    p
                    for p in issuer_parts
                    if p.upper().replace("\xa0", " ") not in _LABEL_LINES
                ]
                if len(name_parts) >= 2 and _TICKER_CELL_RE.fullmatch(name_parts[-1]):
                    name_parts = name_parts[:-1]
                issuer = " ".join(name_parts)
                cusip = line
                cursor = idx + 3
                while cursor < len(lines):
                    if len(lines[cursor]) == 9 and is_valid_cusip(lines[cursor]):
                        break
                    if _PROPOSAL_NO_RE.match(lines[cursor]) is None:
                        break
                    if cursor + 4 >= len(lines):
                        break
                    vote = lines[cursor + 4]
                    if vote.upper() not in _VOTE_TOKENS:
                        break
                    rows.append(
                        ProxyVoteRow(
                            issuer_name=issuer,
                            meeting_date=date,
                            vote_description=lines[cursor + 1],
                            cusip=cusip,
                            how_voted=(vote,),
                        )
                    )
                    cursor += 6
                idx = cursor
                issuer_parts = []
                continue
        if line.upper().replace("\xa0", " ") in _LABEL_LINES:
            issuer_parts = []
        else:
            issuer_parts.append(line)
        idx += 1
    return rows

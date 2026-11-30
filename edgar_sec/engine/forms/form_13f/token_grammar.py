"""Token grammar for Form 13F text-era holdings tables.

A valid CUSIP token anchors each row, a masked identifier token
anchors beside it; the tail is read by a numeric phase machine.
"""

from __future__ import annotations

import re

from edgar_sec.domain.forms.families.form_13f.models import InfoTableRow
from edgar_sec.domain.forms.families.form_13f.taxonomy import (
    FORM13F_INVESTMENT_DISCRETION_MAP,
)
from edgar_sec.engine.forms.common.identity.entities import (
    is_valid_cusip,
    parse_cusip,
)
from edgar_sec.engine.forms.form_13f.text_values import _masked_cusip
from edgar_sec.engine.forms.form_13f.zone_grammar import _dash_spans
from edgar_sec.foundation.text.date_patterns import (
    STRICT_MONTH_PATTERN,
    YEAR_TOKEN_PATTERN,
)
from edgar_sec.foundation.text.patterns import RE_TABLE_OPEN

_TOKEN_NUMBER = re.compile(r"^-?[\d,]+(?:\.\d+)?$")
_NUMERIC_MASK_RE = re.compile(r"^-?#+$")
_DATE_LINE_RE = re.compile(
    rf"^(?:{STRICT_MONTH_PATTERN})\s+\d{{1,2}},\s+{YEAR_TOKEN_PATTERN}$",
    re.IGNORECASE,
)
_GROUPED_DIGITS_TAIL_RE = re.compile(r"\d+(,\d+)*,?")


def _num_token(token: str) -> int | None:
    """Integer value of a numeric token, rejecting fused digit runs."""
    cleaned = token.replace("$", "").replace(",", "")
    if len(cleaned.replace(".", "").replace("-", "")) > 13:
        return None
    if not _TOKEN_NUMBER.match(token.replace("$", "")):
        return None
    try:
        return int(float(cleaned))
    except ValueError:
        return None


def _token_cusip(tokens: list[str], index: int) -> tuple[str | None, int, int]:
    """CUSIP at a token: (value, span, tier); lower tier wins."""
    token = tokens[index]
    if token == "*":
        return "*", 1, 3
    parsed = parse_cusip(token)
    if parsed is not None and is_valid_cusip(parsed):
        return parsed, 1, 0 if len(parsed) == 9 else 2
    if index + 2 < len(tokens) and len(token) == 6:
        joined = parse_cusip(token + tokens[index + 1] + tokens[index + 2])
        if (
            len(tokens[index + 1]) == 2
            and len(tokens[index + 2]) == 1
            and joined is not None
            and is_valid_cusip(joined)
            and len(joined) == 9
        ):
            return joined, 3, 1
    masked = _masked_cusip(token)
    if masked is not None:
        return masked, 1, 2
    return None, 0, 9


def _token_tail(
    tokens: list[str],
) -> tuple[
    int | None,
    int | None,
    str | None,
    str | None,
    str | None,
    str | None,
    list[int | None],
]:
    """Parse the post-CUSIP tail: value, shares, type, discretion, votes."""
    value = shares = None
    amount_type = put_call = discretion = None
    trailing: list[str] = []
    phase = 0
    index = 0
    while index < len(tokens):
        token = tokens[index]
        number = _num_token(token)
        word = token.strip(",/").upper()
        if phase == 0 and number is not None:
            value = number
            phase = 1
        elif phase == 1 and number is not None:
            shares = number
            phase = 2
        elif word in ("SH", "PRN") and amount_type is None:
            amount_type = word
        elif word in ("PUT", "CALL") and put_call is None:
            put_call = word.capitalize()
        elif (
            discretion is None
            and len(word) > 1
            and word in FORM13F_INVESTMENT_DISCRETION_MAP
        ):
            discretion = word
        elif (
            word == "NO"
            and index + 1 < len(tokens)
            and tokens[index + 1].upper().startswith("DISC")
        ):
            discretion = "NO DISC"
            index += 1
        elif number is not None:
            trailing.append(token)
        index += 1
    managers = None
    votes: list[int | None] = []
    numeric_trailing = [_num_token(token) for token in trailing]
    if len(trailing) >= 4 or (trailing and "," in trailing[0]):
        taken: list[str] = []
        rest = list(trailing)
        while rest and _GROUPED_DIGITS_TAIL_RE.fullmatch(rest[0]):
            taken.append(rest.pop(0))
            if not taken[-1].endswith(","):
                break
        managers = "".join(taken) or None
        votes = [_num_token(token) for token in rest[:3]]
    else:
        votes = numeric_trailing[:3]
    return value, shares, amount_type, put_call, discretion, managers, votes


def _token_row(
    tokens: list[str], cusip_index: int, cusip: str, span: int, name_lead: list[str]
) -> InfoTableRow | None:
    if _masked_cusip(cusip) is not None and any(
        _NUMERIC_MASK_RE.match(token) for token in tokens[cusip_index + span :]
    ):
        # The row's numeric fields are masked as well: the tail's
        # first numbers would be later columns, not value/shares.
        return None
    tail = _token_tail(tokens[cusip_index + span :])
    value, shares, amount_type, put_call, discretion, managers, votes = tail
    if value is None or shares is None:
        return None
    if cusip == "*" and amount_type is None:
        return None
    pre = tokens[:cusip_index]
    title = pre[-1] if pre else ""
    name = " ".join(pre[:-1])
    if name_lead:
        name = (" ".join(name_lead) + " " + name).strip()
    if not name:
        return None
    if title.upper() in ("TOTAL", "TOTALS") or name.upper() in (
        "TOTAL",
        "TOTALS",
        "REPORT TOTALS",
    ):
        return None
    return InfoTableRow(
        name_of_issuer=name,
        title_of_class=title,
        cusip=cusip,
        value=value,
        shares_or_principal=shares,
        amount_type=amount_type,
        investment_discretion=discretion,
        voting_sole=votes[0] if len(votes) > 0 else None,
        voting_shared=votes[1] if len(votes) > 1 else None,
        voting_none=votes[2] if len(votes) > 2 else None,
        put_call=put_call,
        other_managers=managers,
    )


def _parse_holdings_token(lines: list[str]) -> list[tuple[InfoTableRow, int, str]]:
    """Token-anchored candidate: a valid CUSIP token anchors each row."""
    found: list[tuple[InfoTableRow, int, str]] = []
    anchored = False
    segment = 0
    name_lead: list[str] = []
    prev_row: InfoTableRow | None = None
    index = 0
    while index < len(lines):
        line = lines[index]
        upper = line.upper()
        if RE_TABLE_OPEN.search(line):
            segment += 1
        if not anchored:
            if (
                "NAME OF ISSUER" in upper
                or "COLUMN 1" in upper
                or "SECURITY" in upper
                and "CUSIP" in upper
                or RE_TABLE_OPEN.search(line)
                or "<S>" in line
                or _dash_spans(line) is not None
            ):
                anchored = True
            index += 1
            continue
        tokens = line.split()
        candidates: list[tuple[int, int, str, int]] = []
        for position, token in enumerate(tokens):
            cusip, span, tier = _token_cusip(tokens, position)
            if cusip is not None:
                candidates.append((tier, position, cusip, span))
        candidates.sort()
        row = None
        used_next = False
        for _tier, position, cusip, span in candidates:
            attempt = tokens
            if sum(
                1
                for token in tokens[position + span :]
                if _num_token(token) is not None
            ) < 2 and index + 1 < len(lines):
                attempt = tokens + lines[index + 1].split()
                used_next = True
            row = _token_row(attempt, position, cusip, span, name_lead)
            if row is not None:
                break
            used_next = False
        if row is not None:
            found.append((row, segment, "row"))
            prev_row = row
            name_lead = []
            index += 2 if used_next else 1
            continue
        stripped = line.strip()
        tail = _token_tail(tokens)
        if (
            prev_row is not None
            and tail[0] is not None
            and tail[1] is not None
            and not candidates
            and (tail[4] is not None or any(token.upper() == "X" for token in tokens))
        ):
            value, shares, _type, put_call, discretion, managers, votes = tail
            row = InfoTableRow(
                name_of_issuer=prev_row.name_of_issuer,
                title_of_class=prev_row.title_of_class,
                cusip=prev_row.cusip,
                value=value,
                shares_or_principal=shares,
                amount_type=prev_row.amount_type,
                investment_discretion=discretion,
                voting_sole=votes[0] if len(votes) > 0 else None,
                voting_shared=votes[1] if len(votes) > 1 else None,
                voting_none=votes[2] if len(votes) > 2 else None,
                put_call=put_call,
                other_managers=managers,
            )
            found.append((row, segment, "cont"))
            prev_row = row
            index += 1
            continue
        if (
            stripped
            and "----" not in line
            and "====" not in line
            and "<" not in line
            and "CUSIP" not in upper
            and "VOTING" not in upper
            and "COLUMN" not in upper
            and "NAME OF ISSUER" not in upper
            and "INFORMATION TABLE" not in upper
            and not _DATE_LINE_RE.match(stripped)
            and not upper.startswith("<PAGE")
            and not upper.startswith("</")
        ):
            name_lead.append(stripped)
            name_lead = name_lead[-3:]
        index += 1
    return found

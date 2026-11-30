"""Zone grammars for Form 13F text-era holdings tables.

Dash-rule and SGML-marker column spans, the vertical bare-CUSIP
layout, and the marker-armed segment candidate.
"""

from __future__ import annotations

from dataclasses import replace
import re

from edgar_sec.domain.forms.families.form_13f.models import InfoTableRow
from edgar_sec.engine.forms.common.identity.entities import (
    cusip_check_digit,
    is_valid_cusip,
    parse_cusip,
)
from edgar_sec.engine.forms.form_13f.text_values import (
    _DISCRETION_TOKENS,
    _DISCRETION_WORDS,
    _MISALIGNED_DISCRETION,
    _NUMBER,
    _VALUE_SCALE,
    _clean,
    _masked_cusip,
    _to_int,
)

_DASH_RUN = re.compile(r"-{2,}")
_MARKER_TOKEN_RE = re.compile(r"<[SC]>|(?<=\s)[SC]>|^[SC]>")
_DIGITS_COMMA_RE = re.compile(r"[\d,]+")
_GROUPED_DIGITS_RE = re.compile(r"\d+(,\d+)*")


def _dash_spans(line: str) -> list[tuple[int, int]] | None:
    spans = [(m.start(), m.end()) for m in _DASH_RUN.finditer(line)]
    if len(spans) < 8:
        return None
    return spans


def _marker_spans(line: str) -> list[tuple[int, int]] | None:
    """Column spans from an SGML <S>/<C> marker line, when present."""
    spans = [(m.start(), m.end()) for m in _MARKER_TOKEN_RE.finditer(line)]
    if len(spans) < 5:
        return None
    return spans


def _zone(line: str, spans: list[tuple[int, int]], index: int) -> str:
    start = spans[index][0]
    if index + 1 < len(spans):
        end = spans[index + 1][0]
    else:
        end = spans[index][1] + 14
    return line[start:end] if len(line) > start else ""


def _zone_tail(
    line: str, spans: list[tuple[int, int]]
) -> tuple[int | None, int | None, int | None]:
    return (
        _to_int(_zone(line, spans, len(spans) - 3).strip()),
        _to_int(_zone(line, spans, len(spans) - 2).strip()),
        _to_int(_zone(line, spans, len(spans) - 1).strip()),
    )


def _repair_discretion(
    discretion: str | None, managers: str | None
) -> tuple[str | None, str | None, bool]:
    """Rejoin a discretion word split across the managers boundary."""
    if not discretion or not managers:
        return discretion, managers, False
    word = discretion.strip().upper()
    if len(word) < 3 or word in _DISCRETION_WORDS:
        return discretion, managers, False
    lead = managers.lstrip()
    if not lead or not lead[0].isalpha():
        return discretion, managers, False
    for target in _DISCRETION_WORDS:
        if target.startswith(word) and target[len(word)] == lead[0].upper():
            return target, lead[1:].strip() or None, True
    return discretion, managers, False


def _vote_continuation(
    line: str, spans: list[tuple[int, int]]
) -> tuple[int | None, int | None, int | None] | None:
    """Votes of a voting-split continuation line, when the shape is exact."""
    if len(spans) < 11 or _zone(line, spans, 2).strip():
        return None
    if _to_int(_zone(line, spans, 3).strip()) != 0:
        return None
    if _to_int(_zone(line, spans, 4).strip()) != 0:
        return None
    if _zone(line, spans, 7).strip().upper() not in _DISCRETION_WORDS:
        return None
    votes = _zone_tail(line, spans)
    if not any(vote for vote in votes):
        return None
    return votes


def _repair_votes(
    line: str,
    spans: list[tuple[int, int]],
    votes: tuple[int | None, int | None, int | None],
) -> tuple[int | None, int | None, int | None]:
    """Rejoin a voting number split across the tail-zone boundary."""
    sole, shared, none = votes
    if sole is None:
        return votes
    first_zone = _zone(line, spans, len(spans) - 3)
    run = _DIGITS_COMMA_RE.match(_zone(line, spans, len(spans) - 2))
    if first_zone and first_zone[-1].isdigit() and run:
        digits = run.group(0).replace(",", "")
        if digits:
            sole = int(f"{sole}{digits}")
    return sole, shared, none


def _parse_table_row(
    line: str,
    spans: list[tuple[int, int]],
    scale: int = _VALUE_SCALE,
    layout: str = "standard",
    allow_negative: bool = False,
) -> InfoTableRow | None:
    cusip_text = _zone(line, spans, 2).strip()
    cusip = parse_cusip(cusip_text) if cusip_text else None
    if cusip_text.isdigit() and len(cusip_text) in (7, 8):
        padded = cusip_text.zfill(9)
        if cusip_check_digit(padded[:8]) == int(padded[8]):
            cusip = padded
    if cusip is None or not is_valid_cusip(cusip):
        masked = _masked_cusip(cusip_text)
        if masked is None:
            return None
        cusip = masked
    value = _to_int(_zone(line, spans, 3).strip())
    compact = cusip_text.replace(" ", "").replace("-", "")
    value_zone = _zone(line, spans, 3)
    if (
        len(compact) == 10
        and compact[9].isdigit()
        and cusip == compact[:9].upper()
        and value_zone[:1] in "0123456789,"
    ):
        value = int(compact[9] + str(value)) if value is not None else int(compact[9])
    shares = None
    amount_type = None
    put_call = None
    discretion = None
    other_managers = None
    voting_sole = voting_shared = voting_none = None
    if len(spans) < 8:
        for zone_index in range(4, min(len(spans), 7)):
            for token in _zone(line, spans, zone_index).split():
                upper = token.upper()
                if shares is None and _NUMBER.match(token):
                    shares = _to_int(token)
                elif upper in ("SH", "PRN"):
                    amount_type = upper
                elif upper in ("PUT", "CALL"):
                    put_call = upper.capitalize()
                elif discretion is None and upper in _DISCRETION_WORDS:
                    discretion = upper
    elif len(spans) >= 11 and layout == "x":
        for token in _zone(line, spans, 4).split():
            upper = token.upper()
            if shares is None and _NUMBER.match(token):
                shares = _to_int(token)
            elif upper in ("SH", "PRN"):
                amount_type = upper
            elif upper in ("PUT", "CALL"):
                put_call = upper.capitalize()
        marks = [_zone(line, spans, i).strip().upper() for i in (5, 6, 7)]
        if marks[0] == "X":
            discretion = "SOLE"
        elif marks[1] == "X":
            discretion = "DFND"
        elif marks[2] == "X":
            discretion = "OTR"
        if len(spans) >= 12:
            other_managers = _clean(_zone(line, spans, 8)) or None
        voting_sole, voting_shared, voting_none = _zone_tail(line, spans)
    elif len(spans) >= 11 and layout == "item":
        shares = _to_int(_zone(line, spans, 4).strip())
        type_token = _zone(line, spans, 5).strip().upper()
        if type_token in ("SH", "PRN"):
            amount_type = type_token
        discretion = _clean(_zone(line, spans, 6)) or None
        other_managers = _clean(_zone(line, spans, 7)) or None
        discretion, other_managers, repaired = _repair_discretion(
            discretion, other_managers
        )
        voting_sole, voting_shared, voting_none = _zone_tail(line, spans)
        if repaired:
            voting_sole, voting_shared, voting_none = _repair_votes(
                line, spans, (voting_sole, voting_shared, voting_none)
            )
    elif len(spans) >= 11 and layout == "amount":
        shares = _to_int(_zone(line, spans, 4).strip())
        for index, code in ((5, "SOLE"), (6, "DFND"), (7, "OTR")):
            if _zone(line, spans, index).strip():
                discretion = code
                break
        if len(spans) >= 12:
            other_managers = _clean(_zone(line, spans, 8)) or None
        voting_sole, voting_shared, voting_none = _zone_tail(line, spans)
    elif len(spans) >= 11:
        # Fine-grained rule: every sub-column has its own dash run; the
        # other-managers run (index 8) exists only in the 12-run form.
        shares = _to_int(_zone(line, spans, 4).strip())
        type_token = _zone(line, spans, 5).strip().upper()
        if type_token in ("SH", "PRN"):
            amount_type = type_token
        put_token = _zone(line, spans, 6).strip().upper()
        if put_token in ("PUT", "CALL"):
            put_call = put_token.capitalize()
        discretion = _clean(_zone(line, spans, 7)) or None
        other_managers = (
            _clean(_zone(line, spans, 8)) or None if len(spans) >= 12 else None
        )
        discretion, other_managers, repaired = _repair_discretion(
            discretion, other_managers
        )
        voting_sole, voting_shared, voting_none = _zone_tail(line, spans)
        if repaired:
            voting_sole, voting_shared, voting_none = _repair_votes(
                line, spans, (voting_sole, voting_shared, voting_none)
            )
    else:
        for token in _zone(line, spans, 4).split():
            upper = token.upper()
            if shares is None and _NUMBER.match(token):
                shares = _to_int(token)
            elif upper in ("SH", "PRN"):
                amount_type = upper
            elif upper in ("PUT", "CALL"):
                put_call = upper.capitalize()
        votes = [
            _to_int(token)
            for token in _zone(line, spans, 7).split()
            if _NUMBER.match(token)
        ]
        discretion = _clean(_zone(line, spans, 5)) or None
        other_managers = _clean(_zone(line, spans, 6)) or None
        voting_sole = votes[0] if len(votes) > 0 else None
        voting_shared = votes[1] if len(votes) > 1 else None
        voting_none = votes[2] if len(votes) > 2 else None
    if discretion is not None and discretion.upper() in _MISALIGNED_DISCRETION:
        return None
    if value is not None and value < 0 and not allow_negative:
        return None
    name_text = _clean(_zone(line, spans, 0))
    title_text = _clean(_zone(line, spans, 1))
    if title_text.upper() in ("TOTAL", "TOTALS") or name_text.upper() in (
        "TOTAL",
        "TOTALS",
        "REPORT TOTALS",
    ):
        return None
    return InfoTableRow(
        name_of_issuer=name_text,
        title_of_class=title_text,
        cusip=cusip,
        value=value * scale if value is not None else None,
        shares_or_principal=shares,
        amount_type=amount_type,
        investment_discretion=discretion,
        voting_sole=voting_sole,
        voting_shared=voting_shared,
        voting_none=voting_none,
        put_call=put_call,
        other_managers=other_managers,
    )


def _parse_holdings(
    lines: list[str], scale: int = _VALUE_SCALE
) -> tuple[InfoTableRow, ...]:
    rows: list[InfoTableRow] = []
    spans = None
    for line in lines:
        refreshed = _dash_spans(line)
        if refreshed is not None:
            spans = refreshed
            continue
        if spans is None:
            continue
        row = _parse_table_row(line, spans, scale=scale)
        if row is not None:
            rows.append(row)
            continue
        if rows:
            cont = _vote_continuation(line, spans)
            prev = rows[-1]
            if (
                cont is not None
                and prev.shares_or_principal is not None
                and sum(
                    vote or 0
                    for vote in (prev.voting_sole, prev.voting_shared, prev.voting_none)
                )
                + sum(vote or 0 for vote in cont)
                == prev.shares_or_principal
            ):
                rows[-1] = replace(
                    prev,
                    voting_sole=(prev.voting_sole or 0) + (cont[0] or 0),
                    voting_shared=(prev.voting_shared or 0) + (cont[1] or 0),
                    voting_none=(prev.voting_none or 0) + (cont[2] or 0),
                )
    if not rows:
        return _parse_holdings_vertical(lines, scale=scale)
    return tuple(rows)


def _vertical_row(
    lines: list[str], cusip_index: int, scale: int = _VALUE_SCALE
) -> InfoTableRow | None:
    """Assemble one row around a bare-CUSIP line in a vertical table."""
    cusip = parse_cusip(lines[cusip_index].strip())
    if cusip is None or not is_valid_cusip(cusip):
        masked = _masked_cusip(lines[cusip_index])
        if masked is None:
            return None
        cusip = masked
    above: list[str] = []
    cursor = cusip_index - 1
    while cursor >= 0 and len(above) < 2:
        candidate = lines[cursor].strip()
        cursor -= 1
        if candidate:
            above.append(candidate)
    if len(above) < 2:
        return None
    title_of_class, name_of_issuer = above[0], above[1]
    numbers: list[int | None] = []
    amount_type = None
    put_call = None
    discretion = None
    cursor = cusip_index + 1
    while cursor < len(lines) and len(numbers) < 5:
        token = lines[cursor].strip()
        cursor += 1
        if not token:
            continue
        upper = token.upper()
        if _NUMBER.match(token):
            numbers.append(_to_int(token))
        elif upper in ("SH", "PRN"):
            amount_type = upper
        elif upper in ("PUT", "CALL"):
            put_call = upper.capitalize()
        elif upper in _DISCRETION_TOKENS or upper in ("S", "D", "O"):
            discretion = upper
        else:
            break
    if len(numbers) < 2:
        return None
    votes = numbers[2:]
    return InfoTableRow(
        name_of_issuer=_clean(name_of_issuer),
        title_of_class=_clean(title_of_class),
        cusip=cusip,
        value=numbers[0] * scale if numbers[0] is not None else None,
        shares_or_principal=numbers[1],
        amount_type=amount_type,
        investment_discretion=discretion,
        voting_sole=votes[0] if len(votes) > 0 else None,
        voting_shared=votes[1] if len(votes) > 1 else None,
        voting_none=votes[2] if len(votes) > 2 else None,
        put_call=put_call,
    )


def _parse_holdings_vertical(
    lines: list[str], scale: int = _VALUE_SCALE
) -> tuple[InfoTableRow, ...]:
    rows: list[InfoTableRow] = []
    for index, line in enumerate(lines):
        token = line.strip()
        if len(token) != 9:
            continue
        row = _vertical_row(lines, index, scale=scale)
        if row is not None:
            rows.append(row)
    return tuple(rows)


def _segment_layout(seg_lines: list[str], spans: list[tuple[int, int]]) -> str:
    """Detect X-mark, amount, and ITEM discretion sub-column layouts."""
    if len(spans) < 11:
        return "standard"
    x_cells = num_cells = word_cells = 0
    disc6 = mgr7 = word7 = 0
    for line in seg_lines[:400]:
        cusip_text = _zone(line, spans, 2).strip()
        if not cusip_text or parse_cusip(cusip_text) is None:
            continue
        for index in (5, 6, 7):
            cell = _zone(line, spans, index).strip().upper()
            if not cell:
                continue
            if cell == "X":
                x_cells += 1
            elif _NUMBER.match(cell):
                num_cells += 1
            elif cell in _DISCRETION_WORDS:
                word_cells += 1
        cell6 = _zone(line, spans, 6).strip().upper()
        cell7 = _zone(line, spans, 7).strip()
        if cell6 in _DISCRETION_WORDS:
            disc6 += 1
        if _GROUPED_DIGITS_RE.fullmatch(cell7):
            mgr7 += 1
        elif cell7.upper() in _DISCRETION_WORDS:
            word7 += 1
        if x_cells + num_cells + word_cells >= 12 and disc6 + mgr7 >= 6:
            break
    if x_cells and not num_cells and not word_cells:
        return "x"
    if num_cells >= 3 and not word_cells:
        return "amount"
    if disc6 >= 3 and mgr7 >= 3 and not word7:
        return "item"
    return "standard"


def _parse_holdings_marker(
    lines: list[str], std: bool = False
) -> list[tuple[InfoTableRow, int, str]]:
    """Zone-parse candidate armed by SGML marker lines, not dash rules."""
    if std:
        found_std: list[tuple[InfoTableRow, int, str]] = []
        std_spans: list[tuple[int, int]] | None = None
        for line in lines:
            refreshed = _marker_spans(line)
            if refreshed is not None and len(refreshed) >= 8:
                std_spans = refreshed
                continue
            if std_spans is not None:
                row = _parse_table_row(line, std_spans, scale=1, allow_negative=True)
                if row is not None:
                    found_std.append((row, 0, "row"))
        return found_std
    segments: list[tuple[list[tuple[int, int]], list[str]]] = []
    spans: list[tuple[int, int]] | None = None
    buffer: list[str] = []
    for line in lines:
        refreshed = _marker_spans(line)
        if refreshed is not None:
            if spans is not None and buffer:
                segments.append((spans, buffer))
            spans, buffer = refreshed, []
            continue
        if spans is not None:
            buffer.append(line)
    if spans is not None and buffer:
        segments.append((spans, buffer))
    found: list[tuple[InfoTableRow, int, str]] = []
    for segment, (seg_spans, seg_lines) in enumerate(segments):
        layout = _segment_layout(seg_lines, seg_spans)
        for line in seg_lines:
            row = _parse_table_row(
                line, seg_spans, scale=1, layout=layout, allow_negative=True
            )
            if row is not None:
                found.append((row, segment, "row"))
                continue
            if layout != "standard" or not found or found[-1][1] != segment:
                continue
            cont = _vote_continuation(line, seg_spans)
            prev = found[-1][0]
            if (
                cont is not None
                and prev.shares_or_principal is not None
                and sum(
                    vote or 0
                    for vote in (prev.voting_sole, prev.voting_shared, prev.voting_none)
                )
                + sum(vote or 0 for vote in cont)
                == prev.shares_or_principal
            ):
                found[-1] = (
                    replace(
                        prev,
                        voting_sole=(prev.voting_sole or 0) + (cont[0] or 0),
                        voting_shared=(prev.voting_shared or 0) + (cont[1] or 0),
                        voting_none=(prev.voting_none or 0) + (cont[2] or 0),
                    ),
                    segment,
                    "row",
                )
    return found

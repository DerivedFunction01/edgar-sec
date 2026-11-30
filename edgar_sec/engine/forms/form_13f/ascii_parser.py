"""Parser for Form 13F plain-text filings of the text era.

The text era carries cover page, summary page, and the information
table in one body; holdings are recovered by competing column
grammars and stated totals arbitrate scale and grammar choice.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
import re

from edgar_sec.domain.forms.families.form_13f.models import (
    Form13FDocument,
    InfoTableRow,
)
from edgar_sec.domain.forms.families.form_13f.taxonomy import (
    FORM13F_INVESTMENT_DISCRETION_MAP,
)
from edgar_sec.engine.forms.form_13f.cover import _filing_text, _parse_cover
from edgar_sec.engine.forms.form_13f.text_values import _DISCRETION_WORDS
from edgar_sec.engine.forms.form_13f.token_grammar import (
    _parse_holdings_token,
    _token_cusip,
)
from edgar_sec.engine.forms.form_13f.zone_grammar import (
    _parse_holdings,
    _parse_holdings_marker,
)
from edgar_sec.foundation.regex.builder import build_alternation

_BLEED_ALT = build_alternation(("SOLE", "DEFINED", "SHARED", "OTHER", "DFND", "OTR"))
_BLEED_RE = re.compile(rf"^({_BLEED_ALT})\s+([\d][\d,\s]*)$", re.IGNORECASE)
_SCALE_ASSIGNMENTS = ((1000, 1000), (1, 1000), (1000, 1), (1, 1))


def _normalize_row(row: InfoTableRow) -> InfoTableRow:
    """Map printed discretion text onto the taxonomy's code set."""
    discretion = row.investment_discretion
    if discretion is None:
        return row
    text = discretion.strip()
    managers = row.other_managers
    bleed = _BLEED_RE.match(text)
    if bleed is not None:
        code = FORM13F_INVESTMENT_DISCRETION_MAP[bleed.group(1).upper()]
        if managers is None:
            managers = bleed.group(2).replace(" ", "")
        return replace(row, investment_discretion=code, other_managers=managers)
    upper = text.upper().rstrip("/")
    if upper in FORM13F_INVESTMENT_DISCRETION_MAP:
        code = FORM13F_INVESTMENT_DISCRETION_MAP[upper]
    elif upper in ("NO DISC", "NODISC", "X", ""):
        code = None
    else:
        return row
    if code == discretion and managers is row.other_managers:
        return row
    return replace(row, investment_discretion=code, other_managers=managers)


def _invalid_count(rows: tuple[InfoTableRow, ...]) -> int:
    bad = 0
    for row in rows:
        if row.investment_discretion not in (None, "SOLE", "DFND", "OTR"):
            bad += 1
        elif (
            row.other_managers is not None
            and row.other_managers.strip().upper() in _DISCRETION_WORDS
        ):
            bad += 1
        elif row.value is None:
            bad += 1
        elif (
            row.amount_type != "PRN"
            and row.shares_or_principal is not None
            and any(
                vote is not None and vote > row.shares_or_principal
                for vote in (row.voting_sole, row.voting_shared, row.voting_none)
            )
        ):
            bad += 1
    return bad


def _value_fit(
    rows: tuple[InfoTableRow, ...],
    stated_raw: int | None,
    row_scale: int | None = None,
) -> tuple[bool, float, tuple[int, int]]:
    """Best (row, total) scale assignment against the stated total."""
    if stated_raw is None:
        return True, 0.0, (1000, 1000)
    total_raw = sum(row.value for row in rows if row.value is not None)
    best: tuple[tuple[bool, float], tuple[int, int]] | None = None
    for assignment in _SCALE_ASSIGNMENTS:
        if row_scale is not None and assignment[0] != row_scale:
            continue
        row_scale, total_scale = assignment
        lhs = total_raw * row_scale
        rhs = stated_raw * total_scale
        diff = abs(lhs - rhs)
        err = diff / rhs if rhs else (0.0 if diff == 0 else 1.0)
        consistent = diff <= 1000 or (rhs > 0 and diff <= 0.001 * rhs)
        key = (not consistent, err)
        if best is None or key < best[0]:
            best = (key, assignment)
    assert best is not None
    (not_consistent, err), assignment = best
    return not not_consistent, err, assignment


def _dedupe_variant(
    rows: tuple[InfoTableRow, ...], declared: int | None
) -> tuple[InfoTableRow, ...] | None:
    """Collapse a twice-printed table to its multiset union."""
    if declared is None or len(rows) <= declared:
        return None
    total = len(rows)
    for half in (total // 2, total // 2 - 1, total // 2 + 1):
        if half <= 0 or 2 * half > total + 1:
            continue
        first = Counter(rows[:half])
        second = Counter(rows[half : 2 * half])
        shared = sum((first & second).values())
        if shared < 0.9 * min(half, len(rows[half : 2 * half])):
            continue
        union = list((first | second).elements())
        candidate = tuple(union) + rows[2 * half :]
        if len(candidate) == declared:
            return candidate
    return None


def _segment_drop_variant(
    tagged: list[tuple[InfoTableRow, int, str]], declared: int | None
) -> tuple[InfoTableRow, ...] | None:
    """Drop one whole table segment when that lands on the declared count."""
    if declared is None or len(tagged) <= declared:
        return None
    counts = Counter(segment for _row, segment, _kind in tagged)
    for segment, count in counts.items():
        if len(tagged) - count == declared:
            return tuple(row for row, seg, _kind in tagged if seg != segment)
    return None


_THOUSANDS_RE = re.compile(
    r"\(\s*x\s*\$?\s*1,?000\s*\)|\bx\s*\$?\s*1,?000\b", re.IGNORECASE
)


def _header_thousands(lines: list[str]) -> bool:
    """Whether the table header declares its values in thousands."""
    return any(_THOUSANDS_RE.search(line) for line in lines[:400])


def parse_form_13f_text(raw_bytes: bytes) -> Form13FDocument:
    """Parse a pre-2013 Form 13F text filing into the domain model."""
    text, submission_type = _filing_text(raw_bytes)
    cover = _parse_cover(text)
    lines = text.splitlines()
    declared = cover.entry_total
    stated_raw = cover.value_total
    row_hint = 1000 if _header_thousands(lines) else None
    base = tuple(_normalize_row(row) for row in _parse_holdings(lines, scale=1))
    base_consistent, base_err, base_assignment = _value_fit(base, stated_raw, row_hint)
    base_count_err = abs(len(base) - declared) if declared is not None else 0
    base_invalid = _invalid_count(base)
    base_badness = (
        min(base_err, 1.0)
        + (base_count_err / declared if declared else 0.0)
        + base_invalid / max(1, len(base))
    )
    base_clean = (
        base_consistent
        and base_assignment == (1000, 1000)
        and base_count_err == 0
        and base_invalid == 0
        and (len(base) > 0 or declared == 0)
    )
    holdings = base
    row_scale, total_scale = 1000, 1000
    if not base_clean:
        candidates: list[tuple[InfoTableRow, ...]] = [base]
        marker_std = _parse_holdings_marker(lines, std=True)
        marker = _parse_holdings_marker(lines)
        token = _parse_holdings_token(lines)
        for tagged in (marker_std, marker, token):
            plain = tuple(row for row, _segment, _kind in tagged)
            candidates.append(tuple(_normalize_row(row) for row in plain))
            dropped = _segment_drop_variant(tagged, declared)
            if dropped is not None:
                candidates.append(tuple(_normalize_row(row) for row in dropped))
        token_main = tuple(
            _normalize_row(row) for row, _segment, kind in token if kind == "row"
        )
        if 0 < len(token_main) < len(token):
            candidates.append(token_main)
        for candidate in list(candidates):
            deduped = _dedupe_variant(candidate, declared)
            if deduped is not None:
                candidates.append(deduped)
        corner = declared is None and stated_raw is None
        best_score: tuple[bool, int, float, float, int, int] | None = None
        best_index = 0
        best_assignment = (1000, 1000)
        for order, candidate in enumerate(candidates):
            consistent, err, assignment = _value_fit(candidate, stated_raw, row_hint)
            count_err = abs(len(candidate) - declared) if declared is not None else 0
            invalid_rate = _invalid_count(candidate) / max(1, len(candidate))
            if corner:
                score = (
                    not consistent,
                    0 if len(candidate) > 0 else 1,
                    invalid_rate,
                    err,
                    count_err,
                    order,
                )
            else:
                badness = (
                    min(err, 1.0)
                    + (count_err / declared if declared else 0.0)
                    + invalid_rate
                )
                score = (
                    not consistent,
                    badness,
                    invalid_rate,
                    count_err,
                    order,
                )
            if best_score is None or score < best_score:
                best_score = score
                best_index = order
                best_assignment = assignment
        if best_index == 0 and base_consistent:
            row_scale, total_scale = best_assignment
        if best_index != 0:
            winner = candidates[best_index]
            winner_consistent, winner_err, _wa = _value_fit(
                winner, stated_raw, row_hint
            )
            winner_count_err = (
                abs(len(winner) - declared) if declared is not None else 0
            )
            winner_rate = _invalid_count(winner) / max(1, len(winner))
            winner_badness = (
                min(winner_err, 1.0)
                + (winner_count_err / declared if declared else 0.0)
                + winner_rate
            )
            displaces = winner_consistent or winner_badness < base_badness
            if not displaces and len(base) == 0 and winner_rate < 0.10:
                if not corner:
                    displaces = True
                else:
                    anchors = 0
                    for line in lines:
                        tokens = line.split()
                        if any(
                            _token_cusip(tokens, position)[0] is not None
                            for position in range(len(tokens))
                        ):
                            anchors += 1
                    displaces = len(winner) >= 0.5 * max(1, anchors)
            if displaces:
                holdings = winner
                row_scale, total_scale = best_assignment
    holdings = tuple(
        replace(row, value=row.value * row_scale) if row.value is not None else row
        for row in holdings
    )
    return Form13FDocument(
        submission_type=submission_type,
        manager_name=cover.manager_name,
        holdings=holdings,
        period_of_report=cover.period,
        report_calendar_or_quarter=cover.period,
        is_amendment=cover.is_amendment,
        amendment_number=cover.amendment_number,
        amendment_type=cover.amendment_type,
        report_type=cover.report_type,
        form13f_file_number=cover.file_number,
        manager_address=cover.address,
        other_included_managers_count=cover.managers_count,
        table_entry_total=cover.entry_total,
        table_value_total=(
            stated_raw * total_scale if stated_raw is not None else None
        ),
    )


__all__ = ["parse_form_13f_text"]

"""Cover value cleanup helpers for reporting person matrices."""

from __future__ import annotations

from edgar_sec.engine.forms.common.identity.entities import (
    is_boilerplate_entity_name,
    is_street_address_value,
    is_valid_entity_name,
)

NUMBER_LABEL_WORDS = frozenset(
    {
        "aggregate",
        "amount",
        "beneficially",
        "by",
        "class",
        "number",
        "of",
        "owned",
        "percent",
        "represented",
        "row",
        "shares",
    }
)

COVER_ROW_ANCHORS = (
    "AGGREGATE AMOUNT BENEFICIALLY OWNED",
    "PERCENT OF CLASS REPRESENTED",
    "CITIZENSHIP OR PLACE OF ORGANIZATION",
    "SOLE VOTING POWER",
    "SEC USE ONLY",
)
COVER_NAME_REJECTS = (
    "CUSIP",
    "REPORTING PERSON",
    "OF ABOVE",
    "SEC USE ONLY",
    "CHECK THE APPROPRIATE BOX",
    "NAME OF REPORTING PERSON",
)


def is_prose_number(val: str) -> bool:
    """Whether a long cover value is prose whose first number is incidental."""
    words = val.split()
    if len(words) <= 6:
        return False
    for index, word in enumerate(words):
        if any(char.isdigit() for char in word):
            if index <= 3:
                return False
            preceding = {w.strip(".,:;()").lower() for w in words[:index]}
            return not preceding <= NUMBER_LABEL_WORDS
    return True


def cover_name_before(text: str, pos: int) -> tuple[str, int] | None:
    """Last plausible entity line before ``pos`` on a label-less cover."""
    offset = 0
    lines: list[tuple[str, int]] = []
    for line in text[:pos].splitlines(keepends=True):
        lines.append((line.strip(), offset))
        offset += len(line)
    for candidate, start in reversed(lines):
        if not candidate:
            continue
        upper = candidate.upper()
        if (
            len(candidate) < 3
            or any(term in upper for term in COVER_NAME_REJECTS)
            or not is_valid_entity_name(candidate)
            or is_boilerplate_entity_name(candidate)
            or is_street_address_value(candidate)
        ):
            return None
        return candidate, start
    return None


__all__ = [
    "COVER_NAME_REJECTS",
    "COVER_ROW_ANCHORS",
    "NUMBER_LABEL_WORDS",
    "cover_name_before",
    "is_prose_number",
]

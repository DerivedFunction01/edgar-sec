"""Per-person distribution of narrative ownership fields."""

from __future__ import annotations

from dataclasses import replace

from edgar_sec.domain.forms.families.beneficial_ownership.models import (
    CoverItemEvidence,
    EvidenceState,
    NarrativeField,
    ReportingPersonCover,
)
from edgar_sec.engine.forms.common.values.numbers import normalize_schema_number
from .vocabulary import (
    REPORTING_PERSON_SLOT_NUMBERS_13D,
    REPORTING_PERSON_SLOT_NUMBERS_13G,
)


def distribute_item_ownership(
    reporting_persons: tuple[ReportingPersonCover, ...],
    ownership_map: dict[str, NarrativeField],
    family: str,
) -> tuple[ReportingPersonCover, ...]:
    """Fill blank person ownership slots from per-person narrative lines."""
    slot_map = (
        dict(REPORTING_PERSON_SLOT_NUMBERS_13G)
        if family == "13G"
        else dict(REPORTING_PERSON_SLOT_NUMBERS_13D)
    )
    updated = list(reporting_persons)
    for tag in ("aggregateAmountOwned", "percentOfClass"):
        field = ownership_map.get(tag)
        if field is None or not field.source_text:
            continue
        source = field.source_text
        lowered = source.lower()
        names: list[str] = []
        positions: list[int | None] = []
        for person in updated:
            name_item = person.first_item("reportingPersonName")
            name = name_item.value if name_item and name_item.value else ""
            names.append(name)
            found = lowered.find(name.lower()) if name else -1
            positions.append(found if found >= 0 else None)
        if sum(position is not None for position in positions) < 2:
            continue
        for idx, person in enumerate(updated):
            position = positions[idx]
            if position is None:
                continue
            existing = person.first_item(tag)
            if existing is not None and existing.value and existing.value.strip():
                continue
            segment_start = position + len(names[idx])
            later = [
                other for other in positions if other is not None and other > position
            ]
            segment_end = min(later) if later else len(source)
            segment = source[segment_start : min(segment_end, segment_start + 200)]
            is_int = tag != "percentOfClass"
            value = normalize_schema_number(
                segment,
                integer=is_int,
                strip_units=is_int,
                strip_percent=not is_int,
                strip_footnotes=True,
                extract_leading_number=True,
            )
            if not value:
                continue
            items = list(person.items)
            distributed = CoverItemEvidence(
                number=slot_map[tag],
                source_text=segment,
                value=value,
                state=EvidenceState.VALUE,
                tag=tag,
                start_offset=field.start_offset,
                end_offset=field.end_offset,
            )
            if existing is not None:
                items[items.index(existing)] = distributed
            else:
                items.append(distributed)
            updated[idx] = replace(person, items=tuple(items))
    return tuple(updated)


__all__ = ["distribute_item_ownership"]

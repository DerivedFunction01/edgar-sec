"""Lease separator evidence (TEST_LEASE_SEPARATOR): spanprod_le_2
refuses a lease claim whose stub+header span two or fewer distinct
years; subj_before400 one whose subject lead names a financing
liability; assign_sibling_seat runs at filing level, debt-anchored.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from edgar_sec.engine.tables.extraction.core.term_index import TermEntry, TermIndex
from edgar_sec.engine.tables.extraction.core.text.seat_text import norml
from edgar_sec.engine.tables.extraction.evidence.form.core_form_evidence import (
    failing_core_form_outcome as fired_separator_outcome,
)
from edgar_sec.engine.tables.extraction.core.typed_rows import TOTAL_ROW_RE
from edgar_sec.engine.tables.numeric_cells import (
    LEASE_VALUE_POLICY,
    parse_cell_value,
)
from edgar_sec.engine.tables.extraction.note_separators.lease_separator_specs import (
    LEASE_SEPARATOR_SPECS,
    LeaseSeparatorSpec,
)
from edgar_sec.engine.tables.extraction.note_separators.separator_text import (
    ROW_POP_TRAILING,
    SeparatorText,
    SeparatorTextForm,
    block_purity_ratio,
    column_mass_shares as _column_mass_shares,
    distinct_year_span,
    join_rows,
    mass_count,
    purity_ratio,
    stub_cells,
    stub_header_text,
)
from edgar_sec.foundation.text.date_patterns import (
    YEAR_TOKEN_PATTERN,
    YEAR_TOKEN_SEARCH_RE,
)

__all__ = [
    "LeaseSeparatorText",
    "LeaseSeparatorVerdict",
    "apply_lease_assignment",
    "apply_lease_stub_refusal",
    "block_purity",
    "column_mass_shares",
    "debt_seat_claimed",
    "evaluate_form_test_lease_separator",
    "evaluate_lease_separator",
    "fired_separator_outcome",
    "period_stub_present",
    "period_purity",
    "period_step_count",
    "stub_ladder_purity",
    "stub_refusal_reason",
    "subject_fires",
    "subject_surface",
    "transposed_period_axis",
    "year_span_prod",
]

DEBT_LADDER_TEST_ID = "debt_maturity_year_ladder"
DEBT_ADMISSION_TEST_ID = "debt_maturity_j1_admission"
_THEREAFTER_INDEX = TermIndex([TermEntry("thereafter", "hit")])

_SUBJECT_RES = {
    leg.leg_id: re.compile(leg.pattern)
    for spec in LEASE_SEPARATOR_SPECS.values()
    for leg in spec.legs
    if leg.kind == "subject"
}


_LEASE_FORM = SeparatorTextForm(
    row_form=ROW_POP_TRAILING, caption="tuple", prose_before=True
)


class LeaseSeparatorText(SeparatorText):
    """One table's surfaces as the separator reads them: grid rows
    (the pricing instrument's row hygiene), caption stack, and
    prose_before for the subject leg."""

    def __init__(self, table_text: str = "", caption_stack=(), prose_before=""):
        super().__init__(table_text, caption_stack, prose_before, form=_LEASE_FORM)

    @classmethod
    def from_rows(cls, rows, caption_stack=(), prose_before="") -> "LeaseSeparatorText":
        """Surfaces from raw context rows (production surface)."""
        return cls(join_rows(rows, _LEASE_FORM.cell_join), caption_stack, prose_before)

    @classmethod
    def from_packet(cls, packet) -> "LeaseSeparatorText":
        """Surfaces from a census packet (priced population)."""
        return cls(
            packet.get("table_text") or "",
            packet.get("caption_stack") or (),
            packet.get("prose_before") or "",
        )


@dataclass(frozen=True)
class LeaseSeparatorVerdict:
    """The separator verdict for one table: fired legs, if any."""

    fired: bool
    evaluable: bool
    legs: tuple[str, ...]
    detail: str


def year_span_prod(text: LeaseSeparatorText) -> int:
    """Distinct year tokens over stub + header (the priced surface)."""
    return distinct_year_span(stub_header_text(text.rows))


def _is_ladder(cell: str) -> bool:
    """A ladder cell: a year token, a thereafter row, or a total."""
    return bool(
        YEAR_TOKEN_SEARCH_RE.search(cell)
        or "thereafter" in norml(cell)
        or TOTAL_ROW_RE.match(cell)
    )


def stub_ladder_purity(text: LeaseSeparatorText) -> float | None:
    """Stub ladder purity: ladder cells over non-empty stub cells.

    A stub cell (rows[1:] first cells) is a ladder cell when it
    carries a year token, a thereafter row, or a total row.
    """
    return purity_ratio(_stub_cells(text), _is_ladder)


def subject_surface(text: LeaseSeparatorText, tail: int) -> str:
    """The subject surface: caption stack + the prose_before tail,
    read through the frozen NORM (the priced subj_before form)."""
    prose = text.prose_before or ""
    if tail:
        prose = prose[-tail:]
    return norml(" ".join(text.caption_stack) + " " + prose)


def subject_fires(text: LeaseSeparatorText, leg) -> bool:
    """True when the leg's regex matches the subject surface."""
    return _SUBJECT_RES[leg.leg_id].search(subject_surface(text, leg.tail)) is not None


def evaluate_lease_separator(
    text: LeaseSeparatorText, spec: LeaseSeparatorSpec
) -> LeaseSeparatorVerdict:
    """Evaluate one grid against the family's priced legs."""
    if not text.rows:
        return LeaseSeparatorVerdict(
            False, False, (), "separator unevaluable: no grid rows"
        )
    fired: list[str] = []
    for leg in spec.legs:
        if leg.scope != "claim-local":
            continue
        if leg.kind == "span" and year_span_prod(text) <= leg.limit:
            fired.append(leg.leg_id)
        if leg.kind == "subject" and subject_fires(text, leg):
            fired.append(leg.leg_id)
    if fired:
        detail = "separator fired: " + ", ".join(fired)
        return LeaseSeparatorVerdict(True, True, tuple(fired), detail)
    return LeaseSeparatorVerdict(False, True, (), "separator clear")


# Priced by the column/stub attribution trace over 125 labeled
# specimens: a stub cell is a period label only when the cell IS
# the period — a cell merely containing a year is not.
PERIOD_STUB_RE = re.compile(
    r"^\s*(?:"
    r"(?:fiscal\s+)?(?:" + YEAR_TOKEN_PATTERN + r")"
    r"(?:\s+fiscal\s+year)?(?:\s*\(.*\))?(?:\s+and\s+thereafter)?"
    r"|(?:remainder|remaining)(?:\s+of)?(?:\s+\w+)*"
    r"|thereafter"
    r"|within\s+one\s+year"
    r"|one\s+to\s+two\s+years|two\s+to\s+three\s+years"
    r"|three\s+to\s+four\s+years|four\s+to\s+five\s+years"
    r"|after\s+(?:" + YEAR_TOKEN_PATTERN + r")"
    r"|years?\s+end(?:ing|ed)\b.*"
    r"|year\s+\d{1,2}"
    r"|[a-z]{3,9}\s+(?:"
    + YEAR_TOKEN_PATTERN
    + r")\s*-\s*[a-z]{3,9}\s+(?:"
    + YEAR_TOKEN_PATTERN
    + r")"
    r")\s*$",
    re.IGNORECASE,
)
LEASE_NAMED_RE = re.compile(r"lease|rent", re.IGNORECASE)
DOMINANCE_LEASE_SHARE_MAX = 0.01
DOMINANCE_FOREIGN_SHARE_MIN = 0.5


def _stub_cells(text: LeaseSeparatorText) -> list[str]:
    """Stub cells under the purity read's convention."""
    return stub_cells(text.rows, scope="body")


def _is_period(cell: str) -> bool:
    """An anchored period label cell."""
    return bool(PERIOD_STUB_RE.match(cell.strip()))


def _is_total(cell: str) -> bool:
    """A total-row cell."""
    return bool(TOTAL_ROW_RE.match(cell))


def _is_step(cell: str) -> bool:
    """A period-step cell: an anchored period label or a year."""
    return _is_period(cell) or bool(YEAR_TOKEN_SEARCH_RE.search(cell))


def period_stub_present(text: LeaseSeparatorText) -> bool:
    """True when any stub cell is an anchored period label."""
    return any(PERIOD_STUB_RE.match(cell.strip()) for cell in _stub_cells(text))


def period_step_count(text: LeaseSeparatorText) -> int:
    """Period steps on the stub axis: stub cells that are
    anchored period labels or carry a year token (a partial-year
    stub counts once, as one step)."""
    return mass_count(_stub_cells(text), _is_step)


def period_purity(text: LeaseSeparatorText) -> float | None:
    """Anchored period purity: period-label or total stub cells
    over non-empty stub cells — the purity read for band-stubbed
    ladders, whose stubs carry no year tokens."""
    return purity_ratio(
        _stub_cells(text), lambda cell: _is_period(cell) or _is_total(cell)
    )


def block_purity(text: LeaseSeparatorText) -> float | None:
    """Purity over the ladder block: stub cells from the first
    to the last period-step cell, period-step or total cells
    over block cells; the reconciliation tail sits outside."""
    return block_purity_ratio(_stub_cells(text), _is_step, _is_total)


def transposed_period_axis(text: LeaseSeparatorText) -> bool:
    """True when the period axis runs across the header zone:
    a thereafter header over at least two distinct header years,
    over lease-named stubs (comparative-year columns excluded)."""
    zone = [cell for row in text.rows[:3] for cell in row[1:] if cell.strip()]
    if not any("hit" in _THEREAFTER_INDEX.scan(norml(c)) for c in zone):
        return False
    years = set(YEAR_TOKEN_SEARCH_RE.findall(" ".join(zone)))
    if len(years) < 2:
        return False
    return any(LEASE_NAMED_RE.search(cell) for cell in _stub_cells(text))


def _number_value(cell: str) -> float | None:
    """One grid cell's numeric value, or None when not numeric."""
    return parse_cell_value(cell, LEASE_VALUE_POLICY).value


def column_mass_shares(text: LeaseSeparatorText) -> tuple[float, float] | None:
    """(lease-named, largest foreign) numeric mass shares over
    instrument-named columns; None when the grid is not an
    instrument-column grid (period columns, or one side absent)."""
    return _column_mass_shares(
        text.rows,
        value_of=_number_value,
        named_re=LEASE_NAMED_RE,
        year_re=YEAR_TOKEN_SEARCH_RE,
    )


def stub_refusal_reason(
    period_present: bool | None,
    transposed: bool | None,
    shares: tuple[float, float] | None,
) -> str | None:
    """The refusal detail for one geometry's reads, or None.
    Clause A needs both reads present and negative — a geometry
    carrying no stub read (None) is never refused on it."""
    if period_present is False and transposed is False:
        return "lease refusal: no period stub or transposed period axis"
    if shares is not None:
        lease_share, foreign_share = shares
        if (
            lease_share < DOMINANCE_LEASE_SHARE_MAX
            and foreign_share > DOMINANCE_FOREIGN_SHARE_MIN
        ):
            return (
                "lease refusal: combined grid, lease column mass "
                f"share {lease_share:.3f}"
            )
    return None


def apply_lease_stub_refusal(geometries, results):
    """Final filing-level pass: a lease claim is refused on the
    stub-composition and combined-grid dominance reads stamped
    on the geometry; it only removes claims."""
    from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_scoring import (
        ClaimEvidence,
        CompetitionResult,
        FamilyScore,
    )

    family = "lease_maturity"
    refused: dict[int, str] = {}
    for i, result in enumerate(results):
        if family not in result.claims:
            continue
        geometry = geometries[i]
        shares = None
        if geometry.lease_mass_share is not None:
            shares = (geometry.lease_mass_share, geometry.foreign_mass_share)
        reason = stub_refusal_reason(
            geometry.period_stub_present, geometry.transposed_period_axis, shares
        )
        if reason is not None:
            refused[i] = reason
    if not refused:
        return list(results)
    out = []
    for i, result in enumerate(results):
        if i not in refused:
            out.append(result)
            continue
        scores = dict(result.scores)
        score = scores.get(family)
        if score is not None:
            scores[family] = FamilyScore(
                score.family,
                score.total,
                score.by_channel,
                score.evidence + (ClaimEvidence("gate", refused[i], 0.0),),
            )
        out.append(
            CompetitionResult(
                claims=tuple(name for name in result.claims if name != family),
                contested=tuple(name for name in result.contested if name != family),
                scores=scores,
                foreign_explained=result.foreign_explained,
                groups=result.groups,
            )
        )
    return out


def debt_seat_claimed(form_tests) -> bool:
    """The debt seat's claim on one geometry, from its stamped
    outcomes: the year ladder and the J1 admission both passed."""
    outcomes = {o.test_id: o.passed for o in form_tests}
    return (
        outcomes.get(DEBT_LADDER_TEST_ID) is True
        and outcomes.get(DEBT_ADMISSION_TEST_ID) is True
    )


def apply_lease_assignment(geometries, results):
    """Filing-level pass: a lease claim is refused when another
    family claims the same geometry, or when the debt seat has
    seated it (assign_sibling_seat); it only removes claims.
    """
    from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_scoring import (
        ClaimEvidence,
        CompetitionResult,
        FamilyScore,
    )

    family = "lease_maturity"
    refused: dict[int, str] = {}
    for i, result in enumerate(results):
        if family not in result.claims:
            continue
        others = [name for name in result.claims if name != family]
        if others:
            refused[i] = "lease assignment: geometry co-claimed"
        elif debt_seat_claimed(geometries[i].form_tests):
            # Priced guard: the strip's premise is that the
            # geometry belongs to debt; a lease score dominating
            # the debt score falsifies it (the priced population
            # read debt 1.5 against lease 24.6-82.3).
            lease_score = result.scores.get(family)
            debt_score = result.scores.get("debt_maturity")
            lease_total = lease_score.total if lease_score else 0.0
            debt_total = debt_score.total if debt_score else 0.0
            if lease_total <= debt_total:
                refused[i] = "lease assignment: geometry seated to debt_maturity"
    if not refused:
        return list(results)
    out = []
    for i, result in enumerate(results):
        if i not in refused:
            out.append(result)
            continue
        scores = dict(result.scores)
        score = scores.get(family)
        if score is not None:
            scores[family] = FamilyScore(
                score.family,
                score.total,
                score.by_channel,
                score.evidence + (ClaimEvidence("gate", refused[i], 0.0),),
            )
        out.append(
            CompetitionResult(
                claims=tuple(name for name in result.claims if name != family),
                contested=tuple(name for name in result.contested if name != family),
                scores=scores,
                foreign_explained=result.foreign_explained,
                groups=result.groups,
            )
        )
    return out


# ---------------- production wiring (stage adapter + gate) ----------------


def evaluate_form_test_lease_separator(table, spec):
    """Stage adapter: evaluate the declared separator over a table."""
    gate_spec = LEASE_SEPARATOR_SPECS.get(spec.family)
    if gate_spec is None:
        return LeaseSeparatorVerdict(False, False, (), "no separator spec for family")
    text = LeaseSeparatorText.from_rows(
        table.context.rows, table.context.caption_stack, table.context.prose_before
    )
    return evaluate_lease_separator(text, gate_spec)

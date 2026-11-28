"""Credit separator evidence (TEST_CREDIT_SEPARATOR).
Evaluates the priced claim-local legs over one table: a
credit claim is refused when any leg fires.
"""

from __future__ import annotations

from dataclasses import dataclass

from edgar_sec.engine.tables.extraction.evidence.form.core_form_evidence import (
    failing_core_form_outcome as fired_separator_outcome,
)
from edgar_sec.engine.tables.extraction.specs.families.credit_losses_specs import (
    CREDIT_LOSSES_EVIDENCE_SPECS,
)
from edgar_sec.engine.tables.extraction.note_separators.credit_separator_specs import (
    CREDIT_SEPARATOR_SPECS,
    CreditSeparatorSpec,
)
from edgar_sec.engine.tables.extraction.note_separators.separator_text import (
    ROW_RAW_LINES,
    SeparatorText,
    SeparatorTextForm,
    drawn_text,
    join_rows,
    norm_cell,
    normalized_stubs,
)

__all__ = [
    "CreditSeparatorText",
    "CreditSeparatorVerdict",
    "evaluate_credit_separator",
    "evaluate_form_test_credit_separator",
    "fired_separator_outcome",
]


_CREDIT_FORM = SeparatorTextForm(
    cell_join="|", row_form=ROW_RAW_LINES, caption="tuple"
)


class CreditSeparatorText(SeparatorText):
    """One table's separator surface: the seat's drawn text
    (caption stack over the grid) plus normalized row stubs."""

    def __init__(self, caption_stack=(), table_text: str = ""):
        super().__init__(table_text, caption_stack, form=_CREDIT_FORM)
        self.drawn = drawn_text(self.caption_stack, self.table_text)
        self.has_rows = any(ln.strip() for ln in self.table_text.split("\n"))
        self.stubs = normalized_stubs(self.table_text, norm_cell)

    @classmethod
    def from_rows(cls, rows, caption_stack=()) -> "CreditSeparatorText":
        """Separator text from raw context rows (production)."""
        return cls(caption_stack, join_rows(rows, _CREDIT_FORM.cell_join))

    @classmethod
    def from_packet(cls, packet) -> "CreditSeparatorText":
        """Separator text from a census packet (priced frame)."""
        return cls(packet.get("caption_stack") or (), packet.get("table_text") or "")


@dataclass(frozen=True)
class CreditSeparatorVerdict:
    """The separator verdict for one table: fired legs, if any."""

    fired: bool
    evaluable: bool
    legs: tuple[str, ...]
    detail: str


def evaluate_credit_separator(
    text: CreditSeparatorText, spec: CreditSeparatorSpec
) -> CreditSeparatorVerdict:
    """Evaluate one table against the family's priced legs."""
    if not text.has_rows:
        return CreditSeparatorVerdict(
            False, False, (), "separator unevaluable: no grid rows"
        )
    seat_spec = CREDIT_LOSSES_EVIDENCE_SPECS[spec.family]
    present = {
        key
        for key, terms in seat_spec.movement_elements
        if any(term in text.drawn for term in terms)
    }
    fired: list[str] = []
    for leg in spec.legs:
        if leg.scope != "claim-local":
            continue
        if leg.kind == "movement_count":
            count = len(present - {spec.excluded_count_kind})
            if count < spec.min_movement_kinds:
                fired.append(leg.leg_id)
        elif leg.kind == "loan_movement":
            loan_move = any(
                any(term in stub for term in spec.loan_terms) for stub in text.stubs
            )
            bookend = any(
                spec.bookend_term in stub
                and any(q in stub for q in spec.bookend_qualifiers)
                for stub in text.stubs
            )
            if loan_move and not bookend:
                fired.append(leg.leg_id)
    if fired:
        detail = "separator fired: " + ", ".join(fired)
        return CreditSeparatorVerdict(True, True, tuple(fired), detail)
    return CreditSeparatorVerdict(False, True, (), "separator clear")


# ---------------- production wiring (stage adapter) ----------------


def evaluate_form_test_credit_separator(table, spec):
    """Stage adapter: evaluate the declared separator over a table."""
    gate_spec = CREDIT_SEPARATOR_SPECS.get(spec.family)
    if gate_spec is None:
        return CreditSeparatorVerdict(False, False, (), "no separator spec for family")
    context = table.context
    text = CreditSeparatorText.from_rows(context.rows, context.caption_stack)
    return evaluate_credit_separator(text, gate_spec)

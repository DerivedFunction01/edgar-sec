"""PPE evidence seat: the re-derived vocabulary form.
A claim seats on the guarded re-derived core or on any of
the six priced geometry forms.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from edgar_sec.engine.tables.extraction.core.term_index import TermEntry, TermIndex
from edgar_sec.engine.tables.extraction.form_specs.form_test_types import FormTestSpec
from edgar_sec.engine.tables.extraction.specs.families.ppe_specs import (
    PPE_EVIDENCE_SPECS_BY_TEST_ID,
    PpeEvidenceSpec,
)
from edgar_sec.engine.tables.extraction.core.typed_rows import TypedTable
from edgar_sec.foundation.text.date_patterns import (
    YEAR_TOKEN_PATTERN,
    YEAR_TOKEN_SEARCH_RE,
)

NET_CLOSE_RE = re.compile(r"(property|equipment)[^.]{0,40}net|net of accumulated")
NET_LABEL_COMMA_RE = re.compile(r",\s*net\b")
NET_LABEL_END_RE = re.compile(r"\bnet$")
BOOKEND_DATED_RE = re.compile(rf"(balance|as of).{{0,40}}(?:{YEAR_TOKEN_PATTERN})")
BOOKEND_YEAR_ROW_RE = re.compile(rf".*(?:{YEAR_TOKEN_PATTERN}).*")


@lru_cache(maxsize=None)
def _spec_index(spec: PpeEvidenceSpec) -> TermIndex:
    """The spec's unified term index: each form once, with its kinds.
    Every entry is a phrase entry (literal substring — the priced
    semantics term for term); no term routes through word boundaries."""
    groups = [
        ("class", (*spec.class_terms, *spec.specific_terms)),
        ("contra", (spec.contra_term,)),
        ("net_close", spec.net_close_literals),
        ("bs_guard", (spec.bs_guard_term,)),
        ("lease_guard", spec.lease_guard_terms),
        ("net_col", spec.net_col_terms),
        ("col1_header", spec.col1_header_terms),
        ("s3_marker", (spec.s3_marker_term,)),
        ("s3_cost", spec.s3_cost_terms),
        ("roll_stub", spec.roll_stub_terms),
        ("rights", (spec.rights_term,)),
        ("depletion", (spec.depletion_term,)),
        ("comp_lead", spec.comp_lead_terms),
        ("bk_begin", spec.bookend_begin_terms),
        ("bk_end", spec.bookend_end_terms),
        ("bk_fb", spec.bookend_forward_begin_terms),
        ("bk_fe", spec.bookend_forward_end_terms),
    ]
    return TermIndex(
        [TermEntry(term, kind) for kind, terms in groups for term in terms]
    )


@dataclass(frozen=True, slots=True)
class PpeText:
    """One geometry's seat text: rows and lead prose.
    Rows are normalized as the priced parse normalizes:
    cells stripped, trailing empties dropped, empty rows out."""

    rows: tuple[tuple[str, ...], ...] = ()
    lead: str = ""

    @property
    def stub_low(self) -> tuple[str, ...]:
        """Every row's first cell, lowercased."""
        return tuple((row[0] if row else "").lower() for row in self.rows)

    @property
    def stub_text(self) -> str:
        """Every stub label as one text: the priced surface."""
        return " ".join(self.stub_low)

    @property
    def all_text(self) -> str:
        """Every cell of every row as one lowercased text."""
        return " ".join(" ".join(row) for row in self.rows).lower()

    @property
    def header_text(self) -> str:
        """The first row joined, lowercased."""
        return " ".join(self.rows[0]).lower() if self.rows else ""

    @classmethod
    def from_table(cls, table: TypedTable) -> PpeText:
        """Seat text from a typed table's context."""
        rows = []
        for row in table.context.rows:
            cells = [str(cell).strip() for cell in row]
            while cells and cells[-1] == "":
                cells.pop()
            if any(cells):
                rows.append(tuple(cells))
        return cls(
            rows=tuple(rows),
            lead=(table.context.prose_before or "").lower(),
        )


def _bookend_r2(text: PpeText, spec: PpeEvidenceSpec) -> bool:
    """The dated-bookend grammar, ported from the priced
    instrument: a beginning-side and an ending-side marker,
    by word, by dated balance row, or by forward term."""
    stub = text.stub_low
    half = max(len(stub) // 2, 1)
    index = _spec_index(spec)
    per_stub = [index.scan(s) for s in stub]
    begin_word = any("bk_begin" in hits for hits in per_stub)
    end_word = any("bk_end" in hits for hits in per_stub)
    dated = [
        bool(BOOKEND_DATED_RE.search(s))
        or (bool(BOOKEND_YEAR_ROW_RE.fullmatch(s)) and "balance" in s)
        for s in stub
    ]
    begin_dated = any(dated[:half]) or (
        bool(stub) and "as of" in stub[0] and bool(YEAR_TOKEN_SEARCH_RE.search(stub[0]))
    )
    end_dated = any(dated[half:]) or (
        bool(stub)
        and "as of" in stub[-1]
        and bool(YEAR_TOKEN_SEARCH_RE.search(stub[-1]))
    )
    bf = any("bk_fb" in hits for hits in per_stub)
    cf = any("bk_fe" in hits for hits in per_stub)
    return (begin_word or begin_dated or bf) and (end_word or end_dated or cf)


@dataclass(frozen=True, slots=True)
class PpeLegs:
    """The priced rule's leg readings over one geometry."""

    class_rows: int
    classes2: bool
    classes3: bool
    contra: bool
    contra_all: bool
    net_close: bool
    net_label: bool
    net_bare: bool
    net2: bool
    bs_guard: bool
    lease_guard: bool
    net_col: bool
    bookend_r2: bool
    newcore: bool
    newcore_lg: bool
    col_form: bool
    col1_form: bool
    s3_form: bool
    roll_form: bool
    rights_form: bool
    comp_form: bool
    face_form: bool

    @property
    def claim(self) -> bool:
        """The seat claim: the guarded core or a geometry form."""
        return (
            self.newcore_lg
            or self.col_form
            or self.col1_form
            or self.s3_form
            or self.roll_form
            or self.rights_form
            or self.comp_form
            or self.face_form
        )

    @property
    def seat_leg(self) -> str:
        """The first firing seat leg, in priced form order."""
        for name in (
            "newcore_lg",
            "col_form",
            "col1_form",
            "s3_form",
            "roll_form",
            "rights_form",
            "comp_form",
            "face_form",
        ):
            if getattr(self, name):
                return name
        return ""


def legs_for(text: PpeText, spec: PpeEvidenceSpec) -> PpeLegs:
    """Every leg of the priced rule over one geometry's text."""
    stub = text.stub_low
    stub_text = text.stub_text
    all_text = text.all_text
    index = _spec_index(spec)
    stub_hits = index.scan(stub_text)
    all_hits = index.scan(all_text)
    header_hits = index.scan(text.header_text)
    lead_hits = index.scan(text.lead)
    per_stub = [index.scan(s) for s in stub]

    class_rows = sum(1 for hits in per_stub if "class" in hits)
    classes2 = class_rows >= 2
    contra = "contra" in stub_hits
    net_close = bool(NET_CLOSE_RE.search(stub_text)) or "net_close" in stub_hits
    net_label = any(
        NET_LABEL_COMMA_RE.search(s)
        or NET_LABEL_END_RE.search(s)
        or s.startswith("net ")
        for s in stub
    )
    net_bare = False
    for i, s in enumerate(stub):
        if spec.contra_term in s:
            after = stub[i + 1 :]
            if 1 <= len(after) <= 2 and all(
                a == "" or a.startswith("total") for a in after
            ):
                net_bare = True
    net2 = net_close or net_label or net_bare
    bs_guard = "bs_guard" not in stub_hits
    lease_guard = "lease_guard" not in stub_hits
    contra_all = "contra" in all_hits
    second_row = text.rows[1] if len(text.rows) > 1 else ()
    net_col = "net_col" in all_hits or any(
        cell.strip().lower() == "net" for cell in second_row
    )
    bookend_r2 = _bookend_r2(text, spec)
    newcore = classes2 and contra and net2 and bs_guard
    return PpeLegs(
        class_rows=class_rows,
        classes2=classes2,
        classes3=class_rows >= 3,
        contra=contra,
        contra_all=contra_all,
        net_close=net_close,
        net_label=net_label,
        net_bare=net_bare,
        net2=net2,
        bs_guard=bs_guard,
        lease_guard=lease_guard,
        net_col=net_col,
        bookend_r2=bookend_r2,
        newcore=newcore,
        newcore_lg=newcore and lease_guard,
        col_form=classes2 and contra_all and net_col and not contra,
        col1_form=class_rows == 1
        and set(spec.col1_header_terms) <= header_hits.get("col1_header", frozenset()),
        s3_form="s3_marker" in all_hits and contra_all and "s3_cost" in all_hits,
        roll_form=bookend_r2
        and (
            set(spec.roll_stub_terms) <= stub_hits.get("roll_stub", frozenset())
            or classes2
        ),
        rights_form=sum(1 for hits in per_stub if "rights" in hits) >= 2
        and "depletion" in stub_hits
        and net_label,
        comp_form=class_rows == 1 and contra and "comp_lead" in lead_hits,
        face_form="net_close" in stub_hits and classes2 and not bs_guard,
    )


@dataclass(frozen=True, slots=True)
class PpeEvidence:
    """The seat verdict for one geometry under the seat's spec."""

    admitted: bool
    evaluable: bool
    legs: PpeLegs | None
    detail: str


def evaluate_ppe(text: PpeText, spec: PpeEvidenceSpec) -> PpeEvidence:
    """The seat verdict over one geometry's seat text."""
    legs = legs_for(text, spec)
    if legs.claim:
        return PpeEvidence(True, True, legs, f"seat leg: {legs.seat_leg}")
    return PpeEvidence(False, True, legs, f"no seat leg (class rows {legs.class_rows})")


def evaluate_form_test_ppe(table: TypedTable, spec: FormTestSpec) -> PpeEvidence:
    """Stage adapter: evaluate the declared seat spec over a table."""
    gate_spec = PPE_EVIDENCE_SPECS_BY_TEST_ID.get(spec.test_id)
    if gate_spec is None:
        return PpeEvidence(False, False, None, "no seat spec for test")
    if not table.context.rows:
        return PpeEvidence(False, False, None, "no grid rows")
    return evaluate_ppe(PpeText.from_table(table), gate_spec)

"""Shared seat-text construction for the extraction evidence seats.

One construction over a table producing the normalized rows and
the derived surfaces a seat consumes, with each family's priced
divergences carried as parameters of its form row, never unified.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from edgar_sec.foundation.text.date_patterns import YEAR_TOKEN_SEARCH_RE
from edgar_sec.foundation.text.normalize import NORMALIZE_TO_SPACE
from edgar_sec.foundation.text.patterns import (
    RE_NAMED_ENTITY,
    RE_NUMERIC_ENTITY,
    RE_WHITESPACE,
)

from .normalize import collapse_text, normalize_text

__all__ = [
    "ADMISSION_FORM",
    "ARO_FORM",
    "CORE_FORM_FORM",
    "CREDIT_FORM",
    "DERIVATIVES_FORM",
    "EPS_FORM",
    "EPS_REFUSAL_FORM",
    "FORM_SEPARATION_FORM",
    "INVENTORY_FORM",
    "LABOR_FORM",
    "LEASE_FORM",
    "PPE_FORM",
    "RESTRUCTURING_FORM",
    "ROLLFORWARD_FORM",
    "STOCK_COMP_FORM",
    "TAX_FORM",
    "WARRANTY_FORM",
    "SeatText",
    "SeatTextForm",
    "clean_cell",
    "distinct_year_count",
    "drawn_text",
    "head_line",
    "norml",
    "stub_label",
]

# Assembly forms (P1): how the seat's rows come together.
ASSEMBLY_ROW = "row"
ASSEMBLY_LINE = "line"
ASSEMBLY_PACKET = "packet"
ASSEMBLY_TYPED = "typed"
ASSEMBLY_CASCADE = "cascade"

# Cell normalizers (P2): the per-cell form at assembly and joins.
NORM_STR_STRIP = "str_strip"
NORM_STRIP = "strip"
NORM_STR = "str"
NORM_RAW = "raw"
NORM_TEXT = "normalize_text"
NORM_NORML = "norml"
NORM_CLEAN = "clean"

# Trailing-cell forms (P4) and empty-row forms (P5).
TRAIL_POP = "pop"
TRAIL_SKIP = "skip"
TRAIL_KEEP = "keep"
EMPTY_DROP = "drop"
EMPTY_KEEP = "keep"

# Caption forms (P6), lead forms (P7), prose-after forms (P8).
CAP_STACK_LOWER = "stack_lower"
CAP_STACK = "stack"
CAP_NORML = "norml"
CAP_NORMALIZE = "normalize"
CAP_NONE = "none"
LEAD_LOWER = "lower"
LEAD_RAW = "raw"
LEAD_NORMALIZE = "normalize"
LEAD_FIRST_CELL = "first_cell"
LEAD_NONE = "none"
AFTER_LOWER = "lower"
AFTER_NONE = "none"

# Header derivations (P11) and stub forms (under P2 at the stub).
HDR_FIRST_ROW = "first_row"
HDR_FIRST_2 = "first_2"
HDR_LINES_3 = "lines_3"
HDR_ZONE = "zone"
HDR_NONE = "none"
STUB_LOWER = "lower"
STUB_STRIP_LOWER = "strip_lower"
STUB_CREDIT = "credit"
STUB_RAW_FIRST = "raw_first"
STUB_NORMALIZED = "normalized"

# Input surfaces (P13).
SURF_CONTEXT_ROWS = "context_rows"
SURF_TYPED_LABELS = "typed_labels"
SURF_TABLE_TEXT = "table_text"
SURF_GEOMETRY = "geometry"


def norml(text) -> str:
    """The core-form NORM: whitespace collapse, strip, lowercase."""
    return RE_WHITESPACE.sub(" ", text or "").strip().lower()


_TO_SPACE = str.maketrans({**{ch: " " for ch in NORMALIZE_TO_SPACE}, "\u200b": " "})


def clean_cell(cell: str) -> str:
    """The labor pricing instrument's cell cleaning, ported exactly."""
    text = cell.translate(_TO_SPACE)
    text = RE_NUMERIC_ENTITY.sub(" ", text)
    text = RE_NAMED_ENTITY.sub(" ", text)
    return collapse_text(text).lower()


def stub_label(cell) -> str:
    """One credit stub cell: lowered, collapsed, edge-stripped."""
    return " ".join(str(cell).lower().split()).strip(" ,")


def distinct_year_count(text: str) -> int:
    """Distinct year tokens over one surface (the C3 count form)."""
    return len(set(YEAR_TOKEN_SEARCH_RE.findall(text)))


def drawn_text(caption_stack, grid_text: str) -> str:
    """The drawn surface: caption words over the grid, lowered."""
    return (" ".join(caption_stack) + " \n " + (grid_text or "")).lower()


def head_line(rows) -> str:
    """The first row carrying a non-empty cell, joined, lowered."""
    for row in rows:
        if any(str(cell).strip() for cell in row):
            return " | ".join(str(cell) for cell in row).lower()
    return ""


def stub_low(rows) -> tuple[str, ...]:
    """Every row's first cell, lowercased (the canonical stub form)."""
    return tuple((row[0] if row else "").lower() for row in rows)


def stub_text(rows) -> str:
    """Every stub label as one text: the priced surface."""
    return " ".join(stub_low(rows))


def header_text(rows) -> str:
    """The first row joined, lowercased."""
    return " ".join(rows[0]).lower() if rows else ""


def all_text(rows) -> str:
    """Every cell of every row as one lowercased text."""
    return " ".join(" ".join(row) for row in rows).lower()


@dataclass(frozen=True)
class SeatTextForm:
    """One family's priced seat-text form, carried as data: the
    P1–P14 parameter row the construction consumes."""

    assembly: str = ASSEMBLY_ROW
    normalizer: str = NORM_STR_STRIP
    cell_join: str = " | "
    trailing: str = TRAIL_POP
    empty_rows: str = EMPTY_DROP
    caption: str = CAP_NONE
    lead: str = LEAD_NONE
    prose_after: str = AFTER_NONE
    prose_cap: int | None = None
    prose_timing: str = "construction"
    prose_form: str = "raw"
    grid_cap: int | None = None
    line_split: bool = False
    header: str = HDR_FIRST_ROW
    envelope: tuple[str, ...] = ()
    surface: str = SURF_CONTEXT_ROWS
    year_zones: tuple[str, ...] = ()
    stub_form: str = STUB_LOWER
    stub_join: str = " "

    def with_prose_cap(self, cap: int | None) -> SeatTextForm:
        """The form row with its prose cap set (spec-carried caps)."""
        return replace(self, prose_cap=cap)


class SeatText:
    """One table's seat text under a family's form: the normalized
    rows once, with every derived surface read off the carriage."""

    def __init__(
        self,
        *,
        form: SeatTextForm,
        rows=(),
        table_text: str | None = None,
        caption_stack=(),
        prose_before="",
        prose_after="",
        typed_labels=(),
        note=None,
        filing_year: int | None = None,
        note_title: str = "",
        framing: tuple[str, str, str, str] | None = None,
        geo_stubs=(),
        geo_headers=(),
        geo_grid=(),
    ):
        self.form = form
        self._raw_rows = tuple(tuple(row) for row in rows)
        self._table_text = table_text
        self.caption_stack = tuple(caption_stack or ())
        self._prose_before = prose_before
        self._prose_after = prose_after
        self._typed_labels = tuple(typed_labels or ())
        self._note = note
        self.filing_year = filing_year
        self.note_title = note_title
        self._framing = framing
        self._geo_stubs = tuple(geo_stubs or ())
        self._geo_headers = tuple(geo_headers or ())
        self._geo_grid = tuple(geo_grid or ())
        self._rows = self._assemble()

    # -- entry points -------------------------------------------------

    @classmethod
    def from_table(cls, table, *, form: SeatTextForm) -> SeatText:
        """Seat text from a typed table's context (production form)."""
        context = table.context
        labels = ()
        if form.surface == SURF_TYPED_LABELS:
            labels = tuple(row.label for row in table.rows)
        return cls(
            form=form,
            rows=context.rows,
            caption_stack=context.caption_stack,
            prose_before=context.prose_before,
            prose_after=context.prose_after,
            typed_labels=labels,
            note=context.note,
            filing_year=context.filing_year,
            note_title=(getattr(context.note, "title", "") or ""),
        )

    @classmethod
    def from_rows(cls, rows, caption_stack=(), prose_before="", *, form) -> SeatText:
        """Seat text from raw rows (the packet forms' row entry)."""
        seat = cls(form=form, caption_stack=caption_stack, prose_before=prose_before)
        seat._table_text = seat._join_rows(rows)
        seat._rows = seat._assemble()
        return seat

    @classmethod
    def from_packet(cls, packet, *, form: SeatTextForm) -> SeatText:
        """Seat text from a census packet (priced population)."""
        return cls(
            form=form,
            table_text=packet.get("table_text") or "",
            caption_stack=packet.get("caption_stack") or (),
            prose_before=packet.get("prose_before") or "",
        )

    @classmethod
    def from_geometry(cls, geometry, *, form: SeatTextForm) -> SeatText:
        """Seat text from a competition GeometryText (cascade form)."""
        stubs = tuple(normalize_text(stub) for stub in geometry.stubs)
        return cls(
            form=form,
            framing=(
                normalize_text(geometry.caption),
                normalize_text(geometry.notehead),
                normalize_text(geometry.lead_title),
                normalize_text(geometry.leadin),
            ),
            geo_stubs=stubs,
            geo_headers=tuple(
                normalize_text(cell) for cell in getattr(geometry, "headers", ())
            ),
            geo_grid=stubs,
        )

    @classmethod
    def from_table_geometry(cls, table, geometry, *, form: SeatTextForm) -> SeatText:
        """Cascade form over a typed table: the geometry's framing
        plus the header-zone and grid derivations over its rows."""
        from edgar_sec.engine.tables.extraction.core.typed_rows import RowKind

        context = table.context
        consumed = table.caption.consumed_rows
        first_data = next(
            (i for i, row in enumerate(table.rows) if row.kind is RowKind.DATA),
            len(table.rows),
        )
        zone = max(consumed + table.header_rows, consumed + first_data)
        return cls(
            form=form,
            framing=(
                normalize_text(geometry.caption),
                normalize_text(geometry.notehead),
                normalize_text(geometry.lead_title),
                normalize_text(geometry.leadin),
            ),
            geo_stubs=tuple(normalize_text(stub) for stub in geometry.stubs),
            geo_headers=tuple(
                normalize_text(cell)
                for row in context.rows[:zone]
                for cell in row
                if cell.strip()
            ),
            geo_grid=tuple(
                normalize_text(cell)
                for row in context.rows
                for cell in row
                if cell.strip()
            ),
        )

    # -- assembly ------------------------------------------------------

    def _fmt(self, cell):
        """One cell at a join: raw cells pass, others stringify."""
        return cell if self.form.normalizer == NORM_RAW else str(cell)

    def _join_rows(self, rows) -> str:
        join = self.form.cell_join
        return "\n".join(join.join(self._fmt(c) for c in row) for row in rows)

    def _assemble(self) -> tuple[tuple[str, ...], ...]:
        form = self.form
        if form.assembly == ASSEMBLY_ROW:
            return self._assemble_rows()
        if form.assembly == ASSEMBLY_LINE:
            return self._raw_rows
        if form.assembly == ASSEMBLY_PACKET:
            return self._packet_rows(self._packet_lines(form.empty_rows))
        return ()

    def _assemble_rows(self) -> tuple[tuple[str, ...], ...]:
        form = self.form
        out = []
        for row in self._raw_rows:
            if form.normalizer == NORM_STRIP:
                cells = [cell.strip() for cell in row]
            elif form.normalizer == NORM_CLEAN:
                cells = [clean_cell(cell) for cell in row]
            elif form.normalizer == NORM_TEXT:
                cells = [normalize_text(str(cell)) for cell in row]
            elif form.normalizer == NORM_RAW:
                cells = list(row)
            else:
                cells = [str(cell).strip() for cell in row]
            if form.trailing == TRAIL_POP:
                while cells and cells[-1] == "":
                    cells.pop()
            elif form.trailing == TRAIL_SKIP:
                cells = [cell for cell in cells if cell]
            if form.empty_rows == EMPTY_DROP and not any(cells):
                continue
            out.append(tuple(cells))
        return tuple(out)

    def _packet_lines(self, empty_form: str) -> list[str]:
        lines = (self.table_text or "").split("\n")
        if empty_form == EMPTY_DROP:
            lines = [ln for ln in lines if ln.strip()]
        return lines

    def _packet_rows(self, lines) -> tuple[tuple[str, ...], ...]:
        rows = []
        for ln in lines:
            cells = ln.split(self.form.cell_join)
            if self.form.normalizer == NORM_STRIP:
                cells = [c.strip() for c in cells]
            rows.append(tuple(cells))
        return tuple(rows)

    # -- carriage surfaces ----------------------------------------------

    @property
    def rows(self) -> tuple[tuple[str, ...], ...]:
        """The normalized rows, assembled once under the form."""
        return self._rows

    @property
    def rows_nb(self) -> tuple[tuple[str, ...], ...]:
        """Packet rows over the non-blank lines only."""
        return self._packet_rows(self._packet_lines(EMPTY_DROP))

    @property
    def table_text(self) -> str:
        """The packet carriage text, or the grid join for line forms."""
        if self._table_text is not None:
            return self._table_text
        if self.form.assembly == ASSEMBLY_LINE:
            return self.grid_text
        return ""

    @property
    def grid_text(self) -> str:
        """The grid as text: raw rows joined under the form's join."""
        return self._join_rows(self._raw_rows)

    @property
    def lines(self) -> tuple[str, ...]:
        """The grid lines under the form's line form: per-row joins,
        or the capped join split back into lines."""
        if not self.form.line_split:
            join = self.form.cell_join
            return tuple(
                join.join(self._fmt(c) for c in row) for row in self._raw_rows
            )
        if not self._raw_rows and self.form.grid_cap is None:
            return ()
        text = self.grid_text
        if self.form.grid_cap is not None:
            text = text[: self.form.grid_cap]
        return tuple(text.split("\n"))

    @property
    def flat_text(self) -> str:
        """The flattened grid: non-empty cells, normalized as one text."""
        return normalize_text(
            " ".join(
                cell for row in self._raw_rows for cell in row if cell.strip()
            )
        )

    # -- derived surfaces -------------------------------------------------

    @property
    def stub_low(self) -> tuple[str, ...]:
        """Every row's first cell, lowercased."""
        return stub_low(self._rows)

    @property
    def stubs(self) -> tuple[str, ...]:
        """The stub labels under the form's stub form."""
        form = self.form.stub_form
        if form == STUB_STRIP_LOWER:
            return tuple(
                (row[0] if row else "").strip().lower() for row in self._rows
            )
        if form == STUB_CREDIT:
            return tuple(
                stub_label(row[0])
                for row in self._raw_rows
                if row and str(row[0]).strip()
            )
        if form == STUB_RAW_FIRST:
            return tuple(stub for stub in self.raw_stubs if stub)
        if form == STUB_NORMALIZED:
            return self._geo_stubs
        return stub_low(self._rows)

    @property
    def raw_stubs(self) -> tuple[str, ...]:
        """Every row's first cell as carried (packet stub form)."""
        return tuple(row[0] if row else "" for row in self._rows)

    @property
    def first_cells(self) -> tuple[str, ...]:
        """The first cell of every non-empty row."""
        return tuple(row[0] for row in self._rows if row)

    @property
    def stub_text(self) -> str:
        """The stub surface as one text, under the form's stub join."""
        if self.form.assembly == ASSEMBLY_TYPED:
            return normalize_text(
                " ".join(label for label in self._typed_labels if label)
            )
        if self.form.stub_join == " | ":
            return " | ".join(self.first_cells)
        return stub_text(self._rows)

    @property
    def header_text(self) -> str:
        """The header surface as one text, under the header form."""
        if self.form.header == HDR_FIRST_2:
            return " | ".join(cell for row in self._rows[:2] for cell in row)
        if self.form.header == HDR_NONE:
            return ""
        return header_text(self._rows)

    @property
    def headers(self) -> tuple[str, ...]:
        """The header cells under the header form (lines or zone)."""
        if self.form.header == HDR_LINES_3:
            return tuple(cell for row in self._rows[:3] for cell in row)
        if self.form.header == HDR_ZONE:
            return self._geo_headers
        return ()

    @property
    def all_text(self) -> str:
        """Every cell of every row as one lowercased text."""
        return all_text(self._rows)

    @property
    def table_norml(self) -> str:
        """The packet table surface under the NORML form."""
        return norml(self.table_text)

    @property
    def all_norml(self) -> str:
        """Table, caption, and prose as one NORML surface."""
        return norml(
            self.table_text
            + " "
            + " ".join(self.caption_stack)
            + " "
            + (self._prose_before or "")
        )

    @property
    def caption_text(self) -> str:
        """The caption surface under the form's caption form."""
        joined = " ".join(self.caption_stack)
        if self.form.caption == CAP_STACK_LOWER:
            return joined.lower()
        if self.form.caption == CAP_NORML:
            return norml(joined)
        if self.form.caption == CAP_NORMALIZE:
            return normalize_text(joined)
        if self.form.caption == CAP_NONE:
            return ""
        return joined

    @property
    def lead(self) -> str:
        """The lead prose surface under the form's lead form."""
        if self.form.lead == LEAD_LOWER:
            return (self._prose_before or "").lower()
        if self.form.lead == LEAD_RAW:
            return self._prose_before
        if self.form.lead == LEAD_NORMALIZE:
            return normalize_text(self._prose_before or "")
        if self.form.lead == LEAD_FIRST_CELL:
            for row in self._raw_rows:
                for cell in row:
                    if cell.strip():
                        return cell.strip()
            return ""
        return ""

    @property
    def prose(self) -> str:
        """The prose surface: capped per the form, then its form."""
        base = self._prose_before
        if self.form.prose_cap is not None:
            base = (base or "")[-self.form.prose_cap :]
        if self.form.prose_form == "lower":
            return (base or "").lower()
        if self.form.prose_form == "norml":
            return norml(base)
        if self.form.prose_form == "normalize":
            return normalize_text(base or "")
        return base

    @property
    def prose_after(self) -> str:
        """The prose-after surface under the form's after form."""
        if self.form.prose_after == AFTER_LOWER:
            return (self._prose_after or "").lower()
        return ""

    @property
    def drawn(self) -> str:
        """The drawn surface: caption over the grid, lowered."""
        return drawn_text(self.caption_stack, self.grid_text)

    @property
    def head_line(self) -> str:
        """The first non-empty row joined, lowered (credit's form)."""
        return head_line(self._raw_rows)

    @property
    def note_text(self) -> str:
        """The note label and title as one normalized text."""
        if not self._note:
            return ""
        return normalize_text(
            " ".join(
                part for part in (self._note.label, self._note.title) if part
            )
        )

    @property
    def row_labels(self) -> tuple[str, ...]:
        """Each row's first surviving cell (the refusal label form)."""
        return tuple(row[0] if row else "" for row in self._rows)

    @property
    def row_texts(self) -> tuple[str, ...]:
        """Each row's surviving cells as one text."""
        return tuple(" ".join(row) for row in self._rows)

    @property
    def cell_count(self) -> int:
        """The assembled rows' total cell count."""
        return sum(len(row) for row in self._rows)

    @property
    def framing(self) -> tuple[str, str, str, str]:
        """The cascade framing: caption, notehead, lead title, leadin."""
        return self._framing or ("", "", "", "")

    @property
    def grid(self) -> tuple[str, ...]:
        """The cascade grid cells (flattened, normalized)."""
        return self._geo_grid

    # -- year sets (C3) ---------------------------------------------------

    def _zone_surface(self, zone: str) -> str:
        if zone == "stub":
            return self.stub_text
        if zone == "header":
            return self.header_text
        if zone == "flat":
            return self.flat_text
        return self.all_text

    def year_tokens(self, zones: tuple[str, ...] | None = None) -> frozenset:
        """Distinct year tokens over the form's zones (P14/C3)."""
        zones = self.form.year_zones if zones is None else zones
        text = " ".join(self._zone_surface(zone) for zone in zones)
        return frozenset(YEAR_TOKEN_SEARCH_RE.findall(text))

    def year_count(self, zones: tuple[str, ...] | None = None) -> int:
        """The distinct year-token count over the form's zones."""
        return len(self.year_tokens(zones))


# The family form rows (P1–P14 as data, one per construction).
LEASE_FORM = SeatTextForm(
    caption=CAP_STACK_LOWER, lead=LEAD_LOWER, year_zones=("stub", "header")
)
PPE_FORM = SeatTextForm(lead=LEAD_LOWER)
EPS_FORM = SeatTextForm(
    caption=CAP_STACK_LOWER, lead=LEAD_LOWER, prose_after=AFTER_LOWER
)
STOCK_COMP_FORM = SeatTextForm(normalizer=NORM_STRIP, lead=LEAD_RAW)
INVENTORY_FORM = SeatTextForm(
    normalizer=NORM_STRIP,
    trailing=TRAIL_KEEP,
    empty_rows=EMPTY_KEEP,
    stub_form=STUB_STRIP_LOWER,
)
ARO_FORM = SeatTextForm(
    assembly=ASSEMBLY_LINE, normalizer=NORM_STR, caption=CAP_STACK
)
CREDIT_FORM = SeatTextForm(
    assembly=ASSEMBLY_LINE,
    normalizer=NORM_RAW,
    cell_join="|",
    caption=CAP_STACK,
    prose_form="lower",
    stub_form=STUB_CREDIT,
)
WARRANTY_FORM = SeatTextForm(
    assembly=ASSEMBLY_LINE,
    normalizer=NORM_STR,
    caption=CAP_STACK,
    prose_cap=6000,
    grid_cap=6000,
    line_split=True,
    envelope=("filing_year",),
)
RESTRUCTURING_FORM = SeatTextForm(
    assembly=ASSEMBLY_LINE,
    normalizer=NORM_STR,
    caption=CAP_STACK,
    prose_cap=6000,
    grid_cap=6000,
    line_split=True,
    envelope=("note_title",),
)
DERIVATIVES_FORM = SeatTextForm(
    assembly=ASSEMBLY_CASCADE,
    normalizer=NORM_TEXT,
    header=HDR_ZONE,
    surface=SURF_GEOMETRY,
    stub_form=STUB_NORMALIZED,
)
EPS_REFUSAL_FORM = SeatTextForm(
    normalizer=NORM_TEXT,
    trailing=TRAIL_SKIP,
    empty_rows=EMPTY_KEEP,
    caption=CAP_NORMALIZE,
    prose_form="normalize",
    envelope=("note",),
)
LABOR_FORM = SeatTextForm(
    normalizer=NORM_CLEAN,
    trailing=TRAIL_KEEP,
    header=HDR_FIRST_2,
    lead=LEAD_FIRST_CELL,
    stub_join=" | ",
    envelope=("cell_count",),
)
TAX_FORM = SeatTextForm(
    assembly=ASSEMBLY_TYPED, lead=LEAD_NORMALIZE, surface=SURF_TYPED_LABELS
)
CORE_FORM_FORM = SeatTextForm(
    assembly=ASSEMBLY_PACKET,
    normalizer=NORM_NORML,
    empty_rows=EMPTY_KEEP,
    caption=CAP_NORML,
    prose_form="norml",
    surface=SURF_TABLE_TEXT,
)
FORM_SEPARATION_FORM = SeatTextForm(
    assembly=ASSEMBLY_PACKET,
    normalizer=NORM_STRIP,
    cell_join="|",
    caption=CAP_NONE,
    header=HDR_LINES_3,
    stub_form=STUB_RAW_FIRST,
    surface=SURF_TABLE_TEXT,
)
ROLLFORWARD_FORM = SeatTextForm(
    assembly=ASSEMBLY_PACKET,
    normalizer=NORM_RAW,
    caption=CAP_STACK,
    surface=SURF_TABLE_TEXT,
)
ADMISSION_FORM = SeatTextForm(
    normalizer=NORM_RAW,
    caption=CAP_STACK,
    prose_cap=700,
    prose_form="normalize",
    year_zones=("flat",),
)

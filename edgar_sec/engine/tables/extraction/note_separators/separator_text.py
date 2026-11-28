"""Shared separator-text construction for the note separators.

One construction for the family separator texts: assembly, stub
extraction, and the step/purity reads, with each family's priced
divergences carried as parameters of the form, never unified.
"""

from __future__ import annotations

from dataclasses import dataclass

from edgar_sec.foundation.text.date_patterns import YEAR_TOKEN_SEARCH_RE
from edgar_sec.foundation.text.patterns import RE_WHITESPACE

__all__ = [
    "ROW_ANY_NONEMPTY",
    "ROW_KEEP_LINES",
    "ROW_POP_TRAILING",
    "ROW_RAW_LINES",
    "SeparatorText",
    "SeparatorTextForm",
    "block_purity_ratio",
    "column_mass_shares",
    "drawn_text",
    "first_nonempty",
    "join_rows",
    "mass_count",
    "norm_cell",
    "normalized_stubs",
    "purity_ratio",
    "split_rows",
    "stub_cells",
    "stub_header_text",
    "stub_phrases",
    "distinct_year_span",
]

# Row forms: how grid lines become rows of cells.
ROW_ANY_NONEMPTY = "any_nonempty"
ROW_KEEP_LINES = "keep_lines"
ROW_POP_TRAILING = "pop_trailing"
ROW_RAW_LINES = "raw_lines"


def norm_cell(cell) -> str:
    """One cell normalized: whitespace collapsed, stripped, lowered."""
    return RE_WHITESPACE.sub(" ", str(cell).strip().lower())


def split_rows(table_text: str, form: str) -> list[list[str]]:
    """Grid rows from table text under one family's row form."""
    if form == ROW_RAW_LINES:
        return []
    rows = []
    for ln in (table_text or "").split("\n"):
        if form == ROW_KEEP_LINES and not ln.strip():
            continue
        cells = [c.strip() for c in ln.split("|")]
        if form == ROW_POP_TRAILING:
            if not ln.strip():
                continue
            while cells and cells[-1] == "":
                cells.pop()
        if form == ROW_KEEP_LINES:
            rows.append(cells)
        elif any(cells):
            rows.append(cells)
    return rows


def join_rows(rows, cell_join: str) -> str:
    """Table text from raw context rows under the family's join."""
    return "\n".join(cell_join.join(str(c) for c in row) for row in rows)


def first_nonempty(cells) -> str:
    """The first non-empty cell of a row, or empty."""
    return next((c for c in cells if c), "")


def stub_phrases(rows, normalize) -> list[str]:
    """Normalized first-non-empty-cell phrases, one per row."""
    return [normalize(first_nonempty(cells)) for cells in rows]


def normalized_stubs(table_text: str, normalize) -> tuple[str, ...]:
    """First surviving normalized cell per line (credit's stub form:
    empty normalized cells drop before the first is taken)."""
    stubs = []
    for ln in (table_text or "").split("\n"):
        cells = [c for c in (normalize(c) for c in ln.split("|")) if c]
        if cells:
            stubs.append(cells[0])
    return tuple(stubs)


def drawn_text(caption_stack, table_text: str) -> str:
    """The drawn surface: caption words over the grid, lowered."""
    return (" ".join(caption_stack) + " \n " + (table_text or "")).lower()


def stub_cells(rows, *, scope: str) -> list[str]:
    """Stub cells under a row scope: "body" reads rows[1:] first
    cells (header excluded); "all" reads every row's first cell."""
    scoped = rows[1:] if scope == "body" else rows
    return [r[0] for r in scoped if r and r[0].strip()]


def stub_header_text(rows) -> str:
    """The stub + header surface: stub cells joined, then the
    header row joined (lease's year-span surface)."""
    stubs = " ".join(r[0] for r in rows if r and r[0])
    header = " ".join(rows[0]) if rows else ""
    return stubs + " " + header


def distinct_year_span(surface_text: str) -> int:
    """Distinct year tokens over one priced surface; the surface
    itself (stub+header vs whole grid text) is the parameter."""
    return len(set(YEAR_TOKEN_SEARCH_RE.findall(surface_text)))


def purity_ratio(cells, is_good) -> float | None:
    """Good cells over the given cells; None when there are none.
    The denominator is the caller's cell set (R1's parameter)."""
    if not cells:
        return None
    return sum(1 for cell in cells if is_good(cell)) / len(cells)


def block_purity_ratio(cells, is_step, is_total) -> float | None:
    """Step/total cells over the first-to-last-step block slice
    of the cells (R1's block denominator form)."""
    steps = [i for i, cell in enumerate(cells) if is_step(cell)]
    if not steps:
        return None
    block = cells[steps[0] : steps[-1] + 1]
    good = sum(1 for cell in block if is_step(cell) or is_total(cell))
    return good / len(block)


def mass_count(cells, matches) -> int:
    """Count of cells matching (R3's count form of the step read)."""
    return sum(1 for cell in cells if matches(cell))


def column_mass_shares(rows, *, value_of, named_re, year_re):
    """(named, largest foreign) numeric mass shares over
    instrument-named columns (R4): the foreign numerator is the
    largest single foreign column; unnamed, total, and year
    columns are excluded from the denominator entirely."""
    data_start = next(
        (
            i
            for i, row in enumerate(rows)
            if sum(1 for c in row[1:] if value_of(c) is not None) >= 2
        ),
        None,
    )
    if data_start is None or data_start == 0:
        return None
    ncols = max(len(r) for r in rows)
    headers = [
        " ".join(
            str(rows[i][j])
            for i in range(data_start)
            if j < len(rows[i]) and str(rows[i][j]).strip()
        )
        for j in range(ncols)
    ]
    named_mass = foreign_mass = 0.0
    foreign_max = 0.0
    named = 0
    for j in range(1, ncols):
        header = headers[j].strip()
        if not header or header.lower() == "total":
            continue
        if year_re.search(header) and not named_re.search(header):
            continue
        mass = sum(
            abs(v)
            for row in rows[data_start:]
            if j < len(row) and (v := value_of(str(row[j]))) is not None
        )
        if mass <= 0:
            continue
        named += 1
        if named_re.search(header):
            named_mass += mass
        else:
            foreign_mass += mass
            foreign_max = max(foreign_max, mass)
    total = named_mass + foreign_mass
    if not named or total <= 0 or named_mass <= 0 or foreign_mass <= 0:
        return None
    return named_mass / total, foreign_max / total


@dataclass(frozen=True)
class SeparatorTextForm:
    """One family's priced assembly form, carried as data: the
    cell join, the row form, the caption carriage, prose_before."""

    cell_join: str = " | "
    row_form: str = ROW_ANY_NONEMPTY
    caption: str = "none"
    prose_before: bool = False


class SeparatorText:
    """One table's separator surfaces under a family's form:
    table text, caption stack, prose_before, and grid rows."""

    def __init__(
        self,
        table_text: str = "",
        caption_stack=(),
        prose_before: str = "",
        *,
        form: SeparatorTextForm,
    ):
        self.form = form
        self.table_text = table_text or ""
        if form.caption == "list":
            self.caption_stack = list(caption_stack or [])
        elif form.caption == "tuple":
            self.caption_stack = tuple(caption_stack or ())
        else:
            self.caption_stack = ()
        self.prose_before = (prose_before or "") if form.prose_before else ""
        self.rows = split_rows(self.table_text, form.row_form)

    @classmethod
    def from_rows(cls, rows, caption_stack=(), prose_before="", *, form):
        """Surfaces from raw context rows (production surface)."""
        return cls(
            join_rows(rows, form.cell_join), caption_stack, prose_before, form=form
        )

    @classmethod
    def from_packet(cls, packet, *, form):
        """Surfaces from a census packet (priced population)."""
        return cls(
            packet.get("table_text") or "",
            packet.get("caption_stack") or (),
            packet.get("prose_before") or "",
            form=form,
        )

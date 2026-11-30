"""Fixed-width columnar Table I/II recovery for ASCII Form 144 filings."""

from __future__ import annotations

import re

from edgar_sec.engine.forms.common.tables.tables import (
    is_horizontal_rule_line,
    strip_markup_tags,
)
from edgar_sec.engine.forms.common.values.none_markers import (
    FORM144_SECURITY_NONE_MARKERS,
)
from edgar_sec.engine.forms.form144.patterns import is_form144_instruction_line
from edgar_sec.engine.tables.numeric_cells import is_numeric_cell
from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.foundation.text.date_patterns import FULL_DATE_ANY_RE, NUMERIC_DATE_RE
from edgar_sec.foundation.text.dates import parse_date

TABLE_I_HEADING_RE = re.compile(r"^\s*table\s+i\b(?!i)", re.IGNORECASE)
TABLE_II_HEADING_RE = re.compile(r"^\s*table\s+ii\b", re.IGNORECASE)
REMARKS_HEADING_RE = re.compile(r"^\s*remarks\b", re.IGNORECASE)


DASH_RUN_RE = re.compile(r"-{3,}")
MARKER_RE = re.compile(r"<[SC]>")
_MULTI_SPACE_SPLIT_RE = re.compile(r"(\s{2,})")
_TAG_RE = re.compile(r"</?[A-Za-z]+(?:\s+[^>]*)?>")
INSTRUCTIONS_START_RE = re.compile(r"^\s*instructions?\b", re.IGNORECASE)


def deframe_line(line: str) -> str:
    """Remove one pipe frame ('| ... |') from an SGML text-table line."""
    stripped = line.strip()
    if len(stripped) > 1 and stripped.startswith("|") and stripped.endswith("|"):
        return stripped[1:-1]
    return line


def _detag(text: str) -> str:
    """Remove markup tags without disturbing column positions."""
    return _TAG_RE.sub(" ", text) if "<" in text else text


_T1_FRAGMENTS = (
    "title of",
    "date you",
    "nature of",
    "from whom",
    "amount of",
    "date of payment",
    "nature of payment",
)
_T2_FRAGMENTS = (
    "title of",
    "of seller",
    "date of sale",
    "amount of",
    "gross proceeds",
)


def columnar_field(header: str, kind: str) -> str | None:
    h = " ".join(header.lower().split())
    if kind == "table_i":
        if "from whom acquired" in h or "whom acquired" in h:
            return "donor_or_seller_name"
        if "nature of acquisition" in h:
            return "nature_of_acquisition"
        if "amount of" in h and ("acquired" in h or "securities" in h):
            return "amount_acquired"
        if "date of payment" in h:
            return "payment_date"
        if "nature of payment" in h:
            return "nature_of_payment"
        if "you acquired" in h or "date acquired" in h or "date you" in h:
            return "acquired_date"
        if "title of" in h:
            return "class_title"
        if "nature of" in h and "payment" in h:
            return "nature_of_payment"
        if h == "date of":
            return "payment_date"
        return None
    if "name and address of seller" in h or "of seller" in h:
        return "seller_name"
    if "gross proceeds" in h:
        return "gross_proceeds"
    if "date of sale" in h:
        return "sale_date"
    if "amount of" in h and "sold" in h:
        return "amount_sold"
    if "title of" in h and "sold" in h:
        return "class_title"
    return None


_HEADER_WORDS = frozenset(
    "title of the class date you acquired nature acquisition transaction "
    "name person from whom if gift also give donor amount securities "
    "payment sold seller address gross proceeds sale past months".split()
)


def is_header_continuation(cell: str) -> bool:
    """Tell a wrapped header-label fragment from a displaced data value."""
    words = [w.strip("(),.") for w in cell.lower().split()]
    words = [w for w in words if len(w) > 1]
    return bool(words) and all(w in _HEADER_WORDS for w in words)


def _header_token_spans(line: str) -> list[tuple[int, int | None]] | None:
    """Column starts from a header line's own multi-space-separated tokens."""
    starts: list[int] = []
    pos = 0
    for part in _MULTI_SPACE_SPLIT_RE.split(line):
        if part.strip():
            starts.append(pos)
        pos += len(part)
    if len(starts) < 3:
        return None
    return [
        (s, starts[i + 1] if i + 1 < len(starts) else None)
        for i, s in enumerate(starts)
    ]


def _refine_spans(
    spans: list[tuple[int, int | None]], data_lines: list[str]
) -> list[tuple[int, int | None]]:
    """Shift a boundary left when every data row cuts a word at it."""
    refined: list[tuple[int, int | None]] = []
    for start, end in spans:
        s = start
        for _ in range(3):
            if s <= 1:
                break
            probe = [line for line in data_lines if len(line) > s and line.strip()]
            if not probe or not all(
                line[s - 1] != " " and line[s] != " " for line in probe
            ):
                break
            s -= 1
        refined.append((s, end))
    # Keep span ends consistent with the (possibly shifted) next starts.
    return [
        (s, refined[i + 1][0] if i + 1 < len(refined) else None)
        for i, (s, _e) in enumerate(refined)
    ]


def fragment_count(text: str, kind: str) -> int:
    fragments = _T1_FRAGMENTS if kind == "table_i" else _T2_FRAGMENTS
    lower = text.lower()
    return sum(1 for fragment in fragments if fragment in lower)


def cell_has_anchor(text: str) -> bool:
    return bool(
        parse_date(text) is not None
        or NUMERIC_DATE_RE.search(text)
        or FULL_DATE_ANY_RE.search(text)
        or is_numeric_cell(text)
    )


def row_looks_like_data(cells: list[str]) -> bool:
    return any(cell_has_anchor(cell) for cell in cells if cell.strip())


def _gutter_spans(texts: list[str]) -> list[tuple[int, int | None]] | None:
    width = max((len(t) for t in texts), default=0)
    if width < 12:
        return None
    gutter = [
        all(pos >= len(t) or t[pos] == " " for t in texts if t.strip())
        for pos in range(width)
    ]
    spans: list[tuple[int, int | None]] = []
    pos = 0
    while pos < width:
        if gutter[pos]:
            pos += 1
            continue
        end = pos
        while end < width and not gutter[end]:
            end += 1
        if end - pos >= 2:
            spans.append((pos, end))
        pos = end
    if len(spans) < 3:
        return None
    return [
        (start, spans[i + 1][0] if i + 1 < len(spans) else None)
        for i, (start, _end) in enumerate(spans)
    ]


def _slice_cells(text: str, spans: list[tuple[int, int | None]]) -> list[str]:
    return [
        strip_markup_tags(text[start:end] if end is not None else text[start:])
        for start, end in spans
    ]


def _explicit_spans(
    items: list[tuple[str, str]],
) -> list[tuple[int, int | None]] | None:
    """Column spans from a dash-segment line or an <S>/<C> marker line."""
    for tag, raw in items:
        if tag == "dashes":
            runs = list(DASH_RUN_RE.finditer(raw))
            return [
                (m.start(), runs[i + 1].start() if i + 1 < len(runs) else None)
                for i, m in enumerate(runs)
            ]
    for tag, raw in items:
        if tag == "markers":
            starts = [m.start() for m in MARKER_RE.finditer(raw)]
            return [
                (s, starts[i + 1] if i + 1 < len(starts) else None)
                for i, s in enumerate(starts)
            ]
    return None


def _header_block_start(header_lines: list[str], kind: str) -> int | None:
    """Index of the first header line carrying at least two label fragments."""
    for i, line in enumerate(header_lines):
        if fragment_count(line, kind) >= 2:
            return i
    return None


def _header_field_order(header_lines: list[str], kind: str) -> list[str]:
    """The segment's fields in left-to-right order, from its header block."""
    start = _header_block_start(header_lines, kind)
    if start is None:
        return []
    block = header_lines[start:]
    spans = _header_token_spans(block[0])
    if not spans:
        return []
    order: list[str] = []
    for col in range(len(spans)):
        header_text = " ".join(
            row[col]
            for row in (_slice_cells(line, spans) for line in block)
            if col < len(row) and row[col]
        )
        mapped = columnar_field(header_text, kind)
        if mapped is not None and mapped not in order:
            order.append(mapped)
    return order


_CONNECTOR_CELL_ALT = build_alternation(
    ("through", "to", "and", "-", "–", "—"), auto_escape=True
)
_CONNECTOR_CELL_RE = re.compile(rf"^(?:{_CONNECTOR_CELL_ALT})$", re.IGNORECASE)


def _drop_connector_spans(
    spans: list[tuple[int, int | None]], data_lines: list[str]
) -> list[tuple[int, int | None]]:
    """Fold a column holding only date-range connectors into its neighbour."""
    rows = [_slice_cells(line, spans) for line in data_lines]
    keep: list[int] = []
    for col in range(len(spans)):
        cells = [row[col].strip() for row in rows if row[col].strip()]
        if col > 0 and cells and all(_CONNECTOR_CELL_RE.match(cell) for cell in cells):
            continue
        keep.append(col)
    if len(keep) == len(spans):
        return spans
    starts = [spans[k][0] for k in keep]
    return [
        (s, starts[i + 1] if i + 1 < len(starts) else None)
        for i, s in enumerate(starts)
    ]


def _group_records(
    data_rows: list[list[str]], fields: dict[int, str], kind: str
) -> list[dict[int, str]]:
    """Merge wrapped physical rows into logical records."""
    inverse = {name: col for col, name in fields.items()}
    date_col = inverse.get("acquired_date" if kind == "table_i" else "sale_date")
    amount_col = inverse.get("amount_acquired" if kind == "table_i" else "amount_sold")
    records: list[dict[int, str]] = []
    current: dict[int, str] | None = None
    current_anchored = False
    for row in data_rows:
        if not any(cell.strip() for cell in row):
            continue
        if all(
            cell.strip().lower() in FORM144_SECURITY_NONE_MARKERS
            for cell in row
            if cell.strip()
        ):
            continue
        anchored = (
            date_col is not None
            and date_col < len(row)
            and bool(row[date_col])
            and cell_has_anchor(row[date_col])
        ) or (
            amount_col is not None
            and amount_col < len(row)
            and bool(row[amount_col])
            and is_numeric_cell(row[amount_col])
        )
        range_open = (
            date_col is not None
            and current is not None
            and current.get(date_col, "")
            .rstrip()
            .lower()
            .endswith(("through", " to", "-"))
        )
        if (
            current is not None
            and row[0].strip()
            and anchored
            and current_anchored
            and not range_open
        ):
            records.append(current)
            current = None
            current_anchored = False
        if current is None:
            current = {col: "" for col in fields}
        for col, name in fields.items():
            if col >= len(row):
                continue
            value = row[col].strip()
            if not value:
                continue
            if name == "seller_name" and current[col]:
                current[col] = f"{current[col]}\n{value}"
            elif current[col]:
                current[col] = f"{current[col]} {value}"
            else:
                current[col] = value
        current_anchored = current_anchored or anchored
    if current is not None:
        records.append(current)
    return records


def _place_displaced(
    records: list[dict[int, str]],
    fields: dict[int, str],
    pre_rows: list[list[str]],
) -> None:
    """Place values printed on their own line above the first data row."""
    if not records:
        return
    for pre in reversed(pre_rows):
        if sum(1 for cell in pre if cell.strip()) != 1:
            continue
        col = next(i for i, cell in enumerate(pre) if cell.strip())
        value = pre[col].strip()
        if col in fields and not records[0].get(col):
            records[0][col] = value
            continue
        empty = [c for c in fields if not records[0].get(c)]
        if len(empty) == 1:
            records[0][empty[0]] = value


def finish_segment(
    data_rows: list[list[str]],
    pre_rows: list[list[str]],
    fields: dict[int, str],
    kind: str,
) -> tuple[list[dict[str, str]], set[str]]:
    field_names = set(fields.values())
    anchors = (
        {"acquired_date", "amount_acquired"}
        if kind == "table_i"
        else {"sale_date", "amount_sold"}
    )
    if not anchors & field_names:
        return [], field_names
    records = _group_records(data_rows, fields, kind)
    _place_displaced(records, fields, pre_rows)
    return [
        {fields[col]: value for col, value in record.items() if value}
        for record in records
    ], field_names


def _parse_columnar_segment(
    items: list[tuple[str, str]], kind: str
) -> tuple[list[dict[str, str]], set[str]]:
    texts = [strip_markup_tags(raw) for tag, raw in items if tag == "text"]
    if not texts:
        return [], set()
    spans = _explicit_spans(items)
    if spans is not None and len(spans) >= 3:
        source = [raw for tag, raw in items if tag == "text"]
        rows = [_slice_cells(line, spans) for line in source]
        data_start = next(
            (i for i, row in enumerate(rows) if row_looks_like_data(row)),
            len(rows),
        )
        if data_start >= len(rows):
            return [], set()
        refined = _refine_spans(spans, source[data_start:])
        if refined != spans:
            spans = refined
            rows = [_slice_cells(line, spans) for line in source]
        header_rows = [
            row
            for row in rows[:data_start]
            if fragment_count(" ".join(row), kind) >= 1
            or sum(1 for cell in row if cell.strip()) >= 2
            or any(is_header_continuation(cell) for cell in row if cell.strip())
        ]
        pre_rows = [
            row
            for row in rows[:data_start]
            if fragment_count(" ".join(row), kind) < 1
            and sum(1 for cell in row if cell.strip()) < 2
            and not any(is_header_continuation(cell) for cell in row if cell.strip())
        ]
        if not header_rows:
            return [], set()
        fields: dict[int, str] = {}
        for col in range(len(spans)):
            header_text = " ".join(row[col] for row in header_rows if row[col])
            mapped = columnar_field(header_text, kind)
            if mapped is not None:
                fields[col] = mapped
        return finish_segment(rows[data_start:], pre_rows, fields, kind)
    # Pure-space layout: the header block and the data block carry
    # different column geometries, so take the field order from the
    # header and the slicing from the data lines' own gutters. Geometry
    # uses position-preserving detagged lines, never stripped texts.
    plain = [_detag(raw) for tag, raw in items if tag == "text"]
    data_start = next(
        (i for i, text in enumerate(plain) if row_looks_like_data([text])),
        len(plain),
    )
    if data_start >= len(plain):
        return [], set()
    header_lines, data_lines = plain[:data_start], plain[data_start:]
    field_order = _header_field_order(header_lines, kind)
    if not field_order:
        return [], set()
    data_spans = _gutter_spans(data_lines)
    if data_spans is None:
        block_start = _header_block_start(header_lines, kind)
        data_spans = (
            _header_token_spans(header_lines[block_start])
            if block_start is not None
            else None
        )
    if not data_spans:
        return [], set()
    data_spans = _drop_connector_spans(data_spans, data_lines)
    fields = {col: name for col, name in enumerate(field_order)}
    data_rows = [_slice_cells(line, data_spans) for line in data_lines]
    pre_rows = [
        row
        for row in (_slice_cells(line, data_spans) for line in header_lines)
        if fragment_count(" ".join(row), kind) < 1
        and sum(1 for cell in row if cell.strip()) == 1
        and not any(is_header_continuation(cell) for cell in row if cell.strip())
    ]
    return finish_segment(data_rows, pre_rows, fields, kind)


def extract_columnar_table(lines: list[str], kind: str) -> list[dict[str, str]]:
    """Recover a Table I/II printed as a fixed-width columnar block."""
    heading_re = TABLE_I_HEADING_RE if kind == "table_i" else TABLE_II_HEADING_RE
    stops = (
        (TABLE_II_HEADING_RE, REMARKS_HEADING_RE, INSTRUCTIONS_START_RE)
        if kind == "table_i"
        else (REMARKS_HEADING_RE, INSTRUCTIONS_START_RE)
    )
    start = next(
        (
            i
            for i, raw in enumerate(lines)
            if heading_re.search(strip_markup_tags(deframe_line(raw)))
        ),
        None,
    )
    if start is None:
        return []
    region = lines[start + 1 : start + 161]
    framed = 0
    for raw in region:
        stripped_region = strip_markup_tags(raw)
        if any(rx.search(stripped_region) for rx in stops):
            break
        if raw.count("|") >= 4:
            framed += 1
    if framed >= 3:
        return []
    items: list[tuple[str, str]] = []
    for raw in (deframe_line(line) for line in region):
        stripped = strip_markup_tags(raw)
        if any(rx.search(stripped) for rx in stops):
            break
        if MARKER_RE.search(raw) and len(stripped) < 8:
            # A marker row strips to nothing: classify it before the
            # empty-line skip can discard it.
            items.append(("markers", raw))
            continue
        if not stripped:
            continue
        if is_form144_instruction_line(stripped) or stripped.lower().startswith(
            "furnish"
        ):
            continue
        dash_runs = DASH_RUN_RE.findall(stripped)
        if len(dash_runs) >= 3 and set(stripped) <= set("- "):
            items.append(("dashes", raw))
        elif is_horizontal_rule_line(stripped):
            continue
        else:
            items.append(("text", raw))
    segments: list[list[tuple[str, str]]] = [[]]
    segment_has_data = False
    for tag, raw in items:
        stripped = strip_markup_tags(raw)
        if tag in ("dashes", "markers") and segment_has_data:
            segments.append([(tag, raw)])
            segment_has_data = False
            continue
        if tag == "text" and segment_has_data and fragment_count(stripped, kind) >= 2:
            segments.append([(tag, raw)])
            segment_has_data = False
            continue
        if tag == "text" and row_looks_like_data([stripped]):
            segment_has_data = True
        segments[-1].append((tag, raw))

    base: list[dict[str, str]] | None = None
    base_fields: set[str] = set()
    for segment in segments:
        records, field_names = _parse_columnar_segment(segment, kind)
        if not records:
            continue
        if base is None:
            if "class_title" not in field_names:
                continue
            base, base_fields = records, field_names
            continue
        if "class_title" in field_names and "class_title" in base_fields:
            base.extend(records)
            base_fields |= field_names
            continue
        for idx, record in enumerate(records):
            if idx < len(base):
                for key, value in record.items():
                    if not base[idx].get(key):
                        base[idx][key] = value
            else:
                base.append(record)
        base_fields |= field_names
    return base or []


__all__ = [
    "REMARKS_HEADING_RE",
    "TABLE_I_HEADING_RE",
    "TABLE_II_HEADING_RE",
    "extract_columnar_table",
]

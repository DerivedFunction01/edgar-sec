"""Sequential-layout Table I/II recovery for ASCII Form 144 filings."""

from __future__ import annotations

import re

from edgar_sec.engine.forms.common.tables.tables import (
    is_horizontal_rule_line,
    strip_markup_tags,
)
from edgar_sec.engine.forms.common.values.none_markers import (
    FORM144_SECURITY_NONE_MARKERS,
)
from edgar_sec.engine.forms.form144.ascii_tables import (
    REMARKS_HEADING_RE,
    TABLE_I_HEADING_RE,
    TABLE_II_HEADING_RE,
    INSTRUCTIONS_START_RE,
    MARKER_RE,
    DASH_RUN_RE,
    cell_has_anchor,
    columnar_field,
    deframe_line,
    finish_segment,
    fragment_count,
    is_header_continuation,
    row_looks_like_data,
)
from edgar_sec.engine.forms.form144.patterns import is_form144_instruction_line
from edgar_sec.engine.tables.numeric_cells import is_numeric_cell

LINE_NUMBER_PREFIX_RE = re.compile(r"^\s*\d{1,4}:\s+")


def extract_pipe_table(lines: list[str], kind: str) -> list[dict[str, str]]:
    """Recover a Table I/II printed as a pipe-framed SGML text table."""
    heading_re = TABLE_I_HEADING_RE if kind == "table_i" else TABLE_II_HEADING_RE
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
    return _pipe_framed_rows(lines[start + 1 : start + 161], kind) or []


def _pipe_framed_rows(lines: list[str], kind: str) -> list[dict[str, str]] | None:
    """Parse a pipe-framed SGML text table by splitting lines on '|'.

    Returns None when the region is not pipe-framed, so the caller
    falls through to the geometry paths.
    """
    stops = (
        (TABLE_II_HEADING_RE, REMARKS_HEADING_RE, INSTRUCTIONS_START_RE)
        if kind == "table_i"
        else (REMARKS_HEADING_RE, INSTRUCTIONS_START_RE)
    )
    region: list[str] = []
    for raw in lines:
        stripped = strip_markup_tags(raw)
        if any(rx.search(stripped) for rx in stops):
            break
        region.append(raw)
    framed = sum(1 for raw in region if raw.count("|") >= 4)
    if framed < 3:
        return None
    rows: list[list[str]] = []
    for raw in region:
        stripped = strip_markup_tags(raw)
        if not stripped or is_form144_instruction_line(stripped):
            continue
        if stripped.lower().startswith("furnish"):
            continue
        if "|" not in raw:
            continue
        cells = [
            strip_markup_tags(cell).strip()
            for cell in raw.strip().strip("|").split("|")
        ]
        if all(not cell or DASH_RUN_RE.fullmatch(cell) for cell in cells):
            continue
        rows.append(cells)
    data_start = next(
        (i for i, row in enumerate(rows) if row_looks_like_data(row)),
        len(rows),
    )
    if data_start >= len(rows):
        return []
    fields: dict[int, str] = {}
    width = max(len(row) for row in rows)
    for col in range(width):
        header_text = " ".join(
            row[col] for row in rows[:data_start] if col < len(row) and row[col]
        )
        mapped = columnar_field(header_text, kind)
        if mapped is not None:
            fields[col] = mapped
    records, _names = finish_segment(rows[data_start:], rows[:data_start], fields, kind)
    return records


_CANONICAL_ORDER = {
    "table_i": (
        "class_title",
        "acquired_date",
        "nature_of_acquisition",
        "donor_or_seller_name",
        "amount_acquired",
        "payment_date",
        "nature_of_payment",
    ),
    "table_ii": (
        "seller_name",
        "class_title",
        "sale_date",
        "amount_sold",
        "gross_proceeds",
    ),
}


def extract_transposed_table(lines: list[str], kind: str) -> list[dict[str, str]]:
    """Recover a table printed as a label block followed by value blocks.

    Each column header stands on its own line, in canonical order,
    then the values line by line in the same order, record by record.
    """
    order = _CANONICAL_ORDER[kind]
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
    region = lines[start + 1 : start + 161] if start is not None else lines[:161]
    texts: list[str] = []
    for raw in region:
        stripped = strip_markup_tags(deframe_line(raw))
        if any(rx.search(stripped) for rx in stops):
            break
        if not stripped or is_form144_instruction_line(stripped):
            continue
        if stripped.lower().startswith("furnish"):
            continue
        if is_horizontal_rule_line(stripped) or MARKER_RE.search(raw):
            continue
        texts.append(" ".join(stripped.split()))

    fields: list[str] = []
    buffer = ""
    idx = 0
    while idx < len(texts):
        line = texts[idx]
        mapped = columnar_field(line, kind)
        if mapped is None and buffer:
            mapped = columnar_field(f"{buffer} {line}", kind)
            if mapped is not None:
                buffer = ""
        if mapped is not None:
            if mapped in fields:
                idx += 1
                continue
            if fields and order.index(mapped) < order.index(fields[-1]):
                break
            fields.append(mapped)
            idx += 1
            continue
        if is_header_continuation(line) or fragment_count(line, kind) >= 1:
            buffer = f"{buffer} {line}".strip() if buffer else line
            idx += 1
            continue
        if not fields and not buffer:
            # Preamble text ahead of the label block (the "Furnish the
            # following information..." rubric and its wraps) is not a
            # label; skip it rather than abandoning the table.
            idx += 1
            continue
        break
    if len(fields) < 5 or fields != [f for f in order if f in fields]:
        return []

    values = [t for t in texts[idx:] if t]
    width = len(fields)
    date_idx = fields.index("acquired_date" if kind == "table_i" else "sale_date")
    amount_idx = fields.index("amount_acquired" if kind == "table_i" else "amount_sold")
    records: list[dict[str, str]] = []
    for chunk_start in range(0, len(values) - width + 1, width):
        chunk = values[chunk_start : chunk_start + width]
        if not cell_has_anchor(chunk[date_idx]) and not is_numeric_cell(
            chunk[amount_idx]
        ):
            break
        records.append(dict(zip(fields, chunk)))
    return records


def extract_pairwise_table(lines: list[str], kind: str) -> list[dict[str, str]]:
    """Recover a table printed as alternating label/value line pairs.

    A wrapped label spans two lines. The heading is required: an
    unheaded block cannot be delimited from the proposed-sale box.
    """
    heading_re = TABLE_I_HEADING_RE if kind == "table_i" else TABLE_II_HEADING_RE
    stops = (
        (TABLE_II_HEADING_RE, REMARKS_HEADING_RE, INSTRUCTIONS_START_RE)
        if kind == "table_i"
        else (REMARKS_HEADING_RE, INSTRUCTIONS_START_RE)
    )
    plain = [LINE_NUMBER_PREFIX_RE.sub("", deframe_line(raw)) for raw in lines]
    start = next(
        (i for i, raw in enumerate(plain) if heading_re.search(strip_markup_tags(raw))),
        None,
    )
    if start is None:
        return []
    texts: list[str] = []
    for raw in plain[start + 1 : start + 161]:
        stripped = strip_markup_tags(raw)
        if any(rx.search(stripped) for rx in stops):
            break
        if not stripped or is_form144_instruction_line(stripped):
            continue
        if stripped.lower().startswith("furnish"):
            continue
        if is_horizontal_rule_line(stripped) or MARKER_RE.search(raw):
            continue
        texts.append(" ".join(stripped.split()))

    pairs: list[tuple[str, str]] = []
    current: str | None = None
    buffer = ""
    i = 0
    while i < len(texts):
        line = texts[i]
        if current is not None:
            if line.lower().startswith("(if gift"):
                i += 1
                continue
            if columnar_field(line, kind) is not None:
                # The pending label was printed without a value;
                # reprocess this line as the next label.
                pairs.append((current, ""))
                current, buffer = None, ""
                continue
            pairs.append((current, line))
            current = None
            i += 1
            continue
        candidate = f"{buffer} {line}".strip() if buffer else line
        mapped = columnar_field(candidate, kind)
        if mapped is not None:
            # Extend a wrapped label while the next line is a header
            # continuation mapping to the same field.
            while i + 1 < len(texts) and is_header_continuation(texts[i + 1]):
                if columnar_field(f"{candidate} {texts[i + 1]}", kind) != mapped:
                    break
                candidate = f"{candidate} {texts[i + 1]}"
                i += 1
            current, buffer = mapped, ""
            i += 1
            continue
        if is_header_continuation(line) or fragment_count(line, kind) >= 1:
            buffer = candidate
            i += 1
            continue
        buffer = ""
        i += 1

    records: list[dict[str, str]] = []
    record: dict[str, str] = {}
    for name, value in pairs:
        if name in record:
            records.append(record)
            record = {}
        if value:
            record[name] = value
    if record:
        records.append(record)
    return [
        record
        for record in records
        if "class_title" in record
        and not all(
            value.strip().lower() in FORM144_SECURITY_NONE_MARKERS
            for value in record.values()
        )
    ]


__all__ = [
    "extract_pairwise_table",
    "extract_pipe_table",
    "extract_transposed_table",
]

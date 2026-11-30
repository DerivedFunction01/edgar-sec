"""Tabular grid partitioning for SEC forms into header, data, and instructions."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
import re

from edgar_sec.domain.forms.common.entities import (
    INSTRUCTION_SIGNATURE_PHRASES,
    TABULAR_STOPWORDS,
)
from edgar_sec.domain.taxonomy.jurisdictions import edgar_jurisdiction_code
from edgar_sec.engine.forms.common.identity.entities import (
    BARE_BOX_NUM_RE,
    STATE_ZIP_RE,
    STREET_SUFFIX_RE,
)
from edgar_sec.engine.forms.common.values.none_markers import (
    EMPTY_CONTINUATION_WORDS,
)
from edgar_sec.engine.forms.common.values.numbers import NUMERIC_TOKEN_RE
from edgar_sec.engine.tables.ascii_html.converter import (
    ResolvedGrid,
    convert_html_tables_to_ascii,
)
from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.foundation.text.patterns import RE_WHITESPACE_SPLIT

IGNORE_SUBBOX_MARKERS: tuple[str, ...] = (
    "(a)",
    "(b)",
    "(c)",
    "(d)",
    "(e)",
    "(f)",
    "(g)",
)
_STOPWORDS_SET = frozenset(TABULAR_STOPWORDS)
_IGNORE_MARKERS = frozenset(IGNORE_SUBBOX_MARKERS)
_CONJUNCTIONS = ("and", "or", "&", "/")
_CONJUNCTION_ALT = build_alternation(_CONJUNCTIONS, auto_escape=True)
_CONJUNCTION_LABEL_RE = re.compile(rf"^\s*(?:{_CONJUNCTION_ALT})\b", re.IGNORECASE)
_UNIT_DESIGNATORS = ("suite", "ste", "apt", "apartment", "unit", "floor", "fl")
_UNIT_DESIGNATOR_ALT = build_alternation(_UNIT_DESIGNATORS, auto_escape=True)
_UNIT_DESIGNATOR_RE = re.compile(rf"^(?:{_UNIT_DESIGNATOR_ALT})\b", re.IGNORECASE)
_LABEL_FRAGMENT_WORDS = frozenset(
    {
        "the",
        "securities",
        "are to be sold",
        "is to be sold",
        "to be sold",
        "be sold",
        "the securities",
        "the securities are to be sold",
        "securities are to be sold",
        "securities to be sold",
    }
)


@dataclass(frozen=True, slots=True)
class GridPartition:
    """Segmented rows and header index from a table grid."""

    header_index: int | None
    data_rows: tuple[tuple[str, ...], ...]
    instruction_rows: tuple[tuple[str, ...], ...]


def is_instruction_row(row_text: str) -> bool:
    """Detect whether a row is instructional prose or statutory boilerplate."""
    lower = row_text.lower()
    if any(phrase in lower for phrase in INSTRUCTION_SIGNATURE_PHRASES):
        return True
    tokens = [w for w in lower.split() if w.isalpha()]
    if len(tokens) >= 10:
        stop_count = sum(1 for w in tokens if w in _STOPWORDS_SET)
        if stop_count >= 7 and (stop_count / len(tokens)) >= 0.35:
            return True
    return False


def partition_grid_rows(
    grid: ResolvedGrid,
    header_keywords: set[str] | frozenset[str],
    *,
    min_header_score: int = 6,
) -> GridPartition:
    """Partition table rows into header, clean data rows, and instruction rows."""
    header_idx: int | None = None
    data_rows: list[tuple[str, ...]] = []
    instruction_rows: list[tuple[str, ...]] = []

    for idx, row in enumerate(grid.rows):
        row_str = " ".join(c.strip() for c in row if c.strip())
        if not row_str:
            continue
        lower = row_str.lower().replace("(", " ").replace(")", " ")
        tokens = set(lower.split())
        h_score = len(tokens & header_keywords)

        if h_score >= min_header_score and header_idx is None:
            header_idx = idx
            continue

        if is_instruction_row(row_str):
            instruction_rows.append(row)
            continue

        if header_idx is not None:
            data_rows.append(row)

    return GridPartition(
        header_index=header_idx,
        data_rows=tuple(data_rows),
        instruction_rows=tuple(instruction_rows),
    )


@lru_cache(maxsize=None)
def _excluded_term_re(excluded: tuple[str, ...]) -> re.Pattern[str]:
    alt = build_alternation(excluded, auto_escape=True)
    return re.compile(rf"\b(?:{alt})\b")


def _contains_excluded_term(lower: str, excluded: tuple[str, ...]) -> bool:
    """True when an excluded label term appears as whole words, not a substring."""
    if not excluded:
        return False
    return _excluded_term_re(excluded).search(lower) is not None


def clean_field_candidate(text: str, excluded: tuple[str, ...] = ()) -> str | None:
    """Normalize and validate extracted cell text candidate."""
    value = text.strip(" \t\r\n:;,-|")
    lower = value.lower()
    if (
        len(value) < 2
        or not any(c.isalnum() for c in value)
        or BARE_BOX_NUM_RE.match(value)
        or lower in _IGNORE_MARKERS
        or _contains_excluded_term(lower, excluded)
        or HORIZONTAL_RULE_RE.match(text.strip())
    ):
        return None
    return value


def extract_labeled_field(
    grid: ResolvedGrid,
    labels: tuple[str, ...],
    *,
    excluded: tuple[str, ...] = (),
    lookahead_cols: int = 1,
    lookdown_rows: int = 3,
) -> str | None:
    """Resolve field value from 2D coordinates: inline tail, right cell, or row below."""
    for row_idx, row in enumerate(grid.rows):
        for col_idx, cell in enumerate(row):
            c_clean = cell.strip()
            if not c_clean:
                continue
            lines = [line.strip() for line in cell.splitlines() if line.strip()]
            for line_idx, line in enumerate(lines):
                lower = line.lower()
                matched = next((lbl for lbl in labels if lbl in lower), None)
                if matched is None:
                    continue
                raw_tail = line[lower.find(matched) + len(matched) :]
                if _CONJUNCTION_LABEL_RE.match(raw_tail):
                    continue
                tail = raw_tail
                if ")" in tail:
                    tail = tail[tail.rfind(")") + 1 :]
                val = clean_field_candidate(tail, excluded)
                if val and val.lower().strip(" .:;-_") not in _LABEL_FRAGMENT_WORDS:
                    return val
                value_lines: list[str] = []
                for candidate in lines[line_idx + 1 :]:
                    if candidate.lower().strip(" .:;-_") in _LABEL_FRAGMENT_WORDS:
                        continue
                    c_val = clean_field_candidate(candidate, excluded)
                    if (
                        not c_val
                        or c_val.lower().strip(" .:;-_") in _LABEL_FRAGMENT_WORDS
                    ):
                        continue
                    value_lines.append(c_val)
                if value_lines:
                    return " ".join(value_lines)

            c_lower = c_clean.lower()
            if any(lbl in c_lower for lbl in labels):
                if lookahead_cols >= 1 and col_idx + 1 < len(row):
                    val = clean_field_candidate(row[col_idx + 1], excluded)
                    if val and not any(lbl in val.lower() for lbl in labels):
                        return val
                if lookdown_rows >= 1:
                    for d in range(1, min(lookdown_rows + 1, len(grid.rows) - row_idx)):
                        target_row = grid.rows[row_idx + d]
                        if not any(c.strip() for c in target_row):
                            continue
                        prop_idx = min(
                            len(target_row) - 1,
                            max(
                                0,
                                round(
                                    (col_idx + 0.5) / max(1, len(row)) * len(target_row)
                                    - 0.5
                                ),
                            ),
                        )
                        prop_val = clean_field_candidate(target_row[prop_idx], excluded)
                        if prop_val and not any(
                            lbl in prop_val.lower() for lbl in labels
                        ):
                            marker = prop_val.replace(" ", "").lower()
                            if marker not in _IGNORE_MARKERS and not (
                                len(marker) == 4
                                and marker[0].isdigit()
                                and marker[1] == "("
                                and marker[2] in "abcdefg"
                                and marker[3] == ")"
                            ):
                                return prop_val

                        for candidate in target_row:
                            val = clean_field_candidate(candidate, excluded)
                            if not val or any(lbl in val.lower() for lbl in labels):
                                continue
                            marker = val.replace(" ", "").lower()
                            if marker in _IGNORE_MARKERS or (
                                len(marker) == 4
                                and marker[0].isdigit()
                                and marker[1] == "("
                                and marker[2] in "abcdefg"
                                and marker[3] == ")"
                            ):
                                continue
                            return val
    return None


_UNIT_SEGMENT_RE = re.compile(
    rf"^(?:#\s*\S+|(?:{_UNIT_DESIGNATOR_ALT})\.?\s+\S+)\s*,?\s+", re.IGNORECASE
)
_NUMBER_TOKEN_RE = re.compile(r"\d[\d,]*")


def split_leading_unit(text: str) -> tuple[str | None, str]:
    """Split a leading unit designator segment ('Suite 300') off a value."""
    match = _UNIT_SEGMENT_RE.match(text)
    if not match:
        return None, text
    return text[: match.end()].strip(" ,"), text[match.end() :].strip(" ,")


def split_street_city(text: str) -> tuple[str | None, str | None]:
    """Split a number-led street address from a trailing city name."""
    if not NUMERIC_TOKEN_RE.match(text):
        return None, None
    suffixes = list(STREET_SUFFIX_RE.finditer(text))
    if not suffixes:
        return None, None
    suffix = suffixes[-1]
    street = text[: suffix.end()].strip(" ,")
    city = text[suffix.end() :].strip(" ,")
    if not city:
        return None, None
    # A unit designator belongs to the street, never to the city:
    # move it across and take the remainder as the city.
    unit, rest = split_leading_unit(city)
    if unit:
        if not rest:
            return None, None
        street = f"{street} {unit}"
        city = rest
    return street, city


_POSTAL_PART_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\- ]{2,11}$")
_TRAILING_FOOTNOTE_RE = re.compile(r"\s*\([a-z0-9]{1,3}\)\s*$", re.IGNORECASE)


def _embedded_street_city(text: str) -> tuple[str | None, str | None]:
    """Split a street segment embedded after non-address prefix text."""
    for suffix in reversed(list(STREET_SUFFIX_RE.finditer(text))):
        city = text[suffix.end() :].strip(" ,")
        if not city or city[0].isdigit():
            continue
        numbers = list(_NUMBER_TOKEN_RE.finditer(text[: suffix.start()]))
        if not numbers:
            continue
        phrase = text[numbers[-1].start() : suffix.end()].strip(" ,")
        if 1 <= len(phrase.split()) <= 7:
            return phrase, city
    return None, None


def parse_address_parts(
    text: str,
) -> tuple[str | None, str | None, str | None, str | None]:
    """Split full address text into street, city, state, and postal code."""
    match = STATE_ZIP_RE.search(text)
    if not match:
        parts = [part.strip() for part in text.split(",") if part.strip()]
        for suffix_size in (2, 1):
            if len(parts) <= suffix_size:
                continue
            jurisdiction = edgar_jurisdiction_code(", ".join(parts[-suffix_size:]))
            if jurisdiction is None:
                continue
            prefix = parts[:-suffix_size]
            city = prefix.pop() if len(prefix) > 1 else None
            street = ", ".join(prefix) or None
            if city is None and prefix and not prefix[0][:1].isdigit():
                city = prefix.pop()
                street = ", ".join(prefix) or None
            return street, city, jurisdiction, None
        if len(parts) >= 3:
            # Foreign form: street, city, country, postal code — the
            # jurisdiction sits one part before a postal-like tail.
            postal = _TRAILING_FOOTNOTE_RE.sub("", parts[-1]).strip()
            jurisdiction = edgar_jurisdiction_code(parts[-2])
            if (
                jurisdiction is not None
                and _POSTAL_PART_RE.match(postal)
                and any(c.isdigit() for c in postal)
            ):
                prefix = parts[:-2]
                city = prefix.pop() if len(prefix) > 1 else None
                street = ", ".join(prefix) or None
                return street, city, jurisdiction, postal
        return text.strip() or None, None, None, None
    prefix = text[: match.start()].strip().rstrip(",")
    pieces = [piece.strip() for piece in prefix.split(",") if piece.strip()]
    city = pieces.pop() if len(pieces) > 1 else None
    street = ", ".join(pieces) if pieces else prefix or None
    if city is None and street is not None:
        split_street, split_city = split_street_city(" ".join(street.split()))
        if split_street is not None:
            street, city = split_street, split_city
        else:
            split_street, split_city = _embedded_street_city(" ".join(street.split()))
            if split_street is not None:
                street, city = split_street, split_city
    return street, city, match.group(1), match.group(2)


_BARE_ZIP_RE = re.compile(r"^\d{5}(?:-\d{4})?$")
_STATE_TAIL_RE = re.compile(r",\s*([A-Z]{2})\s*$")


def merge_split_address_lines(
    lines: list[str], state_codes: Iterable[str]
) -> list[str]:
    """Rejoin a city/state line and the bare ZIP line a layout splits apart."""
    merged: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        following = lines[index + 1].strip() if index + 1 < len(lines) else ""
        if _BARE_ZIP_RE.match(following) and (
            _STATE_TAIL_RE.search(line.strip()) or line.strip().upper() in state_codes
        ):
            merged.append(f"{line.strip()} {following}")
            index += 2
        else:
            merged.append(line)
            index += 1
    return merged


def split_city_state_tail(line: str) -> tuple[str, str] | None:
    """Split a trailing ', ST' state tail off a city line, when present."""
    match = _STATE_TAIL_RE.search(line)
    if match is None:
        return None
    return line[: match.start()].strip(", \n\r"), match.group(1)


def address_from_column_headers(
    labels: tuple[str, ...], values: tuple[str, ...]
) -> tuple[str | None, str | None, str | None, str | None] | None:
    """Extract address components aligned under street, city, state, zip headers."""
    terms = ("street", "city", "state", "zip")
    indexes: list[int] = []
    for term in terms:
        matches = [i for i, cell in enumerate(labels) if term in cell.lower()]
        if len(matches) != 1:
            return None
        indexes.append(matches[0])
    if len(set(indexes)) != len(indexes) or any(i >= len(values) for i in indexes):
        return None
    res = tuple(values[i].strip() or None for i in indexes)
    return res[0], res[1], res[2], res[3]


def address_from_inline_cells(
    row: tuple[str, ...],
) -> tuple[str | None, str | None, str | None, str | None] | None:
    """Extract address parts embedded with inline sub-labels across cells."""
    fields: dict[str, str] = {}
    terms = ("street", "city", "state", "zip code")
    for term in terms:
        for cell in row:
            lines = [line.strip() for line in cell.splitlines() if line.strip()]
            for line_idx, line in enumerate(lines):
                lower = line.lower()
                if term not in lower or sum(c in lower for c in terms) > 1:
                    continue
                tail = line[lower.find(term) + len(term) :]
                val = clean_field_candidate(tail, terms)
                if val:
                    fields[term] = val
                    break
                if line_idx + 1 < len(lines):
                    val = clean_field_candidate(lines[line_idx + 1], terms)
                    if val:
                        fields[term] = val
                        break
            if term in fields:
                break
    if not fields:
        return None
    state_zip = STATE_ZIP_RE.search(" ".join(row))
    state = fields.get("state")
    zip_code = fields.get("zip code")
    if state_zip:
        state = state or state_zip.group(1)
        zip_code = zip_code or state_zip.group(2)
    street = fields.get("street")
    city = fields.get("city")
    if zip_code and ("," in zip_code or len(zip_code) > 12):
        # The value captured under the ZIP label is the whole address:
        # redistribute it into its parts.
        parts = parse_address_parts(zip_code)
        if parts[3]:
            street = street or parts[0]
            city = city or parts[1]
            state = state or parts[2]
            zip_code = parts[3]
    return street, city, state, zip_code


_EMPTY_CONTINUATION_CELLS: frozenset[str] = EMPTY_CONTINUATION_WORDS | {""}


def is_trailing_signature_table(text: str, row_count: int) -> bool:
    """Classify whether a short trailing table represents a signature continuation."""
    return len(text.strip()) < 100 and row_count <= 2


def is_single_cell_empty_table(
    rows: tuple[tuple[str, ...], ...] | list[tuple[str, ...]],
) -> bool:
    """Detect whether a table contains only empty / negative placeholder entries."""
    clean_cells = [
        cell.strip().lower()
        for row in rows
        for cell in row
        if cell.strip() and not cell.strip().lower().startswith("remarks")
    ]
    return bool(clean_cells) and all(c in EMPTY_CONTINUATION_WORDS for c in clean_cells)


def is_empty_continuation_row(cells: Iterable[str]) -> bool:
    """Detect whether every cell is empty or a negative placeholder word."""
    return all(cell.strip().lower() in _EMPTY_CONTINUATION_CELLS for cell in cells)


HORIZONTAL_RULE_RE = re.compile(r"^[\s\-=_*|+]{4,}$")
_SGML_TAG_RE = re.compile(r"</?[A-Za-z]+(?:\s+[^>]*)?>")
_LINE_NUMBER_PREFIX_RE = re.compile(r"^\d+\s*:\s*")
FOOTNOTE_REF_RE = re.compile(r"[\(\[]\s*(\d{1,3})\s*[\)\]]")


def is_horizontal_rule_line(line: str) -> bool:
    """Detect whether a line is a horizontal divider or dash rule."""
    return bool(HORIZONTAL_RULE_RE.match(line))


def strip_markup_tags(text: str) -> str:
    """Strip SGML/HTML tags and line-number prefixes from text."""
    cleaned = (
        _LINE_NUMBER_PREFIX_RE.sub("", text).strip() if ":" in text else text.strip()
    )
    return _SGML_TAG_RE.sub(" ", cleaned).strip() if "<" in cleaned else cleaned


def strip_footnote_references(text: str) -> str:
    """Strip bracketed or parenthesized numeric footnote indicators."""
    return " ".join(FOOTNOTE_REF_RE.sub("", text).split())


_LEADING_SEPARATOR_RUN_RE = re.compile(r"^[\s\-=—_]*[-=—_]{2,}\s*")
_TRAILING_SEPARATOR_RUN_RE = re.compile(r"\s*[-=—_]{2,}[\s\-=—_]*$")


def strip_separator_runs(text: str) -> str:
    """Strip leading and trailing border separator runs from text."""
    t = _LEADING_SEPARATOR_RUN_RE.sub("", text)
    return _TRAILING_SEPARATOR_RUN_RE.sub("", t).strip()


__all__ = [
    "FOOTNOTE_REF_RE",
    "GridPartition",
    "HORIZONTAL_RULE_RE",
    "IGNORE_SUBBOX_MARKERS",
    "address_from_column_headers",
    "address_from_inline_cells",
    "clean_field_candidate",
    "extract_labeled_field",
    "is_empty_continuation_row",
    "is_horizontal_rule_line",
    "is_instruction_row",
    "is_single_cell_empty_table",
    "is_trailing_signature_table",
    "merge_split_address_lines",
    "parse_address_parts",
    "partition_grid_rows",
    "split_city_state_tail",
    "split_leading_unit",
    "strip_footnote_references",
    "strip_markup_tags",
    "strip_separator_runs",
]

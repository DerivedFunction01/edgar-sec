"""Rendered form ground-truth verifier and double-counting detector."""

from __future__ import annotations

from dataclasses import dataclass
from edgar_sec.engine.tables.numeric_cells import ALL_CURRENCY_SYMBOLS, is_numeric_cell
from edgar_sec.engine.xbrl.schema.models import (
    ConceptBreakdown,
    qname_local,
)
from edgar_sec.foundation.text.patterns import RE_DOT_LEADER


@dataclass(frozen=True, slots=True)
class RenderedVerificationResult:
    """Outcome of verifying derived financial components against rendered form."""

    target_label: str
    is_valid: bool
    is_double_counted: bool
    printed_value: float | None
    derived_value: float | None
    discrepancy: float
    message: str = ""
    line_number: int | None = None
    citation: str = ""


class DoubleCountVerifier:
    """Verifies that derived breakdowns match rendered tables without double-counting."""

    @staticmethod
    def _parse_clean_float(cand: str) -> float | None:
        """Parse clean numerical float from candidate cell."""
        clean = cand
        for sym in ALL_CURRENCY_SYMBOLS:
            if sym in clean:
                clean = clean.replace(sym, "")
        clean = clean.replace(",", "").strip()
        if clean.startswith("(") and clean.endswith(")"):
            try:
                return -float(clean[1:-1].strip())
            except ValueError:
                return None
        try:
            return float(clean)
        except ValueError:
            return None

    @classmethod
    def extract_printed_row_value(
        cls,
        rendered_text: str,
        target_label: str,
    ) -> float | None:
        """Locate target label in rendered text and parse printed numerical amount."""
        label_lower = target_label.lower()
        for line in rendered_text.splitlines():
            line_lower = line.lower()
            if label_lower not in line_lower:
                continue
            idx = line_lower.find(label_lower)
            tail = RE_DOT_LEADER.sub(" ", line[idx + len(target_label) :])
            tail_s = tail.strip()
            if is_numeric_cell(tail_s):
                val = cls._parse_clean_float(tail_s)
                if val is not None:
                    return val
            tokens = tail.split()
            for i in range(len(tokens)):
                for length in (4, 3, 2, 1):
                    if i + length <= len(tokens):
                        cand = " ".join(tokens[i : i + length])
                        if is_numeric_cell(cand):
                            val = cls._parse_clean_float(cand)
                            if val is not None:
                                return val
        return None

    @staticmethod
    def _collapse(line: str) -> str:
        """A rendered line's token sequence, column spacing removed."""
        return " ".join(line.split())

    @classmethod
    def locate_cited_row(
        cls,
        rendered_text: str,
        target_label: str,
        *,
        expected_snippet: str | None = None,
        region_labels: tuple[str, ...] = (),
        region_title: str | None = None,
        value_hint: tuple[float, float, int, float] | None = None,
    ) -> tuple[int | None, str]:
        """Locate a cited row by content, never by a pinned line number.

        The row signature is the snippet's token sequence under whitespace
        collapse; repeated rows are disambiguated by the statement region
        (its title, then the sibling labels preceding the target in order),
        and finally by the value the row prints in the cited column.
        """
        lines = rendered_text.splitlines()
        if expected_snippet is not None:
            signature = cls._collapse(expected_snippet)
            candidates = [
                i
                for i, line in enumerate(lines)
                if cls._collapse(line) == signature
                and target_label.casefold() in line.casefold()
            ]
        else:
            candidates = [
                i
                for i, line in enumerate(lines)
                if cls._row_cells(line, target_label)
                and cls._tail_starts_numeric(line, target_label)
            ]
        if not candidates:
            return None, "Citation row was not found in the rendered text."
        if len(candidates) > 1 and (region_labels or region_title):
            narrowed = [
                i
                for i in candidates
                if cls._in_region(lines, i, target_label, region_labels, region_title)
            ]
            if narrowed:
                candidates = narrowed
        if len(candidates) > 1 and value_hint is not None:
            narrowed = [
                i
                for i in candidates
                if cls._matches_hint(lines[i], target_label, value_hint)
            ]
            if narrowed:
                candidates = narrowed
        if len(candidates) > 1 and (region_labels or region_title):
            # The statement's own table is the first complete rendering
            # after its title; later restatements follow other headings.
            candidates = candidates[:1]
        if len(candidates) != 1:
            return (
                None,
                f"Citation row is ambiguous in the rendered text "
                f"({len(candidates)} matches).",
            )
        return candidates[0] + 1, ""

    @classmethod
    def _tail_starts_numeric(cls, line: str, target_label: str) -> bool:
        """Whether a row's label is followed directly by its first cell.

        Separates a row from a longer label that merely contains it
        (``Gross amounts of derivatives`` vs its ``... offset`` row).
        """
        label_index = line.casefold().find(target_label.casefold())
        if label_index < 0:
            return False
        tail = RE_DOT_LEADER.sub(" ", line[label_index + len(target_label) :])
        tokens = tail.split()
        if not tokens:
            return False
        for width in range(min(4, len(tokens)), 0, -1):
            if is_numeric_cell(" ".join(tokens[:width])):
                return True
        return False

    @classmethod
    def _matches_hint(
        cls,
        line: str,
        target_label: str,
        value_hint: tuple[float, float, int, float],
    ) -> bool:
        """Whether a row prints the hinted value in the hinted column."""
        expected_value, scale, column_index, display_sign = value_hint
        cells = cls._row_cells(line, target_label)
        if not cells or column_index < 0 or column_index >= len(cells):
            return False
        printed, cell_text = cells[column_index]
        decimals = len(cell_text.partition(".")[2].rstrip(")"))
        allowed = 0.5 * scale / (10**decimals)
        return abs(printed * scale * display_sign - expected_value) <= allowed

    @classmethod
    def _in_region(
        cls,
        lines: list[str],
        index: int,
        target_label: str,
        region_labels: tuple[str, ...],
        region_title: str | None,
    ) -> bool:
        """Whether a candidate sits inside its statement region."""
        start = 0
        if region_title is not None:
            title = cls._collapse(region_title).casefold()
            starts = [
                i for i in range(index) if cls._collapse(lines[i]).casefold() == title
            ]
            if not starts:
                return False
            start = starts[-1]
        preceding: tuple[str, ...] = ()
        following: tuple[str, ...] = ()
        if target_label in region_labels:
            cut = region_labels.index(target_label)
            preceding = region_labels[:cut]
            following = region_labels[cut + 1 :]
        pos = start
        for label in preceding:
            found = False
            while pos < index:
                if label.casefold() in lines[pos].casefold():
                    found = True
                    pos += 1
                    break
                pos += 1
            if not found:
                return False
        if following:
            end = len(lines)
            if region_title is not None:
                title = cls._collapse(region_title).casefold()
                for j in range(index + 1, len(lines)):
                    if cls._collapse(lines[j]).casefold() == title:
                        end = j
                        break
            pos = index + 1
            for label in following:
                found = False
                while pos < end:
                    if label.casefold() in lines[pos].casefold():
                        found = True
                        pos += 1
                        break
                    pos += 1
                if not found:
                    return False
        return True

    @classmethod
    def extract_cited_row_value(
        cls,
        rendered_text: str,
        target_label: str,
        *,
        column_index: int = 0,
        expected_snippet: str | None = None,
        region_labels: tuple[str, ...] = (),
        region_title: str | None = None,
        value_hint: tuple[float, float, int, float] | None = None,
    ) -> tuple[float | None, str]:
        """Read one labelled numeric cell from a content-located row."""
        line_number, reason = cls.locate_cited_row(
            rendered_text,
            target_label,
            expected_snippet=expected_snippet,
            region_labels=region_labels,
            region_title=region_title,
            value_hint=value_hint,
        )
        if line_number is None:
            return None, reason
        line = rendered_text.splitlines()[line_number - 1]
        cells = cls._row_cells(line, target_label)
        if cells is None:
            return None, "Citation line does not contain the expected row label."
        if column_index < 0 or column_index >= len(cells):
            return None, "Requested period column is absent from the cited row."
        return cells[column_index][0], cells[column_index][1]

    @classmethod
    def _row_cells(cls, line: str, target_label: str) -> list[tuple[float, str]] | None:
        """The numeric cells a rendered row carries after its label."""
        label_index = line.casefold().find(target_label.casefold())
        if label_index < 0:
            return None
        tail = RE_DOT_LEADER.sub(" ", line[label_index + len(target_label) :])
        tokens = tail.split()
        cells: list[tuple[float, str]] = []
        index = 0
        while index < len(tokens):
            parsed = None
            for width in range(min(4, len(tokens) - index), 0, -1):
                candidate = " ".join(tokens[index : index + width])
                if is_numeric_cell(candidate):
                    value = cls._parse_clean_float(candidate)
                    if value is not None:
                        parsed = (value, candidate)
                        index += width
                        break
            if parsed is None:
                index += 1
            else:
                cells.append(parsed)
        return cells

    @classmethod
    def verify_cited_row(
        cls,
        rendered_text: str,
        target_label: str,
        expected_value: float,
        *,
        scale: float = 1.0,
        column_index: int = 0,
        expected_snippet: str | None = None,
        region_labels: tuple[str, ...] = (),
        region_title: str | None = None,
        tolerance: float | None = None,
        display_sign: float = 1.0,
    ) -> RenderedVerificationResult:
        line_number, reason = cls.locate_cited_row(
            rendered_text,
            target_label,
            expected_snippet=expected_snippet,
            region_labels=region_labels,
            region_title=region_title,
            value_hint=(expected_value, scale, column_index, display_sign),
        )
        if line_number is None:
            return RenderedVerificationResult(
                target_label=target_label,
                is_valid=False,
                is_double_counted=False,
                printed_value=None,
                derived_value=expected_value,
                discrepancy=float("inf"),
                message=reason,
            )
        printed_value, cell_text = cls.extract_cited_row_value(
            rendered_text,
            target_label,
            column_index=column_index,
            expected_snippet=expected_snippet,
            region_labels=region_labels,
            region_title=region_title,
            value_hint=(expected_value, scale, column_index, display_sign),
        )
        if printed_value is None:
            return RenderedVerificationResult(
                target_label=target_label,
                is_valid=False,
                is_double_counted=False,
                printed_value=None,
                derived_value=expected_value,
                discrepancy=float("inf"),
                message=cell_text,
                line_number=line_number,
            )

        lines = rendered_text.splitlines()
        decimals = len(cell_text.partition(".")[2].rstrip(")"))
        allowed = tolerance
        if allowed is None:
            allowed = 0.5 * scale / (10**decimals)
        discrepancy = abs(printed_value * scale * display_sign - expected_value)
        valid = discrepancy <= allowed
        return RenderedVerificationResult(
            target_label=target_label,
            is_valid=valid,
            is_double_counted=False,
            printed_value=printed_value,
            derived_value=expected_value / scale,
            discrepancy=round(discrepancy, 4),
            message=(
                "Rendered row matches the expected value."
                if valid
                else "Rendered row value differs from the expected value."
            ),
            line_number=line_number,
            citation=f"line {line_number}: {lines[line_number - 1].strip()}",
        )

    @classmethod
    def verify_breakdown(
        cls,
        rendered_text: str,
        breakdown: ConceptBreakdown,
        target_label: str,
    ) -> RenderedVerificationResult:
        """Verify breakdown components against rendered table preventing double-counting."""
        printed_val = cls.extract_printed_row_value(rendered_text, target_label)
        comp_sum = sum(c.value * c.weight for c in breakdown.components)
        derived_val = (
            breakdown.total_value if breakdown.total_value is not None else comp_sum
        )

        # Detect parent inclusion among children
        target_loc = qname_local(breakdown.target_concept).lower()
        has_parent_in_children = any(
            target_loc == qname_local(c.identifier).lower()
            for c in breakdown.components
        )

        # Detect gross and net conflation
        has_gross = any("gross" in c.identifier.lower() for c in breakdown.components)
        has_net = any("net" in c.identifier.lower() for c in breakdown.components)
        has_offset = any(c.weight < 0 for c in breakdown.components)
        gross_net_conflation = has_gross and has_net and not has_offset

        # Detect 2x double counting
        is_double_counted = False
        message = "Verified against rendered table"

        if has_parent_in_children:
            is_double_counted = True
            message = (
                "DOUBLE_COUNTING_DETECTED: target parent included among components"
            )
        elif gross_net_conflation:
            is_double_counted = True
            message = (
                "DOUBLE_COUNTING_DETECTED: gross and net aggregated without offset"
            )
        elif printed_val is not None and abs(comp_sum - (2.0 * printed_val)) < 1.0:
            is_double_counted = True
            message = "DOUBLE_COUNTING_DETECTED: component sum equals 2x printed total"
        elif printed_val is None:
            message = "Rendered row was not found; breakdown is unverified."

        disc = (
            abs(derived_val - printed_val) if printed_val is not None else float("inf")
        )
        is_valid = not is_double_counted and printed_val is not None and disc < 1.0

        return RenderedVerificationResult(
            target_label=target_label,
            is_valid=is_valid,
            is_double_counted=is_double_counted,
            printed_value=printed_val,
            derived_value=derived_val,
            discrepancy=round(disc, 4),
            message=message,
        )

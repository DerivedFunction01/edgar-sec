"""Text-era parser for SEC Form N-PX filings.

Covers the attested pre-XML layouts: SGML table issuer blocks and the
columnar HTML vote table, generalized issuer-block text layouts, and
header-mapped HTML vote tables.
"""

from __future__ import annotations

from edgar_sec.domain.forms.families.form_npx.models import FormNPxDocument
from edgar_sec.engine.forms.common.values.dates import reported_year
from edgar_sec.engine.forms.form_npx.block_rows import _block_rows, _sgml_block_rows
from edgar_sec.engine.forms.form_npx.columnar_rows import _columnar_rows
from edgar_sec.engine.forms.form_npx.cover import (
    _cover_fields,
    _report_type,
    _submission_type,
    _text_lines,
)
from edgar_sec.engine.forms.form_npx.layout_rows import (
    _fixedwidth_rows,
    _hancock_rows,
    _kayne_rows,
    _splitvote_rows,
)
from edgar_sec.engine.forms.form_npx.table_rows import (
    _html_table_rows,
    _shattered_rows,
)
from edgar_sec.foundation.text.patterns import RE_TABLE_OPEN


def parse_npx_text(raw_bytes: bytes) -> FormNPxDocument:
    """Parse a text-era Form N-PX filing into the typed domain model."""
    text = raw_bytes.decode("utf-8", errors="replace")
    lines = _text_lines(raw_bytes)
    cover = _cover_fields(lines)
    reference_year = reported_year((cover["period_of_report"],))
    rows = _sgml_block_rows(lines, reference_year)
    if not rows:
        rows = _columnar_rows(lines, reference_year)
    if not rows and RE_TABLE_OPEN.search(text):
        rows = _shattered_rows(raw_bytes, reference_year)
    if not rows:
        rows = _html_table_rows(raw_bytes, reference_year)
    if not rows:
        rows = _hancock_rows(lines, reference_year)
    if not rows:
        rows = _fixedwidth_rows(lines, reference_year)
    if not rows:
        rows = _kayne_rows(lines, reference_year)
    if not rows:
        rows = _splitvote_rows(lines, reference_year)
    if not rows:
        rows = _block_rows(lines, reference_year)
    return FormNPxDocument(
        submission_type=_submission_type(text),
        vote_rows=tuple(rows),
        period_of_report=cover["period_of_report"],
        reporting_person_name=cover["reporting_person_name"],
        report_type=_report_type(lines),
        file_number=cover["file_number"],
    )


__all__ = ["parse_npx_text"]

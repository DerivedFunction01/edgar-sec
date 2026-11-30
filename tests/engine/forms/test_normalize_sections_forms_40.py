"""Section resolution for the 40-series form families."""

from __future__ import annotations

import pytest

from edgar_sec.engine.forms.normalize import normalize_document
from tests.support.fixtures import fixture_path


@pytest.mark.parametrize(
    ("fixture", "form", "expected"),
    [
        (
            "0000912057-00-039288__a40-17f1.txt",
            "40-17F1",
            [
                "ITEM INSTRUCTIONS",
                "ITEM REPORT OF INDEPENDENT ACCOUNTANTS",
                "ITEM MANAGEMENT STATEMENT",
            ],
        ),
    ],
)
def test_form_4017f1_specimens_resolve_sections(
    fixture: str, form: str, expected: list[str]
) -> None:
    """Certificate specimens resolve the sections their bodies carry."""
    path = fixture_path(f"document/form_4017f1/{fixture}")
    res = normalize_document(path.read_bytes(), form=form, document_path=path.name)

    assert res.family == "40-17F1"
    assert res.sections is not None
    assert [s.item_identifier for s in res.sections.sections] == expected


@pytest.mark.parametrize(
    ("fixture", "form", "expected"),
    [
        (
            "0001047469-03-041537__a2125145z40-17f2a.txt",
            "40-17F2/A",
            [
                "ITEM INSTRUCTIONS",
                "ITEM REPORT OF INDEPENDENT ACCOUNTANTS",
                "ITEM MANAGEMENT STATEMENT",
            ],
        ),
    ],
)
def test_form_4017f2_specimens_resolve_sections(
    fixture: str, form: str, expected: list[str]
) -> None:
    """Certificate specimens resolve the sections their bodies carry."""
    path = fixture_path(f"document/form_4017f2/{fixture}")
    res = normalize_document(path.read_bytes(), form=form, document_path=path.name)

    assert res.family == "40-17F2"
    assert res.sections is not None
    assert [s.item_identifier for s in res.sections.sections] == expected

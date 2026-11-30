"""Section resolution for fund and report form families."""

from __future__ import annotations

import pytest

from edgar_sec.engine.forms.normalize import normalize_document
from tests.support.fixtures import fixture_path


@pytest.mark.parametrize(
    ("fixture", "expected"),
    [
        (
            "0001206212-03-000011__m09206a1e18vkza.txt",
            ["ITEM SIGNATURES", "ITEM EXHIBIT INDEX"],
        ),
    ],
)
def test_form_18k_specimens_resolve_sections(fixture: str, expected: list[str]) -> None:
    """Census specimens resolve the sections their bodies carry."""
    path = fixture_path(f"document/form_18k/{fixture}")
    res = normalize_document(path.read_bytes(), form="18-K/A", document_path=path.name)

    assert res.family == "18-K"
    assert res.sections is not None
    assert [s.item_identifier for s in res.sections.sections] == expected


@pytest.mark.parametrize(
    ("fixture", "form"),
    [
        ("0001445546-13-000978__s-6.txt", "S-6"),
        ("0000875626-03-001585__s487.txt", "487"),
    ],
)
def test_form_s6_specimens_resolve_sections(fixture: str, form: str) -> None:
    """S-6 and Rule 487 specimens resolve their prospectus sections."""
    path = fixture_path(f"document/form_s6/{fixture}")
    res = normalize_document(path.read_bytes(), form=form, document_path=path.name)

    assert res.family == "S-6"
    assert res.sections is not None
    assert [s.item_identifier for s in res.sections.sections] == [
        "ITEM SUMMARY OF ESSENTIAL INFORMATION",
        "ITEM FEE TABLE",
    ]


@pytest.mark.parametrize(
    ("fixture", "expected"),
    [
        (
            "0000355348-01-000008__0001.txt",
            [
                "ITEM NAME AND ADDRESS OF ISSUER",
                "ITEM FILE NUMBERS",
                "ITEM CALCULATION OF REGISTRATION FEE",
                "ITEM PREPAID SHARES",
                "ITEM SIGNATURES",
            ],
        ),
    ],
)
def test_form_24f2_specimens_resolve_sections(
    fixture: str, expected: list[str]
) -> None:
    """Census specimens resolve the sections their bodies carry."""
    path = fixture_path(f"document/form_24f2/{fixture}")
    res = normalize_document(path.read_bytes(), form="24F-2NT", document_path=path.name)

    assert res.family == "24F-2NT"
    assert res.sections is not None
    assert [s.item_identifier for s in res.sections.sections] == expected

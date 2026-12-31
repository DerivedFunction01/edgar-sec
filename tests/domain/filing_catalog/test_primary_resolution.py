"""Unit tests for the callable primary-document resolution."""

from __future__ import annotations

import pytest

from edgar_sec.domain.filing_catalog.primary_resolution import (
    resolve_primary_document,
)
from edgar_sec.domain.filing_catalog.schemas import (
    PATH_SOURCE_BUNDLE,
    PATH_SOURCE_PRIMARY,
)

_CIK = "898015"
_ACCESSION = "0000899681-00-000405"
_ACCESSION_FLAT = "000089968100000405"
_BASE = "https://www.sec.gov/Archives/edgar/data"


def test_true_primary_resolves_as_itself() -> None:
    resolution = resolve_primary_document(
        source_cik=_CIK,
        accession_number=_ACCESSION,
        primary_document="form10q.htm",
        archive_url="",
    )

    assert resolution.primary_document == "form10q.htm"
    assert resolution.document_path == "form10q.htm"
    assert resolution.document_path_source == PATH_SOURCE_PRIMARY
    assert resolution.archive_url == f"{_BASE}/{_CIK}/{_ACCESSION_FLAT}/form10q.htm"
    assert resolution.primary_exhibit_like is False


def test_supplied_archive_url_stands_for_a_true_primary() -> None:
    resolution = resolve_primary_document(
        source_cik=_CIK,
        accession_number=_ACCESSION,
        primary_document="form10q.htm",
        archive_url="https://example.invalid/carried.htm",
    )

    assert resolution.archive_url == "https://example.invalid/carried.htm"


def test_empty_primary_resolves_to_the_submission_bundle() -> None:
    for missing in (None, "", "   "):
        resolution = resolve_primary_document(
            source_cik=_CIK,
            accession_number=_ACCESSION,
            primary_document=missing,
            archive_url="",
        )

        assert resolution.primary_document == ""
        assert resolution.document_path == f"{_ACCESSION}.txt"
        assert resolution.document_path_source == PATH_SOURCE_BUNDLE
        assert resolution.archive_url == (
            f"{_BASE}/{_CIK}/{_ACCESSION_FLAT}/{_ACCESSION}.txt"
        )
        assert resolution.primary_exhibit_like is False


def test_placeholder_primary_is_qualified_in_the_archive_url() -> None:
    for name in ("0000.txt", "0000.htm", "0001.txt", "0001.htm"):
        resolution = resolve_primary_document(
            source_cik=_CIK,
            accession_number=_ACCESSION,
            primary_document=name,
            archive_url=f"{_BASE}/{_CIK}/{_ACCESSION_FLAT}/{name}",
        )

        assert resolution.document_path == name
        assert resolution.document_path_source == PATH_SOURCE_PRIMARY
        assert resolution.archive_url == (
            f"{_BASE}/{_CIK}/{_ACCESSION_FLAT}/{_ACCESSION}-{name}"
        )


def test_exhibit_like_primary_is_classified_without_a_locator_change() -> None:
    resolution = resolve_primary_document(
        source_cik=_CIK,
        accession_number=_ACCESSION,
        primary_document="ex-10.1.htm",
        archive_url="",
    )

    assert resolution.primary_exhibit_like is True
    assert resolution.document_path == "ex-10.1.htm"


def test_whitespace_is_trimmed_before_resolution() -> None:
    resolution = resolve_primary_document(
        source_cik=_CIK,
        accession_number=_ACCESSION,
        primary_document="  form10q.htm  ",
        archive_url="  ",
    )

    assert resolution.primary_document == "form10q.htm"
    assert resolution.document_path == "form10q.htm"


def test_missing_accession_is_refused() -> None:
    with pytest.raises(ValueError, match="requires an accession number"):
        resolve_primary_document(
            source_cik=_CIK,
            accession_number="",
            primary_document="form10q.htm",
        )

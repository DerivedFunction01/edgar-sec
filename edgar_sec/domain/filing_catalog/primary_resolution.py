"""Callable primary-document resolution for one filing-catalog row.

The single-row form of the derivation the filing catalog's materialization
applies in SQL (`build_part_unnest_query`), pinned against it by specimens.
"""

from __future__ import annotations

from dataclasses import dataclass

from edgar_sec.domain.filing_catalog.document_names import (
    is_primary_exhibit_filename,
)
from edgar_sec.domain.filing_catalog.schemas import (
    PATH_SOURCE_BUNDLE,
    PATH_SOURCE_PRIMARY,
)
from edgar_sec.domain.document.path_facts import PLACEHOLDER_PRIMARY_FILENAMES
from edgar_sec.domain.sec_urls import SEC_ARCHIVE_BASE


@dataclass(frozen=True, slots=True)
class PrimaryResolution:
    """The materialized locator fields for one catalog row."""

    primary_document: str
    document_path: str
    document_path_source: str
    archive_url: str
    primary_exhibit_like: bool


def resolve_primary_document(
    *,
    source_cik: str,
    accession_number: str,
    primary_document: str | None,
    archive_url: str | None = "",
) -> PrimaryResolution:
    """Resolve one row's primary document exactly as the materialization does.

    ``accession_number`` is the hyphenated accession the source row carries;
    whitespace-only primary and archive values count as missing.
    """
    accession = str(accession_number or "").strip()
    if not accession:
        raise ValueError("resolve_primary_document requires an accession number")
    primary = str(primary_document or "").strip() or None
    supplied_url = str(archive_url or "").strip()
    if primary is not None:
        document_path = primary
        document_path_source = PATH_SOURCE_PRIMARY
    else:
        document_path = f"{accession}.txt"
        document_path_source = PATH_SOURCE_BUNDLE
    if primary in PLACEHOLDER_PRIMARY_FILENAMES:
        archive_segment = str(source_cik or "").lstrip("0")
        accession_flat = accession.replace("-", "")
        resolved_url = (
            f"{SEC_ARCHIVE_BASE}/{archive_segment}/{accession_flat}/"
            f"{accession}-{primary}"
        )
    elif supplied_url:
        resolved_url = supplied_url
    else:
        archive_segment = str(source_cik or "").lstrip("0")
        accession_flat = accession.replace("-", "")
        resolved_url = (
            f"{SEC_ARCHIVE_BASE}/{archive_segment}/{accession_flat}/{document_path}"
        )
    return PrimaryResolution(
        primary_document=primary or "",
        document_path=document_path,
        document_path_source=document_path_source,
        archive_url=resolved_url,
        primary_exhibit_like=is_primary_exhibit_filename(primary),
    )


__all__ = ["PrimaryResolution", "resolve_primary_document"]

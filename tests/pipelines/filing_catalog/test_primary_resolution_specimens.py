"""Specimens pinning the callable resolution against the materialization.

Every fictional row runs through both forms; their derived columns must agree.
"""

from __future__ import annotations

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from edgar_sec.domain.filing_catalog.primary_resolution import (
    resolve_primary_document,
)
from edgar_sec.domain.submissions.schemas import SUBMISSION_METADATA_SCHEMA
from edgar_sec.pipelines.filing_catalog.materialization import (
    build_part_unnest_query,
)
from tests.support.duckdb import duckdb_connection

_CIK = "898015"

# One row per resolution class, plus the carried-URL and exhibit-like forms.
_FILINGS = [
    {
        "accession_number": "0000899681-00-000401",
        "filing_date": "2000-11-14",
        "form": "10-Q",
        "primary_document": "form10q.htm",
        "archive_url": "",
        "size": 100,
    },
    {
        "accession_number": "0000899681-00-000402",
        "filing_date": "2000-11-14",
        "form": "10-Q",
        "primary_document": "",
        "archive_url": "",
        "size": 100,
    },
    {
        "accession_number": "0000899681-00-000403",
        "filing_date": "2000-11-14",
        "form": "10-Q",
        "primary_document": "   ",
        "archive_url": "",
        "size": 100,
    },
    {
        "accession_number": "0000899681-00-000404",
        "filing_date": "2000-11-14",
        "form": "10-Q",
        "primary_document": "0001.htm",
        "archive_url": (
            "https://www.sec.gov/Archives/edgar/data/898015/000089968100000404/0001.htm"
        ),
        "size": 100,
    },
    {
        "accession_number": "0000899681-00-000405",
        "filing_date": "2000-11-14",
        "form": "10-Q",
        "primary_document": "0000.txt",
        "archive_url": "",
        "size": 100,
    },
    {
        "accession_number": "0000899681-00-000406",
        "filing_date": "2000-11-14",
        "form": "10-Q",
        "primary_document": "ex-10.1.htm",
        "archive_url": "",
        "size": 100,
    },
    {
        "accession_number": "0000899681-00-000407",
        "filing_date": "2000-11-14",
        "form": "10-Q",
        "primary_document": "carried.htm",
        "archive_url": "https://example.invalid/carried.htm",
        "size": 100,
    },
]


def test_callable_matches_materialization_across_the_classes(tmp_path) -> None:
    source_path = tmp_path / "source.parquet"
    pq.write_table(
        pa.Table.from_pylist(
            [{"cik": _CIK, "filings": _FILINGS}],
            schema=SUBMISSION_METADATA_SCHEMA,
        ),
        source_path,
    )

    con = duckdb_connection()
    try:
        rows = con.execute(build_part_unnest_query(str(source_path))).to_arrow_table()
    finally:
        con.close()

    materialized = {row["accession"]: row for row in rows.to_pylist()}
    assert len(materialized) == len(_FILINGS)
    for filing in _FILINGS:
        resolution = resolve_primary_document(
            source_cik=_CIK,
            accession_number=filing["accession_number"],
            primary_document=filing["primary_document"],
            archive_url=filing["archive_url"],
        )
        row = materialized[filing["accession_number"].replace("-", "")]
        assert resolution.primary_document == row["primary_document"]
        assert resolution.document_path == row["document_path"]
        assert resolution.document_path_source == row["document_path_source"]
        assert resolution.archive_url == row["archive_url"]
        assert resolution.primary_exhibit_like == row["primary_exhibit_like"]


@pytest.mark.parametrize("name", ["0000.txt", "0000.htm", "0001.txt", "0001.htm"])
def test_each_placeholder_name_is_qualified_by_both_forms(name: str) -> None:
    resolution = resolve_primary_document(
        source_cik=_CIK,
        accession_number="0000899681-00-000405",
        primary_document=name,
        archive_url="",
    )

    assert resolution.archive_url.endswith(f"0000899681-00-000405-{name}")
    assert resolution.document_path == name

"""Tests for the library taxonomy archive builder's lazy single-slice form."""

from pathlib import Path
import urllib.error

from edgar_sec.engine.xbrl.taxonomy.archive_build import (
    build_slice,
    ensure_slice,
    release_url,
    releases,
)

from tests.support.http import FakeUrlOpen
from tests.support.taxonomy import taxonomy_schema_payload

_US_GAAP_2024_URL = release_url("us-gaap", "2024")
_US_GAAP_2024_XSD = taxonomy_schema_payload("http://fasb.org/us-gaap/2024")


def _transport() -> FakeUrlOpen:
    transport = FakeUrlOpen()
    assert _US_GAAP_2024_URL is not None
    transport.register(_US_GAAP_2024_URL, _US_GAAP_2024_XSD)
    return transport


def test_ensure_slice_builds_only_the_needed_vintage(tmp_path: Path) -> None:
    """A first need for us-gaap 2024 fetches that release and no other."""
    transport = _transport()
    outcome = ensure_slice(
        "us-gaap",
        "2024",
        "us-gaap",
        out_dir=tmp_path / "archive",
        source_cache_dir=tmp_path / "src",
        urlopen=transport,
    )
    assert outcome.status == "built"
    assert (tmp_path / "archive" / "us-gaap" / "2024.parquet").is_file()
    assert transport.calls == [_US_GAAP_2024_URL]
    assert not (tmp_path / "archive" / "dei").exists()
    assert not (tmp_path / "archive" / "srt").exists()


def test_ensure_slice_cache_hit_fetches_nothing(tmp_path: Path) -> None:
    """A slice already built is present on the next need, with no refetch."""
    transport = _transport()
    first = ensure_slice(
        "us-gaap",
        "2024",
        "us-gaap",
        out_dir=tmp_path / "archive",
        source_cache_dir=tmp_path / "src",
        urlopen=transport,
    )
    second = ensure_slice(
        "us-gaap",
        "2024",
        "us-gaap",
        out_dir=tmp_path / "archive",
        source_cache_dir=tmp_path / "src",
        urlopen=transport,
    )
    assert first.status == "built"
    assert second.status == "present"
    assert transport.calls == [_US_GAAP_2024_URL]


def test_ensure_slice_offline_is_a_failed_outcome_naming_the_fetch(
    tmp_path: Path,
) -> None:
    """An unreachable release answers failed, naming its URL, never raising."""
    transport = FakeUrlOpen(error=urllib.error.URLError("offline"))
    outcome = ensure_slice(
        "us-gaap",
        "2024",
        "us-gaap",
        out_dir=tmp_path / "archive",
        source_cache_dir=tmp_path / "src",
        urlopen=transport,
    )
    assert outcome.status == "failed"
    message = outcome.failure_message
    assert message is not None
    assert "us-gaap 2024" in message
    assert _US_GAAP_2024_URL is not None and _US_GAAP_2024_URL in message
    assert not (tmp_path / "archive" / "us-gaap" / "2024.parquet").exists()


def test_ensure_slice_unknown_release_fetches_nothing(tmp_path: Path) -> None:
    """An unpublished vintage (dei 2009) is unknown and makes no fetch."""
    transport = _transport()
    outcome = ensure_slice(
        "dei",
        "2009",
        "dei",
        out_dir=tmp_path / "archive",
        source_cache_dir=tmp_path / "src",
        urlopen=transport,
    )
    assert outcome.status == "unknown"
    assert outcome.failure_message is None
    assert transport.calls == []


def test_build_slice_writes_the_parsed_declarations(tmp_path: Path) -> None:
    """One built slice carries the schema's declarations as parquet rows."""
    import pyarrow.parquet as pq

    transport = _transport()
    rows = build_slice(
        "us-gaap",
        "2024",
        "us-gaap",
        cache_dir=tmp_path / "src",
        out_dir=tmp_path / "archive",
        urlopen=transport,
    )
    assert rows == 2
    slice_file = tmp_path / "archive" / "us-gaap" / "2024.parquet"
    written = pq.read_table(slice_file).to_pylist()
    assert {row["concept_qname"] for row in written} == {
        "us-gaap:Assets",
        "us-gaap:Liabilities",
    }
    assert {row["namespace_uri"] for row in written} == {"http://fasb.org/us-gaap/2024"}
    # The downloaded schema persists in the source cache for later builds.
    assert (tmp_path / "src" / "xsd" / "us-gaap" / "2024.xsd").is_file()


def test_release_inventory_covers_the_current_slices() -> None:
    """Every current slice the resolver derives prefixes from is published."""
    from edgar_sec.engine.xbrl.taxonomy.archive import CURRENT_SLICES

    inventory = {(taxonomy, version) for taxonomy, version, _url in releases()}
    assert set(CURRENT_SLICES) <= inventory

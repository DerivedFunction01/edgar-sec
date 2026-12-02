"""Tests for the archive resolver's lazy build, cache, and fallback form.

The paths seam is stubbed to an empty package tree plus a tmp cache —
the installed form — and the urllib transport is faked: fully offline.
"""

from pathlib import Path
from types import SimpleNamespace
import urllib.error
import urllib.request

import pytest

from edgar_sec.engine.xbrl.taxonomy import archive
from edgar_sec.engine.xbrl.taxonomy.archive_build import release_url

from tests.support.http import FakeUrlOpen
from tests.support.taxonomy import taxonomy_schema_payload


@pytest.fixture
def installed_form(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """An archive layout with an empty package tree and an empty cache."""
    stub = SimpleNamespace(
        default_taxonomy_archive_dir=tmp_path / "package" / "archive",
        taxonomy_archive_cache_dir=tmp_path / "cache" / "archive",
        taxonomy_archive_source_cache_dir=tmp_path / "cache" / "src",
    )
    monkeypatch.setattr(archive, "resolve_xbrl_paths", lambda: stub)
    archive._FETCH_FAILURES.clear()
    archive.archived_taxonomies.cache_clear()
    archive.standard_prefixes.cache_clear()
    archive.core_prefixes.cache_clear()
    yield stub
    archive._FETCH_FAILURES.clear()
    archive.archived_taxonomies.cache_clear()
    archive.standard_prefixes.cache_clear()
    archive.core_prefixes.cache_clear()


def _serve(transport: FakeUrlOpen, taxonomy: str, version: str) -> str:
    """Register one release's schema payload on the fake transport."""
    url = release_url(taxonomy, version)
    assert url is not None
    transport.register(
        url, taxonomy_schema_payload(f"http://example.org/{taxonomy}/{version}")
    )
    return url


def test_first_need_builds_one_vintage_and_answers_served(
    installed_form: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """load_slice on an empty cache fetches and builds only its vintage."""
    transport = FakeUrlOpen()
    url = _serve(transport, "us-gaap", "2024")
    monkeypatch.setattr(urllib.request, "urlopen", transport)

    declarations = archive.load_slice("us-gaap", "2024")

    assert {d.concept_qname for d in declarations} == {
        "us-gaap:Assets",
        "us-gaap:Liabilities",
    }
    assert transport.calls == [url]
    cache_slice = installed_form.taxonomy_archive_cache_dir / "us-gaap" / "2024.parquet"
    assert cache_slice.is_file()
    assert archive.slice_path("us-gaap", "2024") == cache_slice
    assert archive.archive_fetch_failure("us-gaap", "2024") is None


def test_cache_hit_refetches_nothing(
    installed_form: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A persisted cache slice answers the next need with no new fetch."""
    transport = FakeUrlOpen()
    url = _serve(transport, "us-gaap", "2024")
    monkeypatch.setattr(urllib.request, "urlopen", transport)

    assert archive.load_slice("us-gaap", "2024")
    assert archive.load_slice("us-gaap", "2024")
    assert archive.table_for_namespaces({"us-gaap": "http://fasb.org/us-gaap/2024"})

    assert transport.calls == [url]


def test_table_for_namespaces_builds_only_the_declared_vintages(
    installed_form: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A us-gaap 2024 filing table builds no other taxonomy's slice."""
    transport = FakeUrlOpen()
    url = _serve(transport, "us-gaap", "2024")
    _serve(transport, "dei", "2024")
    monkeypatch.setattr(urllib.request, "urlopen", transport)

    table = archive.table_for_namespaces({"us-gaap": "http://fasb.org/us-gaap/2024"})

    assert table["us-gaap:Assets"] == "xbrli:monetaryItemType"
    assert transport.calls == [url]
    assert not (installed_form.taxonomy_archive_cache_dir / "dei").exists()


def test_prefix_derivation_builds_only_the_current_slices(
    installed_form: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Prefix sets derive from the current slices, not the release set."""
    transport = FakeUrlOpen()
    for taxonomy, version in archive.CURRENT_SLICES:
        _serve(transport, taxonomy, version)
    monkeypatch.setattr(urllib.request, "urlopen", transport)

    assert archive.core_prefixes() == frozenset({"us-gaap", "dei", "srt"})
    assert archive.standard_prefixes() == frozenset(archive.TAXONOMY_PREFIXES.values())
    assert len(transport.calls) == len(archive.CURRENT_SLICES)
    built = {
        (path.parent.name, path.stem)
        for path in installed_form.taxonomy_archive_cache_dir.rglob("*.parquet")
    }
    assert built == set(archive.CURRENT_SLICES)


def test_offline_first_need_is_coded_absence_naming_the_fetch(
    installed_form: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the network down, loaders answer empty and the failure is named."""
    transport = FakeUrlOpen(error=urllib.error.URLError("offline"))
    monkeypatch.setattr(urllib.request, "urlopen", transport)

    assert archive.load_slice("us-gaap", "2024") == ()
    namespaces = {"us-gaap": "http://fasb.org/us-gaap/2024"}
    assert archive.table_for_namespaces(namespaces) == {}

    failure = archive.archive_fetch_failure("us-gaap", "2024")
    assert failure is not None
    assert "taxonomy archive fetch failed for us-gaap 2024" in failure
    url = release_url("us-gaap", "2024")
    assert url is not None and url in failure
    assert failure in archive.archive_fetch_failures()
    # The coded-absent derivation still answers: no taxonomies archived.
    assert archive.archived_taxonomies() == ()


def test_unpublished_vintage_is_absence_without_a_failure(
    installed_form: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """dei 2009 has no release: empty answer, no fetch, no named failure."""
    transport = FakeUrlOpen()
    monkeypatch.setattr(urllib.request, "urlopen", transport)

    assert archive.load_slice("dei", "2009") == ()
    assert transport.calls == []
    assert archive.archive_fetch_failure("dei", "2009") is None

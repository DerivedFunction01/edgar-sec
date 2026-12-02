"""Tests for the operator's bulk-archive and cache-lifecycle rows."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from edgar_sec.apps.client.operator import operator
from edgar_sec.apps.client.operator import operator_session
from edgar_sec.apps.client.operator import operator_execution
from edgar_sec.apps.client.snapshots import SnapshotConsole
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.infra.storage.dag.manifest import DAGNodeManifest
from edgar_sec.pipelines.document_acquisition.paths import (
    resolve_acquisition_paths,
)

_DATASET_SOURCES = ("bdc_datasets", "mfrr_datasets", "nmfp_datasets")


def _reference(source_id: str, tmp_path: Path):
    manifest = SimpleNamespace(
        source_id=source_id,
        source_url="https://example.test/archive.zip",
        sha256="ab" * 32,
        byte_size=1234,
        member_count=2,
        fetched_at="2026-01-02T00:00:00Z",
        sec_last_modified=None,
    )
    return SimpleNamespace(manifest=manifest, path=tmp_path / source_id / "archive.zip")


class _FakeFacade:
    """Facade stand-in over a fake bulk store with dataset-shaped ids."""

    def __init__(self, tmp_path: Path, extra_members: dict | None = None) -> None:
        self.artifacts_root = tmp_path
        self._tmp_path = tmp_path
        self.calls: list[str] = []
        self.stats: dict | None = {
            "responses": {"entries": 3, "bytes": 42},
            "content_cache": {"hits": 2},
        }
        self._members: dict[str, dict[str, bytes]] = {
            source_id: {"sub.tsv": b"hello member"} for source_id in _DATASET_SOURCES
        }
        self._members.update(extra_members or {})
        self.snapshot_console: SnapshotConsole | None = None

    @property
    def snapshots(self):
        return self.snapshot_console

    def bulk_archive_sources(self):
        return list(self._members)

    def bulk_archive(self, source_id, sha256=None):
        if source_id in self._members:
            return _reference(source_id, self._tmp_path)
        return None

    def bulk_archive_member(self, source_id, member):
        if source_id not in self._members:
            return None
        payload = self._members[source_id].get(member)
        if payload is None:
            raise ValueError(f"member {member!r} is not in archive")
        return payload

    def cache_stats(self):
        return self.stats

    def clear_cache(self):
        self.calls.append("clear_cache")
        return {"documents": 1, "responses": 2}

    def vacuum_cache(self):
        self.calls.append("vacuum_cache")


def _session(tmp_path: Path) -> tuple[operator_session.ClientSession, _FakeFacade]:
    facade = _FakeFacade(tmp_path)
    return operator_session.ClientSession(facade=facade), facade


def _snapshot_session(tmp_path: Path, publish: bool = True):
    session, facade = _session(tmp_path)
    if publish:
        paths = resolve_acquisition_paths(artifacts_root=tmp_path)
        catalog = DAGCatalog(paths.snapshots_root)
        catalog.publish_node(
            DAGNodeManifest(
                snapshot_id="snap-001",
                kind="checkpoint",
                parents=(),
                checkpoint_anchor_id="snap-001",
                lineage_depth=0,
                created_at="2026-01-01T00:00:00Z",
                relations={},
                logical_fingerprint="",
            ),
            branch_name="main",
        )
    facade.snapshot_console = SnapshotConsole(artifacts_root=tmp_path)
    return session, facade


def test_snapshot_tag_registered_and_registry_count_is_64() -> None:
    assert len(operator.REGISTRY) == 64
    assert operator.REGISTRY["snapshot_tag"].effect == "external"


def test_snapshot_tag_tags_existing_snapshot_through_console(tmp_path) -> None:
    session, facade = _snapshot_session(tmp_path)
    options = {
        "name": "v1.0",
        "snapshot_id": "snap-001",
        "message": "initial release",
    }
    result = operator_execution.execute_by_id("snapshot_tag", session, options)
    assert result.error_code is None
    assert result.data["tag"] == "v1.0"
    assert result.data["snapshot"] == "snap-001"
    tag = facade.snapshot_console.get_tag("v1.0")
    assert tag is not None
    assert tag["snapshot_id"] == "snap-001"
    assert tag["message"] == "initial release"


def test_snapshot_tag_defaults_to_main_tip(tmp_path) -> None:
    session, facade = _snapshot_session(tmp_path)
    result = operator_execution.execute_by_id(
        "snapshot_tag", session, {"name": "tip-tag"}
    )
    assert result.error_code is None
    assert result.data["snapshot"] == "snap-001"
    assert facade.snapshot_console.get_tag("tip-tag") is not None


def test_snapshot_tag_unknown_snapshot_is_not_found(tmp_path) -> None:
    session, facade = _snapshot_session(tmp_path)
    options = {"name": "v9", "snapshot_id": "snap-missing"}
    result = operator_execution.execute_by_id("snapshot_tag", session, options)
    assert result.error_code == "not_found"
    assert facade.snapshot_console.get_tag("v9") is None


def test_snapshot_tag_requires_a_name(tmp_path) -> None:
    session, _ = _snapshot_session(tmp_path)
    result = operator_execution.execute_by_id("snapshot_tag", session, {})
    assert result.error_code == "invalid_options"


def test_snapshot_tag_empty_store_absent_names_populating_route(tmp_path) -> None:
    session, _ = _snapshot_session(tmp_path, publish=False)
    result = operator_execution.execute_by_id("snapshot_tag", session, {"name": "v1.0"})
    assert result.error_code == "absent"
    assert result.data["present"] is False
    message = result.to_payload()["message"]
    assert "pipeline/snapshot runs" in message
    assert "reads and tags" in message


def test_state_rows_effects() -> None:
    assert operator.REGISTRY["bulk_archive"].effect == "reads_state"
    assert operator.REGISTRY["bulk_archive_member"].effect == "reads_state"
    assert operator.REGISTRY["cache_state"].effect == "reads_state"
    assert operator.REGISTRY["cache_clear"].effect == "destructive"
    assert operator.REGISTRY["cache_vacuum"].effect == "destructive"


def test_bulk_archive_lists_dataset_sources_by_id(tmp_path) -> None:
    session, _ = _session(tmp_path)
    result = operator_execution.execute_by_id("bulk_archive", session, {})
    assert result.error_code is None
    listed = [entry["source_id"] for entry in result.data["sources"]]
    assert listed == sorted(_DATASET_SOURCES)
    assert result.total == 3


def test_bulk_archive_lists_source_when_facade_root_is_none(
    tmp_path, monkeypatch
) -> None:
    from edgar_sec.pipelines.metadata_sync.paths import resolve_metadata_paths

    artifacts_root = tmp_path / "artifacts"
    bulk_root = resolve_metadata_paths(artifacts_root).bulk_archives_root
    sha_dir = bulk_root / "submissions_bulk" / ("ab" * 32)
    sha_dir.mkdir(parents=True)

    class _ProductionShapeFacade:
        """Real Edgar shape: artifacts_root None, no bulk providers."""

        artifacts_root = None

        def bulk_archive(self, source_id, sha256=None):
            if source_id == "submissions_bulk":
                return _reference(source_id, tmp_path)
            return None

    facade = _ProductionShapeFacade()
    assert facade.artifacts_root is None
    assert not hasattr(facade, "bulk_archive_sources")
    assert not hasattr(facade, "bulk_sources")
    assert not hasattr(facade, "archive_sources")
    monkeypatch.setattr(
        "edgar_sec.foundation.runtime.paths.resolve_paths",
        lambda: SimpleNamespace(artifacts_root=artifacts_root),
    )
    session = operator_session.ClientSession(facade=facade)
    result = operator_execution.execute_by_id("bulk_archive", session, {})
    assert result.error_code is None
    assert result.data["present"] is True
    listed = [entry["source_id"] for entry in result.data["sources"]]
    assert listed == ["submissions_bulk"]


def test_bulk_archive_manifest_as_key_value_rows(tmp_path) -> None:
    session, _ = _session(tmp_path)
    options = {"source_id": "bdc_datasets"}
    result = operator_execution.execute_by_id("bulk_archive", session, options)
    assert result.error_code is None
    assert result.data["manifest"]["member_count"] == 2
    assert result.data["manifest"]["sha256"] == "ab" * 32
    labels = [row.label for row in result.components]
    assert "members" in labels
    assert "sha256" in labels


def test_bulk_archive_unstored_source_is_absent(tmp_path) -> None:
    session, _ = _session(tmp_path)
    result = operator_execution.execute_by_id(
        "bulk_archive", session, {"source_id": "nope"}
    )
    assert result.error_code == "absent"
    assert result.data["present"] is False


def _facts_session(tmp_path: Path) -> operator_session.ClientSession:
    facade = _FakeFacade(
        tmp_path,
        extra_members={"companyfacts_bulk": {"CIK0000320193.json": b'{"cik": 320193}'}},
    )
    return operator_session.ClientSession(facade=facade)


def test_bulk_archive_companyfacts_source_arrives_by_data(tmp_path) -> None:
    session = _facts_session(tmp_path)
    result = operator_execution.execute_by_id("bulk_archive", session, {})
    assert result.error_code is None
    listed = [entry["source_id"] for entry in result.data["sources"]]
    assert "companyfacts_bulk" in listed
    assert listed == sorted([*_DATASET_SOURCES, "companyfacts_bulk"])

    manifest = operator_execution.execute_by_id(
        "bulk_archive", session, {"source_id": "companyfacts_bulk"}
    )
    assert manifest.error_code is None
    assert manifest.data["source_id"] == "companyfacts_bulk"
    assert manifest.data["manifest"]["member_count"] == 2

    member = operator_execution.execute_by_id(
        "bulk_archive_member",
        session,
        {"source_id": "companyfacts_bulk", "member": "CIK0000320193.json"},
    )
    assert member.error_code is None
    assert member.data["bytes"] == len(b'{"cik": 320193}')
    assert member.data["present"] is True


def test_bulk_member_reads_bytes_through_dataset_source(tmp_path) -> None:
    session, _ = _session(tmp_path)
    options = {"source_id": "nmfp_datasets", "member": "sub.tsv"}
    result = operator_execution.execute_by_id("bulk_archive_member", session, options)
    assert result.error_code is None
    assert result.data["bytes"] == len(b"hello member")
    assert result.data["saved"] is False


def test_bulk_member_save_reports_path_and_size(tmp_path) -> None:
    session, _ = _session(tmp_path)
    target = tmp_path / "out" / "sub.tsv"
    options = {
        "source_id": "mfrr_datasets",
        "member": "sub.tsv",
        "save_path": str(target),
    }
    result = operator_execution.execute_by_id("bulk_archive_member", session, options)
    assert result.error_code is None
    assert result.data["saved"] is True
    assert result.data["save_path"] == str(target)
    assert result.data["size"] == len(b"hello member")
    assert target.read_bytes() == b"hello member"


def test_bulk_member_unknown_member_is_not_found(tmp_path) -> None:
    session, _ = _session(tmp_path)
    options = {"source_id": "bdc_datasets", "member": "missing.tsv"}
    result = operator_execution.execute_by_id("bulk_archive_member", session, options)
    assert result.error_code == "not_found"


def test_bulk_member_unstored_source_is_absent(tmp_path) -> None:
    session, _ = _session(tmp_path)
    options = {"source_id": "nope", "member": "sub.tsv"}
    result = operator_execution.execute_by_id("bulk_archive_member", session, options)
    assert result.error_code == "absent"
    assert result.data["present"] is False


def test_cache_state_renders_both_tiers(tmp_path) -> None:
    session, _ = _session(tmp_path)
    result = operator_execution.execute_by_id("cache_state", session, {})
    assert result.error_code is None
    labels = [row.label for row in result.components]
    assert "responses.entries" in labels
    assert "content_cache.hits" in labels
    assert result.data["stats"]["responses"]["entries"] == 3


def test_cache_state_unavailable_is_absent(tmp_path) -> None:
    session, facade = _session(tmp_path)
    facade.stats = None
    result = operator_execution.execute_by_id("cache_state", session, {})
    assert result.error_code == "absent"
    assert result.data["present"] is False


def test_cache_clear_refuses_without_the_exact_token(tmp_path) -> None:
    session, facade = _session(tmp_path)
    for confirm in ("", "cache", "cache_vacuum", " CACHE_CLEAR "):
        options = {"confirm": confirm}
        result = operator_execution.execute_by_id("cache_clear", session, options)
        assert result.error_code == "refused"
    assert facade.calls == []


def test_cache_clear_with_the_typed_token(tmp_path) -> None:
    session, facade = _session(tmp_path)
    options = {"confirm": "cache_clear"}
    result = operator_execution.execute_by_id("cache_clear", session, options)
    assert result.error_code is None
    assert result.data["cleared"] == {"documents": 1, "responses": 2}
    assert facade.calls == ["clear_cache"]


def test_cache_vacuum_refuses_without_the_exact_token(tmp_path) -> None:
    session, facade = _session(tmp_path)
    options = {"confirm": "cache_clear"}
    result = operator_execution.execute_by_id("cache_vacuum", session, options)
    assert result.error_code == "refused"
    assert facade.calls == []


def test_cache_vacuum_with_the_typed_token(tmp_path) -> None:
    session, facade = _session(tmp_path)
    options = {"confirm": "cache_vacuum"}
    result = operator_execution.execute_by_id("cache_vacuum", session, options)
    assert result.error_code is None
    assert result.data["vacuumed"] is True
    assert facade.calls == ["vacuum_cache"]


# --- snapshot_create (Lane B) ---

from edgar_sec.apps.client.models import FilingsResult
from edgar_sec.apps.client.operator import operator_provenance
from edgar_sec.domain.document.aggregate import FilingAggregate
from edgar_sec.domain.identity import AccessionNumber, Cik


def _create_acc(number: int) -> str:
    return f"{number:010d}-24-{number:06d}"


def _create_result(tmp_path: Path, rows: list[tuple[int, str]]) -> FilingsResult:
    cik = Cik.from_raw(320193)
    items = tuple(
        FilingAggregate(
            accession=AccessionNumber.from_any(_create_acc(number)),
            primary_cik=cik,
            ciks=(cik,),
            form=form,
            filing_date=f"2024-01-{number:02d}",
            primary_document_path=f"doc-{number}.htm",
        )
        for number, form in rows
    )
    return FilingsResult(
        run_id="run-create",
        plan_id="plan-create",
        target_parquet_glob="",
        run_state_sqlite_path=tmp_path / "state.sqlite",
        artifacts_root=tmp_path,
        items=items,
    )


def _create_session(tmp_path: Path):
    session, facade = _snapshot_session(tmp_path, publish=False)
    result = _create_result(tmp_path, [(1, "10-K"), (2, "10-Q"), (3, "10-K")])
    session.add_set(
        "main",
        frozenset({_create_acc(1), _create_acc(2), _create_acc(3)}),
        result=result,
    )
    return session, facade


def test_snapshot_create_registered_with_external_effect() -> None:
    spec = operator.REGISTRY["snapshot_create"]
    assert spec.label == "Create snapshot"
    assert spec.effect == "external"


def test_snapshot_create_publishes_working_set_snapshot(tmp_path) -> None:
    session, facade = _create_session(tmp_path)
    result = operator_execution.execute_by_id("snapshot_create", session, {})
    assert result.error_code is None
    assert result.data["set"] == "main"
    assert result.data["count"] == 3
    assert result.data["branch"] == "main"
    snapshot_id = result.data["snapshot_id"]
    assert snapshot_id.startswith("snap_")
    assert result.hints == ("snapshot_list", "snapshot_checkout")
    console = facade.snapshot_console
    assert console.current() == snapshot_id
    paths = resolve_acquisition_paths(artifacts_root=tmp_path)
    manifest = DAGCatalog(paths.snapshots_root).get_manifest(snapshot_id)
    assert manifest is not None
    assert manifest.kind == "checkpoint"
    assert manifest.metadata["source"] == "snapshot_create"
    assert manifest.metadata["set"] == "main"
    parts = manifest.relations["working_set"]
    assert len(parts) == 1
    assert parts[0].row_count == 3
    rows = console.working_set_rows(snapshot_id)
    assert rows == [
        {
            "accession": _create_acc(1),
            "cik": "320193",
            "form": "10-K",
            "primary_document": "doc-1.htm",
        },
        {
            "accession": _create_acc(2),
            "cik": "320193",
            "form": "10-Q",
            "primary_document": "doc-2.htm",
        },
        {
            "accession": _create_acc(3),
            "cik": "320193",
            "form": "10-K",
            "primary_document": "doc-3.htm",
        },
    ]


def test_snapshot_create_list_and_checkout_round_trip(tmp_path) -> None:
    session, facade = _create_session(tmp_path)
    created = operator_execution.execute_by_id("snapshot_create", session, {})
    snapshot_id = created.data["snapshot_id"]
    listed = operator_execution.execute_by_id("snapshot_list", session, {})
    assert listed.error_code is None
    assert listed.data["snapshots"][0]["snapshot_id"] == snapshot_id
    checkout = operator_execution.execute_by_id(
        "snapshot_checkout", session, {"selector": snapshot_id}
    )
    assert checkout.error_code is None
    assert session.read_context.snapshot == snapshot_id


def test_snapshot_create_from_named_non_current_set(tmp_path) -> None:
    session, facade = _create_session(tmp_path)
    session.add_set("other", [_create_acc(9)])
    assert session.current_set_name == "other"
    result = operator_execution.execute_by_id(
        "snapshot_create", session, {"set_name": "main"}
    )
    assert result.error_code is None
    assert result.data["set"] == "main"
    assert result.data["count"] == 3
    rows = facade.snapshot_console.working_set_rows(result.data["snapshot_id"])
    assert [row["accession"] for row in rows] == [
        _create_acc(1),
        _create_acc(2),
        _create_acc(3),
    ]


def test_snapshot_create_accession_only_rows_without_result(tmp_path) -> None:
    session, facade = _snapshot_session(tmp_path, publish=False)
    session.add_set("bare", [_create_acc(5), _create_acc(4)])
    result = operator_execution.execute_by_id("snapshot_create", session, {})
    assert result.error_code is None
    rows = facade.snapshot_console.working_set_rows(result.data["snapshot_id"])
    assert rows == [
        {
            "accession": _create_acc(4),
            "cik": "",
            "form": "",
            "primary_document": "",
        },
        {
            "accession": _create_acc(5),
            "cik": "",
            "form": "",
            "primary_document": "",
        },
    ]


def test_snapshot_create_missing_set_is_not_found(tmp_path) -> None:
    session, _ = _snapshot_session(tmp_path, publish=False)
    result = operator_execution.execute_by_id(
        "snapshot_create", session, {"set_name": "ghost"}
    )
    assert result.error_code == "not_found"
    no_current = operator_execution.execute_by_id("snapshot_create", session, {})
    assert no_current.error_code == "not_found"


def test_snapshot_create_empty_set_is_refused(tmp_path) -> None:
    session, facade = _snapshot_session(tmp_path, publish=False)
    session.add_set("empty", [])
    result = operator_execution.execute_by_id("snapshot_create", session, {})
    assert result.error_code == "refused"
    assert facade.snapshot_console.list() == []


def test_snapshot_create_branch_pointer_moves_and_parents_tip(tmp_path) -> None:
    session, facade = _create_session(tmp_path)
    first = operator_execution.execute_by_id("snapshot_create", session, {})
    first_id = first.data["snapshot_id"]
    session.add_set("main", [_create_acc(7)])
    second = operator_execution.execute_by_id("snapshot_create", session, {})
    second_id = second.data["snapshot_id"]
    assert second_id != first_id
    console = facade.snapshot_console
    assert console.current() == second_id
    paths = resolve_acquisition_paths(artifacts_root=tmp_path)
    manifest = DAGCatalog(paths.snapshots_root).get_manifest(second_id)
    assert manifest is not None
    assert manifest.kind == "delta"
    assert manifest.parents[0].snapshot_id == first_id
    assert manifest.checkpoint_anchor_id == first_id
    assert manifest.lineage_depth == 1
    alt = operator_execution.execute_by_id(
        "snapshot_create", session, {"branch": "alt"}
    )
    assert alt.error_code is None
    assert console.current("alt") == alt.data["snapshot_id"]
    assert console.current() == second_id


def test_snapshot_create_records_seed_provenance_in_metadata(tmp_path) -> None:
    session, facade = _snapshot_session(tmp_path, publish=False)
    operator_provenance.store_working_set(
        session,
        "seeded",
        [_create_acc(1)],
        seed=operator_provenance.SeedProvenance(forms=("10-K",), limit=5),
    )
    result = operator_execution.execute_by_id(
        "snapshot_create", session, {"set_name": "seeded"}
    )
    assert result.error_code is None
    paths = resolve_acquisition_paths(artifacts_root=tmp_path)
    manifest = DAGCatalog(paths.snapshots_root).get_manifest(result.data["snapshot_id"])
    assert manifest is not None
    assert manifest.metadata["seed_provenance"] == {
        "tickers": [],
        "ciks": [],
        "accessions": [],
        "forms": ["10-K"],
        "dates": None,
        "limit": 5,
    }


def test_working_set_rows_none_for_acquisition_snapshot(tmp_path) -> None:
    session, facade = _snapshot_session(tmp_path, publish=True)
    assert facade.snapshot_console.working_set_rows("snap-001") is None
    assert facade.snapshot_console.working_set_rows("missing") is None


# --- bulk_fetch (Lane C) ---

from edgar_sec.apps.client.facade import Edgar
from edgar_sec.apps.client.operator import operator_run_records
from edgar_sec.infra.storage.bulk_archive import BulkArchiveStore
from edgar_sec.pipelines.datasets import ingest as datasets_ingest
from edgar_sec.pipelines.datasets.ingest import dataset_url, import_local_archive
from edgar_sec.pipelines.datasets.paths import resolve_datasets_paths
from edgar_sec.pipelines.datasets.specs import spec_for
from tests.support.fixtures import fixture_path

_MFRR_VINTAGE = "2010q4"
_MFRR_FIXTURE = "datasets/mfrr_2010q4_specimen.zip"


def _bulk_session(tmp_path: Path) -> operator_session.ClientSession:
    return operator_session.ClientSession(facade=Edgar(artifacts_root=tmp_path))


def _no_download(monkeypatch) -> list:
    calls: list = []

    def fail_import(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("import_vintage must not run for a stored vintage")

    monkeypatch.setattr(datasets_ingest, "import_vintage", fail_import)
    return calls


def test_bulk_fetch_registered_with_external_effect() -> None:
    spec = operator.REGISTRY["bulk_fetch"]
    assert spec.effect == "external"
    assert spec.result_kind == "key_value"


def test_bulk_fetch_already_present_short_circuits(tmp_path, monkeypatch) -> None:
    spec = spec_for("mfrr")
    url = dataset_url(spec, _MFRR_VINTAGE)
    paths = resolve_datasets_paths(tmp_path)
    store = BulkArchiveStore(paths.bulk_archives_root)
    stored = store.put_file(spec.source_id, fixture_path(_MFRR_FIXTURE), source_url=url)
    calls = _no_download(monkeypatch)
    session = _bulk_session(tmp_path)
    result = operator_execution.execute_by_id(
        "bulk_fetch", session, {"set_id": "mfrr", "vintage": _MFRR_VINTAGE}
    )
    assert result.error_code is None
    assert calls == []
    assert result.data["already_present"] is True
    assert result.data["sha256"] == stored.sha256
    assert result.data["byte_size"] == stored.manifest.byte_size
    assert result.data["member_count"] == stored.manifest.member_count
    assert result.data["source_url"] == url
    assert result.hints == ("bulk_archive", "bulk_archive_member")
    assert operator_run_records.list_records(session) == []


def test_bulk_fetch_fresh_fetch_stores_and_records(tmp_path, monkeypatch) -> None:
    spec = spec_for("mfrr")
    url = dataset_url(spec, _MFRR_VINTAGE)

    def local_import(paths, spec_arg, vintage, *, http):
        return import_local_archive(
            paths,
            spec_arg,
            vintage,
            fixture_path(_MFRR_FIXTURE),
            source_url=url,
        )

    monkeypatch.setattr(datasets_ingest, "import_vintage", local_import)
    monkeypatch.setattr(datasets_ingest, "build_http_client", lambda: object())
    session = _bulk_session(tmp_path)
    result = operator_execution.execute_by_id(
        "bulk_fetch", session, {"set_id": "mfrr", "vintage": _MFRR_VINTAGE}
    )
    assert result.error_code is None
    assert result.data["already_present"] is False
    assert result.data["set_id"] == "mfrr"
    assert result.data["vintage"] == _MFRR_VINTAGE
    assert result.data["source_url"] == url
    assert len(result.data["archive_sha"]) == 64
    assert result.data["member_count"] is not None
    assert result.data["byte_size"] > 0
    tables = {
        table["relation"]: table["loaded_rows"] for table in result.data["tables"]
    }
    assert tables["mfrr_sub"] == 2
    assert result.data["loaded_rows"] == sum(tables.values())
    records = operator_run_records.list_records(session)
    assert len(records) == 1
    assert records[0]["operation"] == "bulk_fetch"
    assert records[0]["engine"] == "datasets"
    assert records[0]["result"]["archive_sha"] == result.data["archive_sha"]
    read_back = operator_execution.execute_by_id(
        "bulk_archive", session, {"source_id": spec.source_id}
    )
    assert read_back.error_code is None
    assert read_back.data["manifest"]["sha256"] == result.data["archive_sha"]
    assert read_back.data["manifest"]["source_url"] == url


def test_bulk_fetch_unknown_set_is_invalid_options(tmp_path) -> None:
    session = _bulk_session(tmp_path)
    result = operator_execution.execute_by_id(
        "bulk_fetch", session, {"set_id": "nope", "vintage": _MFRR_VINTAGE}
    )
    assert result.error_code == "invalid_options"
    assert "unknown dataset set" in result.data["message"]
    assert "mfrr" in result.data["message"]


def test_bulk_fetch_requires_set_and_vintage(tmp_path) -> None:
    session = _bulk_session(tmp_path)
    for options in ({}, {"set_id": "mfrr"}, {"vintage": _MFRR_VINTAGE}):
        result = operator_execution.execute_by_id("bulk_fetch", session, options)
        assert result.error_code == "invalid_options"


def test_bulk_fetch_ingest_failure_is_coded_with_record(tmp_path, monkeypatch) -> None:
    def failing_import(paths, spec_arg, vintage, *, http):
        raise RuntimeError("dataset download failed (boom): connection reset")

    monkeypatch.setattr(datasets_ingest, "import_vintage", failing_import)
    monkeypatch.setattr(datasets_ingest, "build_http_client", lambda: object())
    session = _bulk_session(tmp_path)
    result = operator_execution.execute_by_id(
        "bulk_fetch", session, {"set_id": "mfrr", "vintage": _MFRR_VINTAGE}
    )
    assert result.error_code == "external_failure"
    assert "connection reset" in result.data["message"]
    records = operator_run_records.list_records(session)
    assert len(records) == 1
    assert records[0]["operation"] == "bulk_fetch"
    assert records[0]["engine"] == "datasets"
    assert records[0]["error_code"] == "external_failure"
    assert "connection reset" in records[0]["error"]

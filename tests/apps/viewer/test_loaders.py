from __future__ import annotations

from collections.abc import Callable, Collection
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from edgar_sec.apps.viewer.loaders import (
    DAG_SOURCES,
    LOADERS,
    load_dag_catalog,
    load_sqlite_databases,
    load_transient_runs,
    run_all,
)
from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.foundation.runtime.paths import ProjectPaths
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.infra.storage.dag.manifest import DAGNodeManifest, PartDescriptor
from edgar_sec.pipelines.datasets.paths import DatasetsPaths
from edgar_sec.pipelines.document_acquisition.paths import AcquisitionPaths
from edgar_sec.pipelines.feeds.paths import FeedsPaths
from edgar_sec.pipelines.metadata_sync.paths import MetadataPaths
from tests.apps.viewer.conftest import (
    build_catalog_snapshot,
    build_document_snapshot,
    build_metadata_snapshot,
    build_sqlite_database,
    build_transient_run,
)


def _kinds(items: list) -> set[str]:
    return {item.kind for item in items}


def _phase(root: Path, phase: str) -> list:
    return [item for item in load_dag_catalog(root) if item.phase == phase]


def test_loader_registry_covers_every_published_dataset() -> None:
    assert {loader.name for loader in LOADERS} == {
        "dag_catalog",
        "sqlite",
        "transient",
    }


def test_dag_registry_covers_every_dag_publisher() -> None:
    assert {source.phase for source in DAG_SOURCES} == {
        "metadata",
        "facts",
        "series_class",
        "filing_catalog",
        "document_acquisition",
        "feeds",
        "datasets",
    }


def test_a_multipart_metadata_snapshot_is_one_record_plus_its_cik_index(
    metadata_tree: Path,
) -> None:
    found = _phase(metadata_tree, "metadata")
    assert _kinds(found) == {"metadata_snapshot", "metadata_cik_index"}
    payload = next(item for item in found if item.kind == "metadata_snapshot")
    assert len(payload.source_paths) == 2
    assert all(path.endswith(".parquet") for path in payload.source_paths)
    assert payload.revision


def test_metadata_snapshot_records_the_plan_as_run_id(metadata_tree: Path) -> None:
    payload = next(
        item
        for item in _phase(metadata_tree, "metadata")
        if item.kind == "metadata_snapshot"
    )
    assert payload.run_id == "plan-meta"


def test_a_tampered_part_removes_the_snapshot_rather_than_lying(
    metadata_tree: Path,
) -> None:
    """A digest mismatch must not yield a browsable dataset with wrong contents."""
    paths = MetadataPaths(artifacts_root=metadata_tree)
    part = paths.snapshot_part("snap-meta", "part-00000.parquet")
    part.write_bytes(b"not the published bytes")

    found = _phase(metadata_tree, "metadata")
    assert "metadata_snapshot" not in _kinds(found)
    # The CIK index has no dependency on the payload, so it survives.
    assert "metadata_cik_index" in _kinds(found)


def test_an_unpublished_metadata_run_is_invisible(metadata_tree: Path) -> None:
    """A snapshot directory without a DAG catalog record is ignored."""
    orphan = MetadataPaths(artifacts_root=metadata_tree).snapshot_dir("in-progress")
    orphan.mkdir()
    assert all(
        "in-progress" not in item.relative_path
        for item in _phase(metadata_tree, "metadata")
    )


def test_a_missing_declared_part_removes_the_snapshot(metadata_tree: Path) -> None:
    paths = MetadataPaths(artifacts_root=metadata_tree)
    paths.snapshot_part("snap-meta", "part-00001.parquet").unlink()
    assert "metadata_snapshot" not in _kinds(_phase(metadata_tree, "metadata"))


def test_catalog_snapshot_yields_profiles_and_one_targets_record(
    catalog_tree: Path,
) -> None:
    found = _phase(catalog_tree, "filing_catalog")
    assert _kinds(found) == {"catalog_profiles", "catalog_targets"}
    targets = next(item for item in found if item.kind == "catalog_targets")
    assert len(targets.source_paths) == 2


def test_profiles_and_targets_share_one_revision(catalog_tree: Path) -> None:
    """Both tables of a catalog come from the same DAG record."""
    found = _phase(catalog_tree, "filing_catalog")
    assert len({item.revision for item in found}) == 1


def test_a_transient_run_becomes_one_union_record(transient_tree: Path) -> None:
    found = load_transient_runs(transient_tree)
    assert len(found) == 1
    union = found[0]
    assert union.kind == "metadata_run_union"
    assert union.run_id == "run-1"
    assert len(union.source_paths) == 3


def test_a_single_chunk_is_listed_as_itself_not_a_union(
    artifacts_root: Path,
) -> None:
    build_transient_run(artifacts_root, chunk_count=1)
    found = load_transient_runs(artifacts_root)
    assert [item.kind for item in found] == ["metadata_chunk"]


def test_union_revision_changes_when_a_chunk_arrives(transient_tree: Path) -> None:
    before = load_transient_runs(transient_tree)[0].revision
    build_transient_run(transient_tree, chunk_count=4)
    after = load_transient_runs(transient_tree)[0].revision
    assert before != after


def test_sqlite_database_is_exposed_one_record_per_table(sqlite_tree: Path) -> None:
    found = load_sqlite_databases(sqlite_tree)
    assert [item.table for item in found] == ["payloads"]
    assert found[0].format == "sqlite"


def test_run_all_combines_every_loader_without_duplicates(
    full_tree: Callable[[Path], Path], artifacts_root: Path
) -> None:
    full_tree(artifacts_root)
    found = run_all(artifacts_root)
    assert len({item.id for item in found}) == len(found)


def test_run_all_ignores_an_unregistered_snapshot_directory(
    artifacts_root: Path,
) -> None:
    """An unregistered snapshot directory cannot hide or fabricate a snapshot."""
    build_metadata_snapshot(artifacts_root)
    broken = MetadataPaths(artifacts_root=artifacts_root).snapshot_dir("broken")
    broken.mkdir(parents=True)
    found = run_all(artifacts_root)
    assert any(item.kind == "metadata_snapshot" for item in found)


def test_an_empty_root_yields_nothing(artifacts_root: Path) -> None:
    assert run_all(artifacts_root) == []


# --- Rescope Step 4: the exact served surface --------------------------------
# Fixture builders for the DAG families, each in its real published shape.

_RELATION_SCHEMA = pa.schema(
    [pa.field("id", pa.int64()), pa.field("label", pa.string())]
)
_PAYLOAD_RELATION_SCHEMA = pa.schema(
    [pa.field("doc_id", pa.string()), pa.field("raw_payload", pa.binary())]
)


def _relation_table() -> pa.Table:
    return pa.table(
        {
            "id": pa.array([1, 2], pa.int64()),
            "label": pa.array(["a", "b"], pa.string()),
        },
        schema=_RELATION_SCHEMA,
    )


def _payload_table() -> pa.Table:
    return pa.table(
        {
            "doc_id": pa.array(["d1", "d2"], pa.string()),
            "raw_payload": pa.array(
                [b"<html>a</html>", b"<html>b</html>"], pa.binary()
            ),
        },
        schema=_PAYLOAD_RELATION_SCHEMA,
    )


def _publish_dag_snapshot(
    snapshots_root: Path,
    snapshot_id: str,
    relations: dict[str, pa.Table],
    *,
    layout: str,
) -> Path:
    """Write one snapshot's parts and record its manifest in the DAG catalog;
    ``layout`` selects flat vs relation-dir parts and their descriptor base.
    """
    recorded: dict[str, tuple[PartDescriptor, ...]] = {}
    for relation, table in relations.items():
        if layout == "flat":
            part_path = snapshots_root / snapshot_id / f"{relation}.parquet"
            descriptor_base = snapshots_root
        else:
            part_path = snapshots_root / snapshot_id / relation / "part-00000.parquet"
            descriptor_base = snapshots_root / snapshot_id
        part_path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(table, part_path)
        recorded[relation] = (
            PartDescriptor(
                path=part_path.relative_to(descriptor_base).as_posix(),
                sha256=file_sha256(part_path),
                row_count=table.num_rows,
                byte_size=part_path.stat().st_size,
            ),
        )
    DAGCatalog(snapshots_root).record_node(
        DAGNodeManifest(
            snapshot_id=snapshot_id,
            kind="checkpoint",
            parents=(),
            checkpoint_anchor_id=snapshot_id,
            lineage_depth=0,
            created_at="2026-01-01T00:00:00+00:00",
            relations=recorded,
            logical_fingerprint=f"fingerprint-{snapshot_id}",
            schema_versions={},
            metadata={},
        )
    )
    return snapshots_root


_FACTS_RELATIONS = ("company_facts", "fact_members", "fact_archives")
_SERIES_CLASS_RELATIONS = ("series_class_tickered", "series_class_sources")
_FEEDS_RELATIONS = ("feed_events",)
_DATASETS_RELATIONS = ("dataset_vintages", "dataset_vintage_tables", "bdc_population")
_DOCUMENT_RELATIONS = (
    "accession_ciks",
    "source_assets",
    "acquisition_slots",
    "slot_types",
    "logical_documents",
    "target_results",
    "target_slot_selections",
    "acquisition_attempts",
    "source_payloads",
    "operation_results",
    "operation_attempts",
    "representations",
    "representation_inputs",
    "payload_index",
    "binary_payloads",
    "text_payloads",
    "document_sections",
    "document_notes",
    "feed_inventory",
)
_PAYLOAD_RELATIONS = frozenset({"binary_payloads", "text_payloads"})


def build_facts_snapshot(root: Path) -> Path:
    """Publish one company-facts snapshot in the real DAG shape."""
    paths = MetadataPaths(artifacts_root=root)
    return _publish_dag_snapshot(
        paths.facts_snapshots_root,
        "snap-facts",
        {name: _relation_table() for name in _FACTS_RELATIONS},
        layout="flat",
    )


def build_series_class_snapshot(root: Path) -> Path:
    """Publish one series/class snapshot in the real DAG shape."""
    paths = MetadataPaths(artifacts_root=root)
    return _publish_dag_snapshot(
        paths.series_class_snapshots_root,
        "snap-series-class",
        {name: _relation_table() for name in _SERIES_CLASS_RELATIONS},
        layout="flat",
    )


def build_document_dag_snapshot(root: Path) -> Path:
    """Publish one document snapshot in the real DAG shape — the counterpart
    of conftest's retired ``document_storage`` builder, which no loader reads.
    """
    project = ProjectPaths(
        repo_root=root, artifacts_root=root, uploads_root=root / "uploads"
    )
    paths = AcquisitionPaths(project)
    return _publish_dag_snapshot(
        paths.snapshots_root,
        "snap-documents",
        {
            name: _payload_table() if name in _PAYLOAD_RELATIONS else _relation_table()
            for name in _DOCUMENT_RELATIONS
        },
        layout="relation_dir",
    )


def build_feeds_snapshot(root: Path) -> Path:
    """Publish one feed-ledger snapshot in the real DAG shape."""
    paths = FeedsPaths(artifacts_root=root)
    return _publish_dag_snapshot(
        paths.snapshots_root,
        "snap-feeds",
        {name: _relation_table() for name in _FEEDS_RELATIONS},
        layout="flat",
    )


def build_datasets_snapshot(root: Path) -> Path:
    """Publish one dataset-index snapshot in the real DAG shape."""
    paths = DatasetsPaths(artifacts_root=root)
    return _publish_dag_snapshot(
        paths.snapshots_root,
        "snap-datasets",
        {name: _relation_table() for name in _DATASETS_RELATIONS},
        layout="flat",
    )


_NEW_FAMILY_BUILDERS: dict[str, Callable[[Path], Path]] = {
    "facts": build_facts_snapshot,
    "series_class": build_series_class_snapshot,
    "document_acquisition": build_document_dag_snapshot,
    "feeds": build_feeds_snapshot,
    "datasets": build_datasets_snapshot,
}
_NEW_FAMILY_RELATIONS: dict[str, tuple[str, ...]] = {
    "facts": _FACTS_RELATIONS,
    "series_class": _SERIES_CLASS_RELATIONS,
    "document_acquisition": _DOCUMENT_RELATIONS,
    "feeds": _FEEDS_RELATIONS,
    "datasets": _DATASETS_RELATIONS,
}

_FAMILY_BUILDERS: dict[str, Callable[[Path], object]] = {
    "metadata": build_metadata_snapshot,
    "filing_catalog": build_catalog_snapshot,
    **_NEW_FAMILY_BUILDERS,
}


def build_every_family(root: Path, *, skip: Collection[str] = ()) -> Path:
    """Publish every registered family plus the non-DAG kinds into one root."""
    for family, build in _FAMILY_BUILDERS.items():
        if family not in skip:
            build(root)
    build_transient_run(root)
    build_sqlite_database(root)
    return root


# The spec's served surface as (phase, kind) pairs: grandfathered families
# keep alias kinds; new families take kind = relation name under their phase.
_FAMILY_KINDS: dict[str, frozenset[tuple[str, str]]] = {
    "metadata": frozenset(
        {("metadata", "metadata_snapshot"), ("metadata", "metadata_cik_index")}
    ),
    "filing_catalog": frozenset(
        {("filing_catalog", "catalog_profiles"), ("filing_catalog", "catalog_targets")}
    ),
    "facts": frozenset(("facts", name) for name in _FACTS_RELATIONS),
    "series_class": frozenset(
        ("series_class", name) for name in _SERIES_CLASS_RELATIONS
    ),
    "document_acquisition": frozenset(
        ("document_acquisition", name) for name in _DOCUMENT_RELATIONS
    ),
    "feeds": frozenset(("feeds", name) for name in _FEEDS_RELATIONS),
    "datasets": frozenset(("datasets", name) for name in _DATASETS_RELATIONS),
}
EXPECTED_KIND_SET: frozenset[tuple[str, str]] = frozenset(
    set().union(*_FAMILY_KINDS.values())
    | {("sqlite", "sqlite_table"), ("metadata", "metadata_run_union")}
)


@pytest.mark.parametrize("family", sorted(_NEW_FAMILY_BUILDERS))
def test_a_new_family_fixture_is_a_real_dag_catalog(
    artifacts_root: Path, family: str
) -> None:
    """Each fixture is a real catalog in its family's root, digests verified."""
    snapshots_root = _NEW_FAMILY_BUILDERS[family](artifacts_root)
    catalog = DAGCatalog(snapshots_root, read_only=True)
    rows = catalog.list_snapshots()
    assert len(rows) == 1
    manifest = catalog.get_manifest(str(rows[0]["snapshot_id"]))
    assert manifest is not None
    assert set(manifest.relations) == set(_NEW_FAMILY_RELATIONS[family])
    # The document family records descriptors relative to its snapshot
    # directory; the flat families record them relative to the root.
    relative_to = (
        snapshots_root / manifest.snapshot_id
        if family == "document_acquisition"
        else None
    )
    for relation in manifest.relations:
        parts = catalog.resolve_relation(
            manifest.snapshot_id, relation, relative_to=relative_to
        )
        assert parts and all(part.is_file() for part in parts)


def test_run_all_serves_the_exact_registered_kind_set(
    artifacts_root: Path,
) -> None:
    """The combined listing is exactly the spec's served surface: a family
    dropping out — or an unregistered one appearing — fails here.
    """
    build_every_family(artifacts_root)
    found = run_all(artifacts_root)
    assert len({item.id for item in found}) == len(found)
    # (phase, kind) pairs are the surface, not a count: the sqlite loader
    # legitimately emits many sqlite_table items over one root.
    assert {(item.phase, item.kind) for item in found} == EXPECTED_KIND_SET


@pytest.mark.parametrize("family", sorted(_FAMILY_KINDS))
def test_a_family_dropping_out_breaks_the_exact_kind_set(
    artifacts_root: Path, family: str
) -> None:
    """Mutation proof: with one family's fixture unpublished, its kinds are
    absent and the observed set is no longer the spec's set.
    """
    build_every_family(artifacts_root, skip={family})
    observed = {(item.phase, item.kind) for item in run_all(artifacts_root)}
    assert _FAMILY_KINDS[family].isdisjoint(observed)
    assert observed != EXPECTED_KIND_SET


def test_facts_snapshot_surfaces_every_relation(artifacts_root: Path) -> None:
    build_facts_snapshot(artifacts_root)
    found = _phase(artifacts_root, "facts")
    assert _kinds(found) == {"company_facts", "fact_members", "fact_archives"}
    assert all(item.revision for item in found)


def test_document_snapshot_surfaces_payload_relations(
    artifacts_root: Path,
) -> None:
    """A document snapshot surfaces exactly its declared relations, run id kept."""
    build_document_snapshot(artifacts_root)
    found = _phase(artifacts_root, "document_acquisition")
    assert _kinds(found) == {
        "accession_ciks",
        "logical_documents",
        "payload_index",
        "binary_payloads",
        "text_payloads",
    }
    assert all(item.run_id == "run-doc" for item in found)


def test_a_non_database_file_with_a_database_suffix_yields_no_records(
    artifacts_root: Path,
) -> None:
    """An unreadable database file is skipped, never exposed as sqlite_master."""
    bogus = artifacts_root / "stores" / "bogus.db"
    bogus.parent.mkdir(parents=True)
    bogus.write_bytes(b"this is not a sqlite database")
    assert load_sqlite_databases(artifacts_root) == []

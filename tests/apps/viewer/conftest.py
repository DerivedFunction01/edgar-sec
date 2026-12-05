"""A synthetic artifacts tree in the shapes the pipelines actually write, so
discovery is not exercised against a convenient approximation.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from edgar_sec.domain.filing_catalog.schemas import (
    PROFILE_SCHEMA_VERSION,
    TARGET_SCHEMA_VERSION,
)
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.infra.storage.dag.manifest import (
    DAGNodeManifest,
    PartDescriptor,
)
from edgar_sec.pipelines.datasets.paths import DatasetsPaths
from edgar_sec.pipelines.document_acquisition.paths import AcquisitionPaths
from edgar_sec.foundation.runtime.paths import ProjectPaths
from edgar_sec.pipelines.feeds.paths import FEED_EVENTS_FILE, FeedsPaths
from edgar_sec.pipelines.filing_catalog.paths import (
    SNAPSHOT_FILE,
    TARGETS_DIR,
    FilingCatalogPaths,
)
from edgar_sec.pipelines.metadata_sync.paths import (
    METADATA_DIR,
    MetadataPaths,
)

_INDEX_SCHEMA = pa.schema(
    [
        pa.field("doc_id", pa.string()),
        pa.field("source_cik", pa.int64()),
        pa.field("form", pa.string()),
    ]
)
_PAYLOAD_SCHEMA = pa.schema(
    [
        pa.field("doc_id", pa.string()),
        pa.field("raw_payload", pa.binary()),
    ]
)
_PROFILE_SCHEMA = pa.schema(
    [
        pa.field("cik", pa.int64()),
        pa.field("name", pa.string()),
    ]
)
_TARGET_SCHEMA = pa.schema(
    [
        pa.field("accession_number", pa.string()),
        pa.field("form", pa.string()),
    ]
)
_CIK_SCHEMA = pa.schema([pa.field("cik", pa.int64())])


def _write(path: Path, table: pa.Table) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, path)


def _sha256(path: Path) -> str:
    from edgar_sec.foundation.hashing import file_sha256

    return file_sha256(path)


def build_metadata_snapshot(
    root: Path, snapshot_id: str = "snap-meta", part_count: int = 2
) -> Path:
    """Record a multipart submissions snapshot and CIK index in SQLite."""
    paths = MetadataPaths(artifacts_root=root)
    snapshot_dir = paths.snapshot_dir(snapshot_id)
    parts: list[PartDescriptor] = []
    for index in range(part_count):
        part_path = paths.snapshot_part(snapshot_id, f"part-{index:05d}.parquet")
        _write(
            part_path,
            pa.table(
                {
                    "cik": pa.array([1000 + index, 2000 + index], pa.int64()),
                    "name": pa.array([f"CO {index}", f"INC {index}"], pa.string()),
                },
                schema=pa.schema(
                    [pa.field("cik", pa.int64()), pa.field("name", pa.string())]
                ),
            ),
        )
        parts.append(
            PartDescriptor(
                path=part_path.relative_to(snapshot_dir).as_posix(),
                sha256=_sha256(part_path),
                row_count=2,
                byte_size=part_path.stat().st_size,
            )
        )
    index_path = paths.snapshot_cik_index(snapshot_id)
    _write(
        index_path,
        pa.table({"cik": pa.array([1000, 2000], pa.int64())}, schema=_CIK_SCHEMA),
    )
    cik_descriptor = PartDescriptor(
        path=index_path.relative_to(snapshot_dir).as_posix(),
        sha256=_sha256(index_path),
        row_count=2,
        byte_size=index_path.stat().st_size,
    )
    DAGCatalog(paths.snapshots_root).record_node(
        DAGNodeManifest(
            snapshot_id=snapshot_id,
            kind="checkpoint",
            parents=(),
            checkpoint_anchor_id=snapshot_id,
            lineage_depth=0,
            created_at="2026-01-01T00:00:00+00:00",
            relations={
                "submissions": tuple(parts),
                "cik_index": (cik_descriptor,),
            },
            logical_fingerprint=f"fingerprint-{snapshot_id}",
            schema_versions={"submissions": "1"},
            metadata={
                "kind": "full",
                "plan_id": "plan-meta",
                "row_count": 2 * part_count,
                "chunk_count": part_count,
            },
        )
    )
    return DAGCatalog(paths.snapshots_root).catalog_file


def build_catalog_snapshot(root: Path, catalog_id: str = "cat-1") -> Path:
    """Record a filing catalog with profiles and two target shards in SQLite."""
    paths = FilingCatalogPaths(artifacts_root=root)
    snapshot_dir = paths.snapshot_dir(catalog_id)
    _write(
        snapshot_dir / SNAPSHOT_FILE,
        pa.table(
            {
                "cik": pa.array([1000, 2000], pa.int64()),
                "name": pa.array(["CO A", "CO B"], pa.string()),
            },
            schema=_PROFILE_SCHEMA,
        ),
    )
    targets_dir = snapshot_dir / TARGETS_DIR
    target_descriptors = []
    for index in range(2):
        part_path = targets_dir / f"part-{index:05d}.parquet"
        _write(
            part_path,
            pa.table(
                {
                    "accession_number": pa.array([f"0000-0{index}-1"], pa.string()),
                    "form": pa.array(["10-K"], pa.string()),
                },
                schema=_TARGET_SCHEMA,
            ),
        )
        target_descriptors.append(
            PartDescriptor(
                path=part_path.relative_to(paths.snapshots_root).as_posix(),
                sha256=_sha256(part_path),
                row_count=1,
                byte_size=part_path.stat().st_size,
            )
        )
    profile_path = snapshot_dir / SNAPSHOT_FILE
    catalog = DAGCatalog(paths.snapshots_root)
    catalog.record_node(
        DAGNodeManifest(
            snapshot_id=catalog_id,
            kind="checkpoint",
            parents=(),
            checkpoint_anchor_id=catalog_id,
            lineage_depth=0,
            created_at="2026-01-01T00:00:00+00:00",
            relations={
                "filing_targets": tuple(target_descriptors),
                "company_profiles": (
                    PartDescriptor(
                        path=profile_path.relative_to(paths.snapshots_root).as_posix(),
                        sha256=_sha256(profile_path),
                        row_count=2,
                        byte_size=profile_path.stat().st_size,
                    ),
                ),
            },
            logical_fingerprint=f"fingerprint-{catalog_id}",
            schema_versions={
                "filing_targets": TARGET_SCHEMA_VERSION,
                "company_profiles": PROFILE_SCHEMA_VERSION,
            },
            metadata={"form_counts": {"10-K": 2}},
        )
    )
    return catalog.catalog_file


def _record_snapshot(
    snapshots_root: Path,
    snapshot_id: str,
    relations: dict[str, tuple[PartDescriptor, ...]],
    metadata: dict | None = None,
) -> Path:
    """Record one checkpoint manifest in a DAG catalog and return its file."""
    catalog = DAGCatalog(snapshots_root)
    catalog.record_node(
        DAGNodeManifest(
            snapshot_id=snapshot_id,
            kind="checkpoint",
            parents=(),
            checkpoint_anchor_id=snapshot_id,
            lineage_depth=0,
            created_at="2026-01-01T00:00:00+00:00",
            relations=relations,
            logical_fingerprint=f"fingerprint-{snapshot_id}",
            schema_versions={},
            metadata=metadata or {},
        )
    )
    return catalog.catalog_file


def _flat_snapshot(
    snapshots_root: Path,
    snapshot_id: str,
    tables: dict[str, pa.Table],
    metadata: dict | None = None,
) -> Path:
    """Publish flat ``{snapshot_id}/{relation}.parquet`` parts and record them."""
    relations: dict[str, tuple[PartDescriptor, ...]] = {}
    for relation, table in tables.items():
        part_path = snapshots_root / snapshot_id / f"{relation}.parquet"
        _write(part_path, table)
        relations[relation] = (
            PartDescriptor(
                path=f"{snapshot_id}/{relation}.parquet",
                sha256=_sha256(part_path),
                row_count=table.num_rows,
                byte_size=part_path.stat().st_size,
            ),
        )
    return _record_snapshot(snapshots_root, snapshot_id, relations, metadata)


def _name_table() -> pa.Table:
    return pa.table(
        {
            "cik": pa.array([1000, 2000], pa.int64()),
            "name": pa.array(["CO A", "CO B"], pa.string()),
        },
        schema=_PROFILE_SCHEMA,
    )


def build_facts_snapshot(root: Path, snapshot_id: str = "facts-1") -> Path:
    """Publish a company-facts snapshot in the flat DAG shape."""
    paths = MetadataPaths(artifacts_root=root)
    return _flat_snapshot(
        paths.facts_snapshots_root,
        snapshot_id,
        {
            "company_facts": _name_table(),
            "fact_members": _name_table(),
            "fact_archives": _name_table(),
        },
    )


def build_series_class_snapshot(root: Path, snapshot_id: str = "series-1") -> Path:
    """Publish a series/class snapshot in the flat DAG shape."""
    paths = MetadataPaths(artifacts_root=root)
    return _flat_snapshot(
        paths.series_class_snapshots_root,
        snapshot_id,
        {
            "series_class_tickered": _name_table(),
            "series_class_sources": _name_table(),
        },
    )


def build_feeds_snapshot(root: Path, snapshot_id: str = "feed-1") -> Path:
    """Publish a feed ledger snapshot with its single events part."""
    paths = FeedsPaths(artifacts_root=root)
    part_path = paths.snapshot_events_file(snapshot_id)
    _write(part_path, _name_table())
    return _record_snapshot(
        paths.snapshots_root,
        snapshot_id,
        {
            "feed_events": (
                PartDescriptor(
                    path=f"{snapshot_id}/{FEED_EVENTS_FILE}",
                    sha256=_sha256(part_path),
                    row_count=2,
                    byte_size=part_path.stat().st_size,
                ),
            )
        },
    )


def build_datasets_snapshot(root: Path, snapshot_id: str = "ds-1") -> Path:
    """Publish a dataset index snapshot in the flat DAG shape."""
    paths = DatasetsPaths(artifacts_root=root)
    return _flat_snapshot(
        paths.snapshots_root,
        snapshot_id,
        {
            "dataset_vintages": _name_table(),
            "dataset_vintage_tables": _name_table(),
            "bdc_population": _name_table(),
        },
    )


def build_document_snapshot(root: Path, snapshot_id: str = "doc-1") -> Path:
    """Publish a document snapshot in the real DAG catalog shape, with part
    descriptors written relative to the snapshot directory, as the writer does."""
    paths = AcquisitionPaths(
        project=ProjectPaths(
            repo_root=root, artifacts_root=root, uploads_root=root / "uploads"
        )
    )
    snapshot_dir = paths.snapshot_root(snapshot_id)
    tables = {
        "accession_ciks": pa.table(
            {
                "doc_id": pa.array(["d1", "d2"], pa.string()),
                "source_cik": pa.array([1000, 2000], pa.int64()),
                "form": pa.array(["10-K", "10-Q"], pa.string()),
            },
            schema=_INDEX_SCHEMA,
        ),
        "logical_documents": pa.table(
            {
                "doc_id": pa.array(["d1", "d2"], pa.string()),
                "source_cik": pa.array([1000, 2000], pa.int64()),
                "form": pa.array(["10-K", "10-Q"], pa.string()),
            },
            schema=_INDEX_SCHEMA,
        ),
        "payload_index": pa.table(
            {
                "doc_id": pa.array(["d1", "d2"], pa.string()),
                "source_cik": pa.array([1000, 2000], pa.int64()),
                "form": pa.array(["10-K", "10-Q"], pa.string()),
            },
            schema=_INDEX_SCHEMA,
        ),
        "binary_payloads": pa.table(
            {
                "doc_id": pa.array(["d1", "d2"], pa.string()),
                "raw_payload": pa.array(
                    [b"<html>a</html>", b"<html>b</html>"], pa.binary()
                ),
            },
            schema=_PAYLOAD_SCHEMA,
        ),
        "text_payloads": pa.table(
            {
                "doc_id": pa.array(["d1", "d2"], pa.string()),
                "raw_payload": pa.array(
                    [b"<html>a</html>", b"<html>b</html>"], pa.binary()
                ),
            },
            schema=_PAYLOAD_SCHEMA,
        ),
    }
    relations: dict[str, tuple[PartDescriptor, ...]] = {}
    for relation, table in tables.items():
        part_path = snapshot_dir / relation / "part-00000.parquet"
        _write(part_path, table)
        relations[relation] = (
            PartDescriptor(
                path=f"{relation}/part-00000.parquet",
                sha256=_sha256(part_path),
                row_count=table.num_rows,
                byte_size=part_path.stat().st_size,
            ),
        )
    return _record_snapshot(
        paths.snapshots_root,
        snapshot_id,
        relations,
        metadata={"run_id": "run-doc"},
    )


def build_transient_run(
    root: Path, run_id: str = "run-1", chunk_count: int = 3
) -> Path:
    """Write chunk files for an in-flight run that has no manifest yet."""
    run_dir = root / "transient" / METADATA_DIR / "runs" / run_id
    for index in range(chunk_count):
        _write(
            run_dir / f"chunk-{index:05d}.parquet",
            pa.table(
                {
                    "cik": pa.array([3000 + index], pa.int64()),
                    "name": pa.array([f"CHUNK {index}"], pa.string()),
                },
                schema=pa.schema(
                    [pa.field("cik", pa.int64()), pa.field("name", pa.string())]
                ),
            ),
        )
    return run_dir


def build_sqlite_database(root: Path, name: str = "store.db") -> Path:
    """Write a small SQLite database with one user table."""
    import sqlite3

    path = root / "stores" / "fixtures" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    try:
        conn.execute("CREATE TABLE payloads (doc_id TEXT, body BLOB)")
        conn.execute("INSERT INTO payloads VALUES ('d1', ?)", (b"x",))
        conn.commit()
    finally:
        conn.close()
    return path


# --- fixtures --------------------------------------------------------------


@pytest.fixture
def artifacts_root(tmp_path: Path) -> Path:
    """An empty artifacts root to publish into."""
    root = tmp_path / "artifacts"
    root.mkdir()
    return root


@pytest.fixture
def metadata_tree(artifacts_root: Path) -> Path:
    """A root with one published multipart submissions snapshot."""
    build_metadata_snapshot(artifacts_root)
    return artifacts_root


@pytest.fixture
def catalog_tree(artifacts_root: Path) -> Path:
    """A root with one published filing catalog."""
    build_catalog_snapshot(artifacts_root)
    return artifacts_root


@pytest.fixture
def document_tree(artifacts_root: Path) -> Path:
    """A root with one published document snapshot."""
    build_document_snapshot(artifacts_root)
    return artifacts_root


@pytest.fixture
def transient_tree(artifacts_root: Path) -> Path:
    """A root with an in-flight run that has no manifest."""
    build_transient_run(artifacts_root)
    return artifacts_root


@pytest.fixture
def sqlite_tree(artifacts_root: Path) -> Path:
    """A root with a SQLite payload store."""
    build_sqlite_database(artifacts_root)
    return artifacts_root


@pytest.fixture
def full_tree(
    artifacts_root: Path,
) -> Callable[[Path], Path]:
    """A factory that publishes every dataset type into one root."""

    def build(root: Path) -> Path:
        build_metadata_snapshot(root)
        build_facts_snapshot(root)
        build_series_class_snapshot(root)
        build_catalog_snapshot(root)
        build_document_snapshot(root)
        build_feeds_snapshot(root)
        build_datasets_snapshot(root)
        build_transient_run(root)
        build_sqlite_database(root)
        return root

    return build

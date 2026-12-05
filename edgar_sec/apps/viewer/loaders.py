"""Loaders over the published artifact universe.

DAG snapshot families load through one generic loader over a registry of sources;
the sqlite and transient shapes are not the catalog shape and keep their own loaders.
A dataset is browsable only when its manifest is present and its declared parts exist.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from edgar_sec.apps.viewer.model import (
    ArtifactSummary,
    DatasetError,
    artifact_id,
    compute_union_revision,
    file_size,
    mtime_iso,
    newest_mtime,
    walk_files,
)
from edgar_sec.apps.viewer.paths import (
    DATA_SUFFIXES,
    DATABASE_SUFFIXES,
)
from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.foundation.runtime.paths import (
    TRANSIENT_DIR,
    snapshots_root as _foundation_snapshots_root,
)
from edgar_sec.pipelines.datasets.paths import DatasetsPaths
from edgar_sec.pipelines.document_acquisition.paths import (
    DATASET as DOCUMENT_DATASET,
)
from edgar_sec.pipelines.feeds.paths import FeedsPaths
from edgar_sec.pipelines.filing_catalog.paths import FilingCatalogPaths
from edgar_sec.pipelines.metadata_sync.paths import (
    METADATA_DIR,
    MetadataPaths,
)
from edgar_sec.pipelines.metadata_sync.execution.snapshot import (
    SnapshotCatalogError,
    resolve_snapshot_parts,
)

log = logging.getLogger("apps.viewer.loaders")

__all__ = [
    "DAG_SOURCES",
    "LOADERS",
    "DagSource",
    "DatasetLoader",
    "load_dag_catalog",
    "load_dag_source",
    "load_sqlite_databases",
    "load_transient_runs",
    "run_all",
]

_TRANSIENT_DATASETS = (METADATA_DIR, "filing_catalog")

# Synthetic logical name for a multipart dataset spanning a directory; no such
# file exists. The id names the dataset and ``source_paths`` carries the real parts.
_ALL_PARTS_NAME = "all-parts.parquet"


@dataclass(frozen=True)
class DatasetLoader:
    """A named function that turns one dataset root into browsable records."""

    name: str
    load: Callable[[Path], list[ArtifactSummary]]


def _relative(root: Path, path: Path) -> str:
    """Return a path relative to the artifacts root, in posix form."""
    try:
        return path.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError as exc:
        raise DatasetError(f"path is outside the artifacts root: {path}") from exc


def _mtime_ns(path: Path) -> int:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0


def _stat_revision(paths: tuple[Path, ...]) -> str:
    """A size+mtime token for a file that is not yet published."""
    return f"{sum(file_size(item) for item in paths)}:{_mtime_ns(paths[0])}"


def _fmt_for(path: Path) -> str:
    return "sqlite" if path.suffix.lower() in DATABASE_SUFFIXES else "parquet"


def _read_manifest(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DatasetError(f"unreadable manifest {path}: {exc}") from exc


def _summary(
    root: Path,
    *,
    path: Path,
    kind: str,
    phase: str,
    source_paths: tuple[Path, ...] | None = None,
    revision: str | None = None,
    fmt: str = "parquet",
    run_id: str | None = None,
    table: str | None = None,
) -> ArtifactSummary:
    """Assemble one record, measuring the parts it is built from.

    Size and mtime describe the parts on disk, so the sidebar reports what occupies
    space. A declared part that is absent is an error, not a smaller dataset.
    """
    parts = tuple(source_paths) if source_paths else (path,)
    missing = [item for item in parts if not item.is_file()]
    if missing:
        raise DatasetError(f"declared part is absent: {missing[0]}")
    return ArtifactSummary(
        id=artifact_id(_relative(root, path), table),
        relative_path=_relative(root, path),
        phase=phase,
        run_id=run_id,
        kind=kind,
        format=fmt,
        size_bytes=sum(file_size(item) for item in parts),
        mtime=newest_mtime(parts),
        revision=revision or _stat_revision(parts),
        source_paths=tuple(_relative(root, item) for item in parts),
        table=table,
    )


# --- DAG snapshot sources ---------------------------------------------------
# A registration is data: phase, root resolver, kind aliases, part resolver.
# Registering a future DAG publisher is a row here plus a fixture, not a loader.

PartResolver = Callable[[Path, Path, DAGCatalog, str, str], tuple[Path, ...]]
"""Resolve one relation's parts: (artifacts root, snapshots root, catalog, id, relation)."""


@dataclass(frozen=True)
class DagSource:
    """One registered DAG-catalog publisher."""

    phase: str
    resolve_root: Callable[[Path], Path]
    kind_aliases: dict[str, str]
    part_resolver: PartResolver | None = None


def _catalog_parts(
    root: Path,
    snapshots_root: Path,
    catalog: DAGCatalog,
    snapshot_id: str,
    relation: str,
) -> tuple[Path, ...]:
    """The default resolver: the catalog's own, digests verified."""
    return catalog.resolve_relation(snapshot_id, relation)


def _metadata_parts(
    root: Path,
    snapshots_root: Path,
    catalog: DAGCatalog,
    snapshot_id: str,
    relation: str,
) -> tuple[Path, ...]:
    """Metadata's resolver: its descriptors are snapshot-dir-relative and its
    own resolver carries the family's digest verification."""
    paths = MetadataPaths(artifacts_root=Path(root))
    try:
        return resolve_snapshot_parts(paths, snapshot_id, relation).paths
    except SnapshotCatalogError as exc:
        raise ValueError(str(exc)) from exc


def _snapshot_dir_parts(
    root: Path,
    snapshots_root: Path,
    catalog: DAGCatalog,
    snapshot_id: str,
    relation: str,
) -> tuple[Path, ...]:
    """Resolve descriptors written relative to the snapshot directory."""
    return catalog.resolve_relation(
        snapshot_id, relation, relative_to=snapshots_root / snapshot_id
    )


DAG_SOURCES: tuple[DagSource, ...] = (
    DagSource(
        phase=METADATA_DIR,
        resolve_root=lambda root: (
            MetadataPaths(artifacts_root=Path(root)).snapshots_root
        ),
        kind_aliases={
            "submissions": "metadata_snapshot",
            "cik_index": "metadata_cik_index",
        },
        part_resolver=_metadata_parts,
    ),
    DagSource(
        phase="facts",
        resolve_root=lambda root: (
            MetadataPaths(artifacts_root=Path(root)).facts_snapshots_root
        ),
        kind_aliases={},
    ),
    DagSource(
        phase="series_class",
        resolve_root=lambda root: (
            MetadataPaths(artifacts_root=Path(root)).series_class_snapshots_root
        ),
        kind_aliases={},
    ),
    DagSource(
        phase="filing_catalog",
        resolve_root=lambda root: (
            FilingCatalogPaths(artifacts_root=Path(root)).snapshots_root
        ),
        kind_aliases={
            "company_profiles": "catalog_profiles",
            "filing_targets": "catalog_targets",
        },
    ),
    DagSource(
        phase=DOCUMENT_DATASET,
        resolve_root=lambda root: _foundation_snapshots_root(
            Path(root), DOCUMENT_DATASET
        ),
        kind_aliases={},
        part_resolver=_snapshot_dir_parts,
    ),
    DagSource(
        phase="feeds",
        resolve_root=lambda root: FeedsPaths(artifacts_root=Path(root)).snapshots_root,
        kind_aliases={},
    ),
    DagSource(
        phase="datasets",
        resolve_root=lambda root: (
            DatasetsPaths(artifacts_root=Path(root)).snapshots_root
        ),
        kind_aliases={},
    ),
)


def _manifest_run_id(snapshot: Any) -> str | None:
    """The run/plan id a family records in its manifest metadata, if any."""
    for key in ("plan_id", "run_id"):
        value = snapshot.metadata.get(key)
        if value:
            return str(value)
    return None


def load_dag_source(root: Path, source: DagSource) -> list[ArtifactSummary]:
    """Every relation of every snapshot in one registered source's catalog.

    A relation whose parts do not resolve is logged and skipped; a source
    with no catalog yet contributes nothing.
    """
    snapshots_root = source.resolve_root(Path(root))
    try:
        catalog = DAGCatalog(snapshots_root, read_only=True)
    except FileNotFoundError:
        return []
    resolve = source.part_resolver or _catalog_parts
    found: list[ArtifactSummary] = []
    for row in catalog.list_snapshots():
        snapshot = catalog.get_manifest(str(row["snapshot_id"]))
        if snapshot is None:
            continue
        for relation, descriptors in snapshot.relations.items():
            if not descriptors:
                continue
            try:
                parts = resolve(
                    Path(root), snapshots_root, catalog, snapshot.snapshot_id, relation
                )
            except (DatasetError, OSError, ValueError) as exc:
                log.warning(
                    "skipping %s %s %s: %s",
                    source.phase,
                    snapshot.snapshot_id,
                    relation,
                    exc,
                )
                continue
            if not parts:
                continue
            representative = (
                parts[0]
                if len(parts) == 1
                else snapshots_root / snapshot.snapshot_id / _ALL_PARTS_NAME
            )
            try:
                found.append(
                    _summary(
                        root,
                        path=representative,
                        kind=source.kind_aliases.get(relation, relation),
                        phase=source.phase,
                        run_id=_manifest_run_id(snapshot),
                        revision=snapshot.manifest_sha256,
                        source_paths=parts,
                    )
                )
            except (DatasetError, OSError, ValueError) as exc:
                log.warning(
                    "skipping %s %s %s: %s",
                    source.phase,
                    snapshot.snapshot_id,
                    relation,
                    exc,
                )
    return found


def load_dag_catalog(root: Path) -> list[ArtifactSummary]:
    """Every registered DAG source's datasets over ``root``.

    A source that raises is logged and skipped: one damaged family must not
    hide the healthy ones.
    """
    found: list[ArtifactSummary] = []
    for source in DAG_SOURCES:
        try:
            found.extend(load_dag_source(root, source))
        except (DatasetError, OSError, ValueError) as exc:
            log.warning("DAG source %s failed: %s", source.phase, exc)
    return found


def load_transient_runs(root: Path) -> list[ArtifactSummary]:
    """Group unpublished chunk files into one browsable record per run.

    A run in progress has no manifest for the loaders above to resolve. The revision is
    a stat composite, not a digest, because a union changes as files arrive.
    """
    found: list[ArtifactSummary] = []
    transient_root = Path(root) / TRANSIENT_DIR
    if not transient_root.is_dir():
        return found
    for dataset in _TRANSIENT_DATASETS:
        runs_root = transient_root / dataset / "runs"
        if not runs_root.is_dir():
            continue
        for run_dir in sorted(item for item in runs_root.iterdir() if item.is_dir()):
            chunks = tuple(
                path
                for path in walk_files(run_dir)
                if path.suffix.lower() in DATA_SUFFIXES
            )
            if not chunks:
                continue
            if len(chunks) == 1:
                found.append(
                    _summary(
                        root,
                        path=chunks[0],
                        kind=f"{dataset}_chunk",
                        phase=dataset,
                        run_id=run_dir.name,
                        source_paths=(chunks[0],),
                    )
                )
                continue
            per_file = [
                ArtifactSummary(
                    id="",
                    relative_path=_relative(root, path),
                    phase=dataset,
                    run_id=run_dir.name,
                    kind="chunk",
                    format=_fmt_for(path),
                    size_bytes=file_size(path),
                    mtime=mtime_iso(path),
                    revision=f"{file_size(path)}:{_mtime_ns(path)}",
                )
                for path in chunks
            ]
            synthetic = run_dir / "all-chunks.parquet"
            found.append(
                ArtifactSummary(
                    id=artifact_id(_relative(root, synthetic)),
                    relative_path=_relative(root, synthetic),
                    phase=dataset,
                    run_id=run_dir.name,
                    kind=f"{dataset}_run_union",
                    format=_fmt_for(chunks[0]),
                    size_bytes=sum(file_size(path) for path in chunks),
                    mtime=newest_mtime(chunks),
                    revision=compute_union_revision(per_file),
                    source_paths=tuple(_relative(root, path) for path in chunks),
                )
            )
    return found


# --- sqlite ----------------------------------------------------------------


def _sqlite_tables(path: Path) -> list[str]:
    """List user tables in a SQLite database, best effort.

    Uses the shared ``connect`` factory, so the connection carries its budget.
    """
    from edgar_sec.infra.storage.duckdb import connect

    try:
        resolved = str(path.resolve()).replace("'", "''")
        conn = connect()
        try:
            rows = conn.execute(
                f"SELECT name FROM sqlite_scan('{resolved}', 'sqlite_master') "
                f"WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
            ).fetchall()
        finally:
            conn.close()
        return [str(row[0]) for row in rows]
    except Exception:  # noqa: BLE001 - listing is best effort by design
        return []


def load_sqlite_databases(root: Path) -> list[ArtifactSummary]:
    """Expose SQLite databases as one record per table.

    One database can hold unrelated shapes and a single DuckDB relation exposes one.
    """
    found: list[ArtifactSummary] = []
    for path in walk_files(Path(root)):
        if path.suffix.lower() not in DATABASE_SUFFIXES:
            continue
        for table in _sqlite_tables(path) or ["sqlite_master"]:
            found.append(
                _summary(
                    root,
                    path=path,
                    kind="sqlite_table",
                    phase="sqlite",
                    fmt="sqlite",
                    source_paths=(path,),
                    table=table,
                )
            )
    return found


LOADERS: tuple[DatasetLoader, ...] = (
    DatasetLoader("dag_catalog", load_dag_catalog),
    DatasetLoader("sqlite", load_sqlite_databases),
    DatasetLoader("transient", load_transient_runs),
)


def run_all(root: Path, *, include_sqlite: bool = True) -> list[ArtifactSummary]:
    """Run every loader over ``root`` and return the combined listing.

    A loader that raises is logged and skipped: one damaged dataset must not hide the
    healthy ones.
    """
    combined: list[ArtifactSummary] = []
    for loader in LOADERS:
        if not include_sqlite and loader.name == "sqlite":
            continue
        try:
            loaded = loader.load(Path(root))
            if not include_sqlite:
                loaded = [item for item in loaded if item.format != "sqlite"]
            combined.extend(loaded)
        except (DatasetError, OSError, ValueError) as exc:
            log.warning("loader %s failed: %s", loader.name, exc)
    combined.sort(
        key=lambda item: (
            item.phase or "",
            item.run_id or "",
            item.kind,
            item.relative_path,
        )
    )
    return combined

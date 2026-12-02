"""Working-set snapshot creation for the DAG snapshot console."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
import shutil
from typing import Any
import uuid

from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.foundation.serialization import canonical_hash
from edgar_sec.infra.storage.dag.manifest import (
    DAGNodeManifest,
    ParentRef,
    PartDescriptor,
)
from edgar_sec.infra.storage.dag.working.publication import publish_node
from edgar_sec.infra.storage.parquet import (
    DEFAULT_COMPRESSION,
    read_parquet_key_bounds,
    read_parquet_table,
    write_parquet_table,
)

WORKING_SET_RELATION = "working_set"
WORKING_SET_COLUMNS = ("accession", "cik", "form", "primary_document")
WORKING_SET_SOURCE = "snapshot_create"


def resolve_snapshot_id(catalog, selector: str) -> str | None:
    """Resolve a snapshot id, tag, or branch selector to a snapshot id."""
    tag = catalog.get_tag(selector)
    if tag is not None:
        return str(tag["snapshot_id"])
    ptr = catalog.read_pointer(selector)
    if ptr is not None:
        return str(ptr["snapshot_id"])
    return selector if catalog.has_snapshot(selector) else None


def create_working_set_snapshot(
    catalog,
    snapshots_root: Path,
    set_name: str,
    rows: Sequence[Mapping[str, Any]],
    *,
    branch: str = "main",
    seed_provenance: Mapping[str, Any] | None = None,
) -> str:
    """Publish ``rows`` as a working-set snapshot on ``branch``.

    Mirrors the acquisition writer: the node parents the branch tip,
    anchors to its checkpoint, and publication moves the pointer.
    """
    import pyarrow as pa

    pointer = catalog.read_pointer(branch)
    tip = str(pointer["snapshot_id"]) if pointer else None
    staged_dir = snapshots_root / f".stage-snapshot_create-{uuid.uuid4().hex[:8]}"
    staged_dir.mkdir(parents=True, exist_ok=True)
    try:
        rel_dir = staged_dir / WORKING_SET_RELATION
        rel_dir.mkdir(parents=True, exist_ok=True)
        part_path = rel_dir / "part-00000.parquet"
        schema = pa.schema([(name, pa.string()) for name in WORKING_SET_COLUMNS])
        table = pa.table(
            {
                name: [str(row.get(name) or "") for row in rows]
                for name in WORKING_SET_COLUMNS
            },
            schema=schema,
        )
        write_parquet_table(table, part_path, compression=DEFAULT_COMPRESSION)
        key_min, key_max = None, None
        if table.num_rows > 0:
            key_min, key_max = read_parquet_key_bounds(part_path, "accession")
        part_sha = file_sha256(part_path)
        descriptor = PartDescriptor(
            path=f"{WORKING_SET_RELATION}/part-00000.parquet",
            sha256=part_sha,
            row_count=table.num_rows,
            byte_size=part_path.stat().st_size,
            key_min=key_min,
            key_max=key_max,
        )
        all_part_hashes = [part_sha]
        snapshot_id = (
            "snap_" + canonical_hash([set_name, tip or "", all_part_hashes])[:32]
        )
        parent_manifest = catalog.get_manifest(tip) if tip else None
        parents = (
            (ParentRef(tip, parent_manifest.logical_fingerprint),)
            if tip and parent_manifest
            else ()
        )
        metadata: dict[str, Any] = {
            "source": WORKING_SET_SOURCE,
            "set": set_name,
        }
        if seed_provenance is not None:
            metadata["seed_provenance"] = dict(seed_provenance)
        manifest = DAGNodeManifest(
            snapshot_id=snapshot_id,
            kind="delta" if parents else "checkpoint",
            parents=parents,
            checkpoint_anchor_id=(
                parent_manifest.checkpoint_anchor_id if parent_manifest else snapshot_id
            ),
            lineage_depth=(parent_manifest.lineage_depth + 1 if parent_manifest else 0),
            created_at=datetime.now(UTC).isoformat(),
            relations={WORKING_SET_RELATION: (descriptor,)},
            logical_fingerprint=canonical_hash(all_part_hashes),
            metadata=metadata,
        )
        publish_node(
            snapshots_root,
            manifest,
            staged_dir=staged_dir,
            expected_parent_id=tip,
            branch_name=branch,
        )
        return snapshot_id
    finally:
        if staged_dir.exists():
            shutil.rmtree(staged_dir, ignore_errors=True)


def working_set_rows(
    catalog, snapshots_root: Path, selector: str
) -> list[dict[str, str]] | None:
    """Working-set rows for a snapshot selector, or None.

    None unless the resolved node's manifest marks it as created by
    snapshot_create; acquisition snapshots keep the filing-query path.
    """
    resolved = resolve_snapshot_id(catalog, selector)
    if resolved is None:
        return None
    manifest = catalog.get_manifest(resolved)
    if manifest is None or manifest.metadata.get("source") != WORKING_SET_SOURCE:
        return None
    if WORKING_SET_RELATION not in manifest.relations:
        return None
    part_paths = catalog.resolve_relation(
        resolved,
        WORKING_SET_RELATION,
        relative_to=snapshots_root / resolved,
    )
    rows: list[dict[str, str]] = []
    for part_path in part_paths:
        table = read_parquet_table(part_path, columns=list(WORKING_SET_COLUMNS))
        for record in table.to_pylist():
            rows.append(
                {name: str(record.get(name) or "") for name in WORKING_SET_COLUMNS}
            )
    return rows

"""Shared key-index builder and batch resolver for DAG snapshot relations.

For each key a RelationSpec declares in ``index_keys``, the builder emits a
derived ``<relation>_key_index_<key>`` relation whose rows locate source rows
by (part path, row group, primary key); the resolver reads only located rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.foundation.runtime.paths import part_file_name
from edgar_sec.foundation.serialization import canonical_json
from edgar_sec.infra.storage.parquet import write_parquet_table

from ..manifest import PartDescriptor
from ..spec import (
    KEY_INDEX_SCHEMA,
    IndexKey,
    RelationSpec,
    index_relation_name,
    key_columns,
)
from .query import prune_parts_for_range
from .traversal import LineageChain


def encode_key_value(values: tuple) -> str | None:
    """Encode one key value in the manifest's text form, or None if any part is null."""
    if any(v is None for v in values):
        return None
    if len(values) == 1:
        return str(values[0])
    return canonical_json([str(v) for v in values])


def encode_primary_key(values: tuple) -> str:
    """Encode a primary key tuple as canonical text."""
    return canonical_json([None if v is None else str(v) for v in values])


@dataclass(frozen=True, slots=True)
class KeyLocation:
    """One source row's location: part path, row group, encoded primary key."""

    part_path: str
    row_group: int
    primary_key: str


def _index_rows_for_group(
    group: pa.Table,
    spec: RelationSpec,
    key: IndexKey,
    part_path: str,
    row_group: int,
) -> list[tuple[str, str, int, str]]:
    cols = key_columns(key)
    wanted = list(dict.fromkeys([*cols, *spec.primary_key]))
    data = {name: group.column(name).to_pylist() for name in wanted}
    rows: list[tuple[str, str, int, str]] = []
    for i in range(group.num_rows):
        encoded = encode_key_value(tuple(data[c][i] for c in cols))
        if encoded is None:
            continue
        pk = encode_primary_key(tuple(data[c][i] for c in spec.primary_key))
        rows.append((encoded, part_path, row_group, pk))
    return rows


def _write_index_part(
    rows: list[tuple[str, str, int, str]],
    out_path: Path,
    relative_path: str,
) -> PartDescriptor:
    rows.sort(key=lambda r: r[0])
    table = pa.table(
        {
            "key_value": [r[0] for r in rows],
            "part_path": [r[1] for r in rows],
            "row_group": [r[2] for r in rows],
            "primary_key": [r[3] for r in rows],
        },
        schema=KEY_INDEX_SCHEMA,
    )
    write_parquet_table(table, out_path)
    return PartDescriptor(
        path=relative_path,
        sha256=file_sha256(out_path),
        row_count=len(rows),
        byte_size=out_path.stat().st_size,
        key_min=rows[0][0] if rows else None,
        key_max=rows[-1][0] if rows else None,
    )


def build_index_parts(
    source_parts: list[tuple[Path, str]],
    spec: RelationSpec,
    out_root: Path,
    *,
    path_prefix: str = "",
) -> dict[str, tuple[PartDescriptor, ...]]:
    """Build index parts for every declared key of one relation.

    ``source_parts`` pairs each staged source file with its descriptor path;
    index parts land under ``out_root`` with ``path_prefix`` applied likewise.
    """
    result: dict[str, tuple[PartDescriptor, ...]] = {}
    for key in spec.index_keys:
        rel = index_relation_name(spec.name, key)
        descriptors: list[PartDescriptor] = []
        for index, (file_path, part_path) in enumerate(source_parts):
            parquet = pq.ParquetFile(file_path)
            rows: list[tuple[str, str, int, str]] = []
            for rg in range(parquet.metadata.num_row_groups):
                group = parquet.read_row_group(
                    rg,
                    columns=list(dict.fromkeys([*key_columns(key), *spec.primary_key])),
                )
                rows.extend(_index_rows_for_group(group, spec, key, part_path, rg))
            name = part_file_name(index)
            out_path = out_root / rel / name
            descriptors.append(
                _write_index_part(rows, out_path, f"{path_prefix}{rel}/{name}")
            )
        result[rel] = tuple(descriptors)
    return result


def build_index_for_table(
    table: pa.Table,
    spec: RelationSpec,
    key: IndexKey,
    part_path: str,
    out_path: Path,
    relative_path: str,
    *,
    row_group_size: int,
) -> PartDescriptor:
    """Build one index part from an in-memory table about to be written as one part.

    Row groups are the table's consecutive ``row_group_size`` slices, matching
    the writer form used for single-part in-memory snapshots.
    """
    rows: list[tuple[str, str, int, str]] = []
    for start in range(0, table.num_rows, row_group_size):
        group = table.slice(start, row_group_size)
        rows.extend(
            _index_rows_for_group(group, spec, key, part_path, start // row_group_size)
        )
    return _write_index_part(rows, out_path, relative_path)


def resolve_key_locations(
    lineage: LineageChain,
    snapshots_root: Path | str,
    spec: RelationSpec,
    key: IndexKey,
    values: list[str],
) -> dict[str, list[KeyLocation]]:
    """Resolve encoded key values to source locations through the index.

    ``values`` are raw key values for a single-column key (encoded here), or
    pre-encoded text for a composite key. Returns only values that resolved.
    """
    if not values:
        return {}
    cols = key_columns(key)
    if len(cols) == 1:
        wanted = {encode_key_value((v,)) for v in values}
    else:
        wanted = set(values)
    wanted.discard(None)
    if not wanted:
        return {}
    rel = index_relation_name(spec.name, key)
    encoded = sorted(w for w in wanted if w is not None)
    candidates = prune_parts_for_range(
        lineage, rel, encoded[0], encoded[-1], snapshots_root
    )
    found: dict[str, list[KeyLocation]] = {}
    for _rank, path in candidates:
        table = pq.read_table(
            path, columns=["key_value", "part_path", "row_group", "primary_key"]
        )
        data = table.to_pydict()
        for i, kv in enumerate(data["key_value"]):
            if kv in wanted:
                found.setdefault(kv, []).append(
                    KeyLocation(
                        part_path=str(data["part_path"][i]),
                        row_group=int(data["row_group"][i]),
                        primary_key=str(data["primary_key"][i]),
                    )
                )
    return found


def _locate_source_file(
    lineage: LineageChain,
    snapshots_root: Path | str,
    spec: RelationSpec,
    part_path: str,
) -> tuple[int, Path] | None:
    root = Path(snapshots_root)
    for rank, node in enumerate(lineage.nodes):
        for part in node.relations.get(spec.name, ()):
            if part.path != part_path:
                continue
            p = Path(part.path)
            if p.is_absolute():
                full = p
            elif (root / node.snapshot_id / p).is_file():
                full = root / node.snapshot_id / p
            elif (root / p).is_file():
                full = root / p
            else:
                full = root / node.snapshot_id / p
            if full.is_file():
                return rank, full.resolve()
    return None


def read_rows_at_locations(
    lineage: LineageChain,
    snapshots_root: Path | str,
    spec: RelationSpec,
    key: IndexKey,
    locations: dict[str, list[KeyLocation]],
) -> pa.Table:
    """Read the source rows the locations name, deduplicated by primary key.

    Lineage order decides precedence exactly as the active views do: the
    highest-rank (latest) occurrence of a primary key wins.
    """
    cols = key_columns(key)
    groups: dict[tuple[int, Path], dict[int, set[str]]] = {}
    for kv, locs in locations.items():
        for loc in locs:
            located = _locate_source_file(lineage, snapshots_root, spec, loc.part_path)
            if located is None:
                continue
            rank, full = located
            groups.setdefault((rank, full), {}).setdefault(loc.row_group, set()).add(
                loc.primary_key
            )
    winners: dict[str, tuple[int, tuple]] = {}
    for (rank, full), by_group in sorted(groups.items()):
        parquet = pq.ParquetFile(full)
        for rg, pk_set in by_group.items():
            table = parquet.read_row_group(rg)
            data = table.to_pydict()
            for i in range(table.num_rows):
                pk = encode_primary_key(tuple(data[c][i] for c in spec.primary_key))
                if pk not in pk_set:
                    continue
                row = tuple(data[name][i] for name in spec.schema.names)
                if pk not in winners or rank >= winners[pk][0]:
                    winners[pk] = (rank, row)
    ordered = [row for _pk, (_rank, row) in sorted(winners.items())]
    if not ordered:
        return spec.schema.empty_table()
    columns = {
        name: [row[i] for row in ordered] for i, name in enumerate(spec.schema.names)
    }
    return pa.table(columns, schema=spec.schema)


__all__ = [
    "KeyLocation",
    "build_index_for_table",
    "build_index_parts",
    "encode_key_value",
    "encode_primary_key",
    "read_rows_at_locations",
    "resolve_key_locations",
]

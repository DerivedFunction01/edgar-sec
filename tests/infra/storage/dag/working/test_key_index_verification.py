"""Sample verification: index resolution vs brute-force part scan.

Drawn sample keys must resolve through the index to exactly the rows a
brute-force scan of the source parts finds.
"""

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.infra.storage.dag.manifest import DAGNodeManifest, PartDescriptor
from edgar_sec.infra.storage.dag.spec import RelationSpec
from edgar_sec.infra.storage.dag.working.key_index import (
    build_index_parts,
    encode_key_value,
    read_rows_at_locations,
    resolve_key_locations,
)
from edgar_sec.infra.storage.dag.working.traversal import walk_lineage

SCHEMA = pa.schema(
    [
        ("occurrence_id", pa.string()),
        ("accession", pa.string()),
        ("source_cik", pa.string()),
        ("val", pa.int64()),
    ]
)

# Filing-catalog shape: non-unique accession over an occurrence primary key.
SPEC = RelationSpec(
    name="filing_targets",
    schema=SCHEMA,
    primary_key=("occurrence_id",),
    sort_order=("source_cik", "accession"),
    merge_strategy="append",
    entity_key="occurrence_id",
    index_keys=("accession",),
)

ROWS_P1 = [
    {
        "occurrence_id": "o1",
        "accession": "0000000001-25-000001",
        "source_cik": "0000000001",
        "val": 1,
    },
    {
        "occurrence_id": "o2",
        "accession": "0000000001-25-000001",
        "source_cik": "0000000001",
        "val": 2,
    },
    {
        "occurrence_id": "o3",
        "accession": "0000000001-25-000002",
        "source_cik": "0000000001",
        "val": 3,
    },
]
ROWS_P2 = [
    {
        "occurrence_id": "o4",
        "accession": "0000000001-25-000001",
        "source_cik": "0000000002",
        "val": 4,
    },
    {
        "occurrence_id": "o5",
        "accession": "0000000002-25-000009",
        "source_cik": "0000000002",
        "val": 5,
    },
]

SAMPLE_KEYS = [
    "0000000001-25-000001",  # multi-row, spans both parts and two source CIKs
    "0000000001-25-000002",  # single row
    "0000000002-25-000009",  # single row, second part only
    "0000000099-25-000099",  # absent
]


def _setup(tmp_path: Path) -> tuple[Path, str, list[Path]]:
    node_dir = tmp_path / "c0"
    node_dir.mkdir()
    descriptors = []
    files = []
    for name, rows in (("p1.parquet", ROWS_P1), ("p2.parquet", ROWS_P2)):
        path = node_dir / name
        pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), path)
        files.append(path)
        descriptors.append(
            PartDescriptor(
                path=name,
                sha256=file_sha256(path),
                row_count=len(rows),
                byte_size=path.stat().st_size,
            )
        )
    index = build_index_parts([(f, f.name) for f in files], SPEC, node_dir)
    catalog = DAGCatalog(tmp_path)
    catalog.record_node(
        DAGNodeManifest(
            snapshot_id="c0",
            kind="checkpoint",
            parents=(),
            checkpoint_anchor_id="c0",
            lineage_depth=0,
            created_at="2026-01-01T00:00:00Z",
            relations={"filing_targets": tuple(descriptors), **index},
            logical_fingerprint="fp0",
        )
    )
    return tmp_path, "c0", files


def _brute_force(files: list[Path], key_value: str) -> list[tuple]:
    found = []
    for path in files:
        table = pq.read_table(path)
        for row in table.to_pylist():
            if row["accession"] == key_value:
                found.append(tuple(row[name] for name in SCHEMA.names))
    return sorted(found)


def test_index_matches_brute_force_on_sample(tmp_path: Path) -> None:
    root, tip, files = _setup(tmp_path)
    lineage = walk_lineage(root, tip)
    for key_value in SAMPLE_KEYS:
        locations = resolve_key_locations(lineage, root, SPEC, "accession", [key_value])
        if locations:
            table = read_rows_at_locations(lineage, root, SPEC, "accession", locations)
            via_index = sorted(tuple(row) for row in table.to_pylist())
            via_index = sorted(
                tuple(r[name] for name in SCHEMA.names) for r in table.to_pylist()
            )
        else:
            via_index = []
        assert via_index == _brute_force(files, key_value), key_value


def test_index_row_count_equals_source_row_count(tmp_path: Path) -> None:
    root, tip, _files = _setup(tmp_path)
    catalog = DAGCatalog(root, read_only=True)
    parts = catalog.get_index_parts(tip, "filing_targets", "accession")
    assert sum(p.row_count for p in parts) == len(ROWS_P1) + len(ROWS_P2)
    assert encode_key_value(("0000000001-25-000001",)) == "0000000001-25-000001"

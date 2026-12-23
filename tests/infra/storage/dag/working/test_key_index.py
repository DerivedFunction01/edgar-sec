"""Tests for the shared DAG key-index builder and resolver."""

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.infra.storage.dag.manifest import (
    DAGNodeManifest,
    ParentRef,
    PartDescriptor,
)
from edgar_sec.infra.storage.dag.spec import RelationSpec, index_relation_name
from edgar_sec.infra.storage.dag.working.key_index import (
    build_index_parts,
    read_rows_at_locations,
    resolve_key_locations,
)
from edgar_sec.infra.storage.dag.working.query import query_point
from edgar_sec.infra.storage.dag.working.traversal import walk_lineage
from edgar_sec.infra.storage.duckdb import connect

SCHEMA = pa.schema(
    [
        ("accession", pa.string()),
        ("filing_cik", pa.string()),
        ("val", pa.int64()),
    ]
)

SPEC = RelationSpec(
    name="accessions",
    schema=SCHEMA,
    primary_key=("accession",),
    sort_order=("accession",),
    merge_strategy="upsert",
    entity_key="accession",
    index_keys=("filing_cik",),
)

INDEX_REL = index_relation_name("accessions", "filing_cik")


def _part(path: Path, rows: list[dict]) -> PartDescriptor:
    table = pa.Table.from_pylist(rows, schema=SCHEMA)
    pq.write_table(table, path)
    return PartDescriptor(
        path=path.name,
        sha256=file_sha256(path),
        row_count=len(rows),
        byte_size=path.stat().st_size,
        key_min=rows[0]["accession"],
        key_max=rows[-1]["accession"],
    )


def _setup_indexed_dag(tmp_path: Path) -> tuple[Path, str]:
    c0_dir = tmp_path / "c0"
    c0_dir.mkdir()
    p1 = _part(
        c0_dir / "p1.parquet",
        [
            {"accession": "0000000001-25-000001", "filing_cik": "0000000001", "val": 1},
            {"accession": "0000000001-25-000002", "filing_cik": "0000000001", "val": 2},
        ],
    )
    p2 = _part(
        c0_dir / "p2.parquet",
        [
            {
                "accession": "0000000002-25-000001",
                "filing_cik": "0000000002",
                "val": 10,
            },
            {
                "accession": "0000000002-25-000002",
                "filing_cik": "0000000002",
                "val": 20,
            },
        ],
    )
    index = build_index_parts(
        [(c0_dir / "p1.parquet", "p1.parquet"), (c0_dir / "p2.parquet", "p2.parquet")],
        SPEC,
        c0_dir,
    )
    catalog = DAGCatalog(tmp_path)
    catalog.record_node(
        DAGNodeManifest(
            snapshot_id="c0",
            kind="checkpoint",
            parents=(),
            checkpoint_anchor_id="c0",
            lineage_depth=0,
            created_at="2026-01-01T00:00:00Z",
            relations={"accessions": (p1, p2), **index},
            logical_fingerprint="fp0",
        )
    )
    c0_digest = catalog.get_manifest_sha256("c0") or ""

    d1_dir = tmp_path / "d1"
    d1_dir.mkdir()
    p3 = _part(
        d1_dir / "p3.parquet",
        [
            {
                "accession": "0000000001-25-000001",
                "filing_cik": "0000000001",
                "val": 999,
            },
        ],
    )
    index_d1 = build_index_parts([(d1_dir / "p3.parquet", "p3.parquet")], SPEC, d1_dir)
    catalog.record_node(
        DAGNodeManifest(
            snapshot_id="d1",
            kind="delta",
            parents=(ParentRef("c0", c0_digest),),
            checkpoint_anchor_id="c0",
            lineage_depth=1,
            created_at="2026-01-01T00:01:00Z",
            relations={"accessions": (p3,), **index_d1},
            logical_fingerprint="fp1",
        )
    )
    return tmp_path, "d1"


def test_builder_row_counts_and_bounds(tmp_path: Path) -> None:
    root, _tip = _setup_indexed_dag(tmp_path)
    catalog = DAGCatalog(root, read_only=True)
    manifest = catalog.get_manifest("c0")
    assert manifest is not None
    descriptors = manifest.relations[INDEX_REL]
    assert sum(d.row_count for d in descriptors) == 4
    assert all(d.key_min is not None and d.key_max is not None for d in descriptors)
    assert catalog.get_index_parts("c0", "accessions", "filing_cik")


def test_resolve_and_read_rows(tmp_path: Path) -> None:
    root, tip = _setup_indexed_dag(tmp_path)
    lineage = walk_lineage(root, tip)
    locations = resolve_key_locations(lineage, root, SPEC, "filing_cik", ["0000000002"])
    assert set(locations) == {"0000000002"}
    assert {loc.part_path for loc in locations["0000000002"]} == {"p2.parquet"}
    table = read_rows_at_locations(lineage, root, SPEC, "filing_cik", locations)
    assert sorted(table.column("val").to_pylist()) == [10, 20]


def test_query_point_routes_through_index_with_delta_precedence(
    tmp_path: Path,
) -> None:
    root, tip = _setup_indexed_dag(tmp_path)
    lineage = walk_lineage(root, tip)
    con = connect()
    try:
        table = query_point(
            con,
            SPEC,
            lineage,
            root,
            "0000000001",
            key_column="filing_cik",
            all_specs=[SPEC],
        )
    finally:
        con.close()
    rows = {r["accession"]: r["val"] for r in table.to_pylist()}
    assert rows == {
        "0000000001-25-000001": 999,
        "0000000001-25-000002": 2,
    }


def test_absent_key_resolves_empty(tmp_path: Path) -> None:
    root, tip = _setup_indexed_dag(tmp_path)
    lineage = walk_lineage(root, tip)
    assert (
        resolve_key_locations(lineage, root, SPEC, "filing_cik", ["0000000099"]) == {}
    )
    con = connect()
    try:
        table = query_point(
            con,
            SPEC,
            lineage,
            root,
            "0000000099",
            key_column="filing_cik",
            all_specs=[SPEC],
        )
    finally:
        con.close()
    assert table.num_rows == 0

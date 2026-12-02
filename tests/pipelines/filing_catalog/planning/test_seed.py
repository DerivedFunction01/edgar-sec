"""Seed target planning: exact accession targets, filters, identity, refusal."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest

from edgar_sec.domain.filing_catalog.schemas import SCOPE_SEED
from edgar_sec.domain.submissions.schemas import (
    SCHEMA_VERSION as SOURCE_SCHEMA_VERSION,
)
from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.infra.storage.dag.manifest import (
    DAGNodeManifest,
    PartDescriptor,
    ordered_parts_fingerprint,
)
from edgar_sec.pipelines.document_planning.paths import (
    resolve_document_planning_paths,
)
from edgar_sec.pipelines.document_planning.planner import create_document_plan
from edgar_sec.pipelines.document_planning.profiles import (
    get_or_create_baseline_profile,
)
from edgar_sec.pipelines.filing_catalog.paths import (
    PLAN_TARGETS_DIR,
    resolve_filing_catalog_paths,
)
from edgar_sec.pipelines.filing_catalog.planning.seed import (
    SeedPlanSourceError,
    plan_seed,
)
from edgar_sec.pipelines.filing_catalog.publication import plan_bundle_complete
from edgar_sec.pipelines.metadata_sync.paths import resolve_metadata_paths

_SNAPSHOT_ID = "snap-seed"


def _publish_metadata_snapshot(sample_source: Path, root: Path) -> str:
    """Record the sample source as the current metadata-sync snapshot."""
    metadata = resolve_metadata_paths(root)
    target = metadata.snapshot_dir(_SNAPSHOT_ID) / "parts" / "part-00000.parquet"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(sample_source, target)
    descriptor = PartDescriptor(
        path=target.relative_to(metadata.snapshot_dir(_SNAPSHOT_ID)).as_posix(),
        sha256=file_sha256(target),
        row_count=pq.read_table(target, columns=["cik"]).num_rows,
        byte_size=target.stat().st_size,
    )
    record = DAGNodeManifest(
        snapshot_id=_SNAPSHOT_ID,
        kind="checkpoint",
        parents=(),
        checkpoint_anchor_id=_SNAPSHOT_ID,
        lineage_depth=0,
        created_at="2026-10-09T00:00:00Z",
        relations={"submissions": (descriptor,)},
        logical_fingerprint=ordered_parts_fingerprint([descriptor.sha256]),
        schema_versions={"submissions": SOURCE_SCHEMA_VERSION},
        metadata={"kind": "full", "plan_id": _SNAPSHOT_ID, "row_count": 1},
    )
    catalog = DAGCatalog(metadata.snapshots_root)
    catalog.record_node(record)
    catalog.write_pointer("main", _SNAPSHOT_ID)
    return _SNAPSHOT_ID


def _expected_occurrences(
    sample_source: Path,
) -> dict[str, list[dict[str, Any]]]:
    """Plan occurrences per dashless accession, projected from the source.
    Filer-own surfacings win where present (seed.py's selection rule).
    """
    table = pq.read_table(sample_source)
    by_accession: dict[str, dict[tuple[str, str, str], dict[str, Any]]] = {}
    for cik, filings in zip(
        table.column("cik").to_pylist(),
        table.column("filings").to_pylist(),
        strict=True,
    ):
        for filing in filings or ():
            accession_number = str(filing.get("accession_number") or "")
            form = str(filing.get("form") or "").strip()
            if not accession_number or not form:
                continue
            primary = str(filing.get("primary_document") or "").strip()
            document_path = primary or f"{accession_number}.txt"
            accession = accession_number.replace("-", "")
            key = (str(cik), accession, document_path)
            by_accession.setdefault(accession, {})[key] = {
                "source_cik": str(cik),
                "accession": accession,
                "form": form,
                "report_date": str(filing.get("report_date") or ""),
                "document_path": document_path,
            }
    expected: dict[str, list[dict[str, Any]]] = {}
    for accession, rows in by_accession.items():
        selected = list(rows.values())
        own = [r for r in selected if r["source_cik"] == accession[:10]]
        if own:
            selected = own
        expected[accession] = sorted(selected, key=lambda r: r["document_path"])
    return expected


@pytest.fixture
def seeded_root(tmp_path: Path, sample_source: Path) -> Path:
    root = tmp_path / "art"
    _publish_metadata_snapshot(sample_source, root)
    return root


@pytest.fixture
def requested(sample_source: Path) -> tuple[str, ...]:
    occurrences = _expected_occurrences(sample_source)
    return tuple(sorted(occurrences)[:2])


def _plan_rows(artifacts_root: Path, plan_meta: dict[str, Any]) -> list[dict[str, Any]]:
    paths = resolve_filing_catalog_paths(artifacts_root)
    plan_dir = paths.plan_dir(plan_meta["plan_id"])
    parts = sorted((plan_dir / PLAN_TARGETS_DIR).glob("form=*/data.parquet"))
    return [row for part in parts for row in pq.read_table(part).to_pylist()]


def test_seed_plan_rows_are_exactly_the_requested_accessions(
    seeded_root: Path, sample_source: Path, requested: tuple[str, ...]
) -> None:
    meta = plan_seed(requested, seeded_root)
    expected = [
        row
        for accession in requested
        for row in _expected_occurrences(sample_source)[accession]
    ]
    rows = _plan_rows(seeded_root, meta)
    assert meta["selected_rows"] == len(expected)
    assert {(r["source_cik"], r["accession"], r["document_path"]) for r in rows} == {
        (r["source_cik"], r["accession"], r["document_path"]) for r in expected
    }
    assert {r["accession"] for r in rows} == set(requested)
    assert meta["scope"] == SCOPE_SEED
    assert meta["source_snapshot_id"] == _SNAPSHOT_ID
    plan_dir = resolve_filing_catalog_paths(seeded_root).plan_dir(meta["plan_id"])
    assert plan_bundle_complete(plan_dir, SCOPE_SEED)


def test_seed_plan_applies_form_and_date_filters(
    seeded_root: Path, sample_source: Path, requested: tuple[str, ...]
) -> None:
    expected = [
        row
        for accession in requested
        for row in _expected_occurrences(sample_source)[accession]
    ]
    form = expected[0]["form"]
    by_form = plan_seed(requested, seeded_root, forms=(form,))
    rows = _plan_rows(seeded_root, by_form)
    assert rows and all(r["form"] == form for r in rows)
    assert len(rows) == sum(1 for r in expected if r["form"] == form)

    dated = [r for r in expected if r["report_date"]]
    assert dated, "sample source must carry a dated requested filing"
    year = dated[0]["report_date"][:4]
    by_date = plan_seed(requested, seeded_root, dates=year)
    rows = _plan_rows(seeded_root, by_date)
    assert rows and all(r["report_date"].startswith(year) for r in rows)
    assert len(rows) == sum(1 for r in expected if r["report_date"].startswith(year))


def test_seed_plan_applies_suffix_and_limit_filters(
    seeded_root: Path, sample_source: Path, requested: tuple[str, ...]
) -> None:
    expected = [
        row
        for accession in requested
        for row in _expected_occurrences(sample_source)[accession]
    ]
    txt = plan_seed(requested, seeded_root, document_suffixes=(".txt",))
    rows = _plan_rows(seeded_root, txt)
    assert all(r["document_path"].endswith(".txt") for r in rows)
    assert len(rows) == sum(1 for r in expected if r["document_path"].endswith(".txt"))

    limited = plan_seed(requested, seeded_root, limit=1)
    assert limited["selected_rows"] == len(limited["counts"])
    assert all(count == 1 for count in limited["counts"].values())


def test_seed_plan_identity_is_stable_and_seed_derived(
    seeded_root: Path, sample_source: Path, requested: tuple[str, ...]
) -> None:
    first = plan_seed(requested, seeded_root)
    second = plan_seed(tuple(reversed(requested)), seeded_root)
    assert first["plan_id"] == second["plan_id"]
    assert first["request_fingerprint"] == second["request_fingerprint"]

    other = plan_seed(requested[:1], seeded_root)
    assert other["plan_id"] != first["plan_id"]
    # The bundle names the seed's source snapshot, not a fabricated catalog.
    assert first["catalog_id"] == _SNAPSHOT_ID
    assert first["accessions"] == sorted(requested)


def test_seed_plan_bundle_is_consumed_by_document_planning(
    seeded_root: Path, requested: tuple[str, ...]
) -> None:
    meta = plan_seed(requested, seeded_root)
    planning_paths = resolve_document_planning_paths(seeded_root.parent, seeded_root)
    get_or_create_baseline_profile(planning_paths.profiles_root)
    doc_plan = create_document_plan(
        meta["plan_id"], "primary-only", paths=planning_paths
    )
    assert doc_plan.manifest["catalog_plan_id"] == meta["plan_id"]


def test_seed_plan_refuses_when_the_metadata_source_is_absent(
    tmp_path: Path, requested: tuple[str, ...]
) -> None:
    with pytest.raises(SeedPlanSourceError, match="metadata merge"):
        plan_seed(requested, tmp_path / "empty")

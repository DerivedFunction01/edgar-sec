"""Coordinator accession-seed bypass: no catalog, explicit accessions."""

from __future__ import annotations

import shutil
from pathlib import Path
from types import SimpleNamespace

import pyarrow.parquet as pq
import pytest

from edgar_sec.apps.runner.config import PipelineConfig
from edgar_sec.apps.runner.coordinator import (
    CatalogSeedUnavailableError,
    FilingCatalogMissingError,
    PipelineRunner,
)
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
from edgar_sec.pipelines.filing_catalog.catalog_job import materialize
from edgar_sec.pipelines.filing_catalog.paths import resolve_filing_catalog_paths
from edgar_sec.pipelines.filing_catalog.planning.seed import plan_seed
from edgar_sec.pipelines.metadata_sync.paths import resolve_metadata_paths

_SNAPSHOT_ID = "snap-seed"


def _publish_metadata_snapshot(sample_source: Path, root: Path) -> None:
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


def _an_accession(sample_source: Path) -> str:
    """One dashless accession present in the sample submissions source."""
    table = pq.read_table(sample_source)
    for filings in table.column("filings").to_pylist():
        for filing in filings or ():
            if filing.get("accession_number"):
                return str(filing["accession_number"]).replace("-", "")
    raise AssertionError("sample source carries no filing")


def _stub_downstream(monkeypatch: pytest.MonkeyPatch, captured: dict) -> None:
    """Double document planning and acquisition at the coordinator seams."""

    def fake_document_plan(catalog_plan_id, profile_id, paths=None):
        captured["catalog_plan_id"] = catalog_plan_id
        return SimpleNamespace(plan_id="doc-plan-1")

    monkeypatch.setattr(
        "edgar_sec.apps.runner.coordinator.create_document_plan", fake_document_plan
    )
    monkeypatch.setattr(
        "edgar_sec.apps.runner.coordinator.project_acquisition_run",
        lambda *args, **kwargs: SimpleNamespace(run_id="run-1"),
    )
    monkeypatch.setattr(
        "edgar_sec.apps.runner.coordinator.execute_acquisition_run",
        lambda *args, **kwargs: None,
    )


def test_accessions_without_catalog_run_proceeds_and_marks_result(
    tmp_path: Path, sample_source: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _publish_metadata_snapshot(sample_source, tmp_path)
    accession = _an_accession(sample_source)
    captured: dict = {}
    _stub_downstream(monkeypatch, captured)
    runner = PipelineRunner(PipelineConfig(artifacts_root=tmp_path))
    config = PipelineConfig(accessions=(accession,), artifacts_root=tmp_path)

    result = runner.run(config)

    seed_meta = plan_seed((accession,), tmp_path)
    assert captured["catalog_plan_id"] == seed_meta["plan_id"]
    assert result.plan_id == "doc-plan-1"
    assert result.plan_scope == "seed-bypass"


def test_no_accessions_without_catalog_keeps_missing_error(
    tmp_path: Path,
) -> None:
    runner = PipelineRunner(PipelineConfig(artifacts_root=tmp_path))
    config = PipelineConfig(forms=("4",), artifacts_root=tmp_path)

    with pytest.raises(FilingCatalogMissingError, match="no active filing catalog"):
        runner.run(config)


def test_accessions_with_neither_catalog_nor_snapshot_names_both(
    tmp_path: Path, sample_source: Path
) -> None:
    runner = PipelineRunner(PipelineConfig(artifacts_root=tmp_path))
    config = PipelineConfig(
        accessions=(_an_accession(sample_source),), artifacts_root=tmp_path
    )

    with pytest.raises(CatalogSeedUnavailableError) as excinfo:
        runner.run(config)
    assert isinstance(excinfo.value, FilingCatalogMissingError)
    message = str(excinfo.value)
    assert "active filing catalog" in message
    assert "metadata-sync snapshot" in message


def test_catalog_present_with_accessions_uses_catalog_path(
    tmp_path: Path, sample_source: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = materialize(sample_source, tmp_path)
    catalog_id = str(manifest["catalog_id"])
    catalog_paths = resolve_filing_catalog_paths(tmp_path)
    DAGCatalog(catalog_paths.snapshots_root).write_pointer("main", catalog_id)

    calls: dict = {}

    def fake_catalog_plan(**kwargs):
        calls.update(kwargs)
        return {"plan_id": "catalog-plan-1"}

    def forbidden_seed(*args, **kwargs):
        raise AssertionError("seed builder must not run when a catalog exists")

    monkeypatch.setattr(
        "edgar_sec.apps.runner.coordinator.build_catalog_plan", fake_catalog_plan
    )
    monkeypatch.setattr(
        "edgar_sec.apps.runner.coordinator.build_seed_plan", forbidden_seed
    )
    runner = PipelineRunner(PipelineConfig(artifacts_root=tmp_path))
    config = PipelineConfig(
        accessions=(_an_accession(sample_source),), artifacts_root=tmp_path
    )

    assert runner._resolve_catalog_plan(config, None) == "catalog-plan-1"
    assert calls["catalog"] == catalog_id
    assert calls["accessions"] == (_an_accession(sample_source),)
    assert runner._plan_scope is None

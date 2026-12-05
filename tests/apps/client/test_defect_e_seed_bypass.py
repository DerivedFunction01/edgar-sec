"""Defect E shape: a seed-provenance accession set completes in pipeline mode.
The artifacts root holds a metadata-sync snapshot but no filing catalog, so
the fetch previously failed with the catalog-missing error.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

from edgar_sec.apps.client.operator import operator_execution, operator_session
from edgar_sec.apps.runner.config import PipelineConfig
from edgar_sec.apps.runner.coordinator import PipelineRunner
from edgar_sec.domain.identity import AccessionNumber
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


class _RunnerFacade:
    """Facade double whose pipeline mode delegates to the real runner."""

    def __init__(self, artifacts_root: Path) -> None:
        self.artifacts_root = artifacts_root
        self.calls: list[dict[str, Any]] = []

    def fetch(self, **kwargs):
        self.calls.append(kwargs)
        assert kwargs["mode"] == "pipeline"
        config = PipelineConfig(
            accessions=tuple(kwargs["accessions"]),
            forms=tuple(kwargs["forms"]),
            artifacts_root=self.artifacts_root,
        )
        return PipelineRunner(config).run(config)

    def cache_stats(self):
        return None


def test_seed_provenance_accessions_complete_pipeline_fetch(
    tmp_path: Path, sample_source: Path, monkeypatch
) -> None:
    artifacts_root = tmp_path / "artifacts"
    _publish_metadata_snapshot(sample_source, artifacts_root)
    monkeypatch.setattr(
        "edgar_sec.apps.runner.coordinator.execute_acquisition_run",
        lambda *args, **kwargs: None,
    )
    accession = _an_accession(sample_source)
    facade = _RunnerFacade(artifacts_root)
    session = operator_session.ClientSession(facade=facade)

    outcome = operator_execution.execute_by_id(
        "fetch",
        session,
        {"accessions": [accession], "mode": "pipeline"},
    )

    assert outcome.error_code is None
    assert outcome.data["engine"] == "pipeline"
    assert outcome.data["plan_scope"] == "seed-bypass"
    assert outcome.data["count"] == 1
    # The set records the canonical dashed form, as every fetch does;
    # the dashless seed input is the operator's surface form.
    canonical = str(AccessionNumber.from_any(accession))
    assert session.sets["main"].accessions == frozenset({canonical})
    provenance = session.sets["main"].result
    assert provenance is not None and provenance.plan_scope == "seed-bypass"
    record_path = Path(outcome.data["record_path"])
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert record["plan_scope"] == "seed-bypass"
    assert record["selection"]["seed"]["accessions"] == [accession]
    assert record["error_code"] is None

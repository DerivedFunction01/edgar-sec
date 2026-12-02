"""The fsds-oracle command: run the FSDS cross-check over the seed cohort."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from edgar_sec.foundation.runtime.paths import resolve_paths
from edgar_sec.infra.storage.atomic import atomic_write_json
from edgar_sec.pipelines.datasets.paths import DatasetsPaths
from edgar_sec.pipelines.xbrl_review.fsds_driver import (
    run_fsds_oracle,
    verdict_record,
)


def cmd_fsds_oracle(args: argparse.Namespace) -> int:
    """Execute the FSDS oracle pass and record its verdict."""
    artifacts_root = (
        Path(args.artifacts_root)
        if getattr(args, "artifacts_root", "")
        else resolve_paths().artifacts_root
    )
    store_file = DatasetsPaths(artifacts_root).store_file
    if not store_file.is_file():
        print(f"datasets store not found: {store_file}")
        return 2
    accessions = (
        tuple(str(a).strip() for a in args.accession if str(a).strip())
        if getattr(args, "accession", None)
        else None
    )
    run = run_fsds_oracle(store_file, accessions)
    record = verdict_record(run)
    if getattr(args, "out", None):
        atomic_write_json(Path(args.out), record)
    totals = record["totals"]
    compared = sum(1 for row in record["filings"] if row["compared"])
    print(
        f"filings compared: {compared}/{len(record['filings'])}; "
        f"agree {totals['agree']}, diverge {totals['diverge']}, "
        f"facts-only {totals['facts_only']}, solver-only {totals['solver_only']}"
    )
    if getattr(args, "json", False):
        print(json.dumps(record, indent=2))
    return 0


__all__ = ["cmd_fsds_oracle"]

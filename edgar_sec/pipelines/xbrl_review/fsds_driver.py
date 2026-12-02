"""FSDS oracle driver: store rows and bundle facts into the comparator.

Loads fsds_num / fsds_tag rows for a panel of accessions from the
datasets store, loads the same filings' solver facts from their corpus
bundles, renders both sides into the comparator's canonical segment
form (local axis=member pairs), and runs compare_panel.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from edgar_sec.engine.xbrl.schema.models import XbrlFact
from edgar_sec.pipelines.datasets.store import open_store
from edgar_sec.pipelines.xbrl_review.bundles import (
    BundleNotFoundError,
    load_filing,
    registry_filings,
)
from edgar_sec.pipelines.xbrl_review.cohort import SeedFiling
from edgar_sec.pipelines.xbrl_review.fsds_oracle import (
    FsdsFact,
    FsdsTag,
    OracleReport,
    compare_panel,
    fsds_fact_from_row,
    fsds_tag_from_row,
)


def canonical_fsds_segments(raw: str) -> str:
    """Canonical segment string for one raw FSDS segments field."""
    pairs = [part.strip() for part in str(raw or "").split(";")]
    return ";".join(sorted(pair for pair in pairs if pair))


def _local(name: str) -> str:
    return str(name).rsplit(":", 1)[-1]


def canonical_solver_fact(fact: XbrlFact) -> XbrlFact:
    """The fact with dimension axes and members in local-name form."""
    dimensions = {
        _local(axis): _local(member) for axis, member in fact.dimensions.items()
    }
    return replace(fact, dimensions=dimensions)


@dataclass(frozen=True, slots=True)
class FilingCoverage:
    """One panel filing's two-side availability."""

    accession: str
    firm: str
    solver_facts: int | None
    fsds_facts: int | None

    @property
    def compared(self) -> bool:
        """Whether both sides carried facts for this filing."""
        return bool(self.solver_facts) and bool(self.fsds_facts)


@dataclass(frozen=True, slots=True)
class FsdsOracleRun:
    """One oracle pass: coverage per filing plus the comparison."""

    coverage: tuple[FilingCoverage, ...]
    report: OracleReport


def load_fsds_panel(
    store_file: Path, accessions: tuple[str, ...]
) -> tuple[tuple[FsdsFact, ...], tuple[FsdsTag, ...]]:
    """FSDS facts and tag definitions for the panel's accessions."""
    con = open_store(store_file)
    try:
        marks = ", ".join("?" for _ in accessions)
        num_rows = con.execute(
            "SELECT adsh, tag, version, uom, ddate, segments, value "
            f"FROM fsds_num WHERE adsh IN ({marks})",
            list(accessions),
        ).fetchall()
        columns = ("adsh", "tag", "version", "uom", "ddate", "segments", "value")
        facts = tuple(
            fsds_fact_from_row(
                {**dict(zip(columns, row)), "segments": canonical_fsds_segments(row[5])}
            )
            for row in num_rows
        )
        tag_rows = con.execute(
            "SELECT DISTINCT tag, version, custom FROM fsds_tag "
            "WHERE tag IN (SELECT DISTINCT tag FROM fsds_num "
            f"WHERE adsh IN ({marks}))",
            list(accessions),
        ).fetchall()
        tags = tuple(
            fsds_tag_from_row({"tag": row[0], "version": row[1], "custom": row[2]})
            for row in tag_rows
        )
    finally:
        con.close()
    return facts, tags


def run_fsds_oracle(
    store_file: Path,
    accessions: tuple[str, ...] | None = None,
) -> FsdsOracleRun:
    """Run the oracle over the seed cohort (or a named accession subset)."""
    filings: tuple[SeedFiling, ...] = registry_filings(
        list(accessions) if accessions is not None else None
    )
    panel_accessions = tuple(str(f.accession) for f in filings)
    fsds_facts, tag_definitions = load_fsds_panel(store_file, panel_accessions)
    fsds_by_accession: dict[str, int] = {}
    for fact in fsds_facts:
        fsds_by_accession[fact.accession] = fsds_by_accession.get(fact.accession, 0) + 1
    coverage: list[FilingCoverage] = []
    solver_facts: list[XbrlFact] = []
    for seed in filings:
        accession = str(seed.accession)
        try:
            loaded = load_filing(seed)
            facts = tuple(canonical_solver_fact(f) for f in loaded.facts)
            solver_facts.extend(facts)
            solver_count: int | None = len(facts)
        except BundleNotFoundError:
            solver_count = None
        coverage.append(
            FilingCoverage(
                accession=accession,
                firm=seed.firm,
                solver_facts=solver_count,
                fsds_facts=fsds_by_accession.get(accession),
            )
        )
    report = compare_panel(fsds_facts, tag_definitions, solver_facts)
    return FsdsOracleRun(coverage=tuple(coverage), report=report)


def verdict_record(run: FsdsOracleRun) -> dict:
    """The run's verdict as a JSON-ready record."""
    report = run.report
    compared_keys = report.agree + report.diverge
    return {
        "filings": [
            {
                "accession": row.accession,
                "firm": row.firm,
                "solver_facts": row.solver_facts,
                "fsds_facts": row.fsds_facts,
                "compared": row.compared,
            }
            for row in run.coverage
        ],
        "per_accession": [
            {
                "accession": row.accession,
                "agree": row.agree,
                "diverge": row.diverge,
                "facts_only": row.facts_only,
                "solver_only": row.solver_only,
                "unresolved_tag": row.unresolved_tag,
                "custom_version_mismatch": row.custom_version_mismatch,
            }
            for row in report.per_accession
        ],
        "totals": {
            "agree": report.agree,
            "diverge": report.diverge,
            "facts_only": report.facts_only,
            "solver_only": report.solver_only,
            "compared_keys": compared_keys,
            "agreement_rate": (report.agree / compared_keys) if compared_keys else None,
        },
        "divergences": [
            {
                "accession": d.key.accession,
                "concept": d.key.concept,
                "unit": d.key.unit,
                "period": d.key.period,
                "segments": d.key.segments,
                "fsds_values": list(d.fsds_values),
                "solver_values": list(d.solver_values),
            }
            for d in report.divergences
        ],
    }


__all__ = [
    "FilingCoverage",
    "FsdsOracleRun",
    "canonical_fsds_segments",
    "canonical_solver_fact",
    "load_fsds_panel",
    "run_fsds_oracle",
    "verdict_record",
]

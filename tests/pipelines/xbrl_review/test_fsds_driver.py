"""FSDS oracle driver: store loading, canonical rendering, coverage."""

from __future__ import annotations

from pathlib import Path

import pytest

from edgar_sec.domain.identity import AccessionNumber
from edgar_sec.engine.xbrl.schema.models import XbrlFact
from edgar_sec.pipelines.datasets.store import open_store
from edgar_sec.pipelines.xbrl_review import fsds_driver
from edgar_sec.pipelines.xbrl_review.bundles import LoadedFiling
from edgar_sec.pipelines.xbrl_review.cohort import SeedFiling

_A = "0000320193-23-000106"
_B = "0000789019-23-000001"


def _store(tmp_path: Path) -> Path:
    store_file = tmp_path / "datasets.duckdb"
    con = open_store(store_file)
    try:
        con.execute(
            "CREATE TABLE fsds_num (adsh VARCHAR, tag VARCHAR, version VARCHAR, "
            "uom VARCHAR, ddate VARCHAR, segments VARCHAR, value VARCHAR)"
        )
        con.execute(
            "CREATE TABLE fsds_tag (tag VARCHAR, version VARCHAR, custom VARCHAR)"
        )
        con.execute(
            "INSERT INTO fsds_tag VALUES "
            "('Assets', 'us-gaap/2023', '0'), ('Equity', 'us-gaap/2023', '0')"
        )
        con.execute(
            "INSERT INTO fsds_num VALUES "
            f"('{_A}', 'Assets', 'us-gaap/2023', 'USD', '20230930', '', '100.0'), "
            f"('{_A}', 'Equity', 'us-gaap/2023', 'USD', '20230930', "
            "'EquityComponents=CommonStock;', '40.0'), "
            f"('{_B}', 'Assets', 'us-gaap/2023', 'USD', '20230930', '', '7.0')"
        )
    finally:
        con.close()
    return store_file


def _seed(accession: str) -> SeedFiling:
    return SeedFiling.from_dict(
        {
            "firm": "Firm",
            "company_name": "Firm Inc",
            "cik": "1",
            "sic_code": 1000,
            "sector": "Tech",
            "fy": 2023,
            "form": "10-K",
            "accession": accession,
            "sec_filing_url": "https://www.sec.gov/",
        }
    )


def _fact(
    accession: str,
    concept: str,
    value: float,
    dimensions: dict[str, str] | None = None,
) -> XbrlFact:
    return XbrlFact(
        accession=AccessionNumber(accession),
        concept_qname=concept,
        value=value,
        unit="USD",
        period_type="instant",
        instant_date="2023-09-30",
        dimensions=dimensions or {},
    )


def test_canonical_fsds_segments_sorts_and_drops_empties() -> None:
    assert fsds_driver.canonical_fsds_segments("B=2;A=1;") == "A=1;B=2"
    assert fsds_driver.canonical_fsds_segments("") == ""
    assert fsds_driver.canonical_fsds_segments(" EquityComponents=CommonStock; ") == (
        "EquityComponents=CommonStock"
    )


def test_load_fsds_panel_normalizes_segments(tmp_path: Path) -> None:
    facts, tags = fsds_driver.load_fsds_panel(_store(tmp_path), (_A,))
    assert len(facts) == 2
    equity = next(f for f in facts if f.tag == "Equity")
    assert equity.segments == "EquityComponents=CommonStock"
    assert {t.tag for t in tags} == {"Assets", "Equity"}


def test_run_records_agreement_divergence_and_coverage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    filings = (_seed(_A), _seed(_B))
    monkeypatch.setattr(fsds_driver, "registry_filings", lambda a=None: filings)

    def fake_load(seed: SeedFiling) -> LoadedFiling:
        if str(seed.accession) == _B:
            raise fsds_driver.BundleNotFoundError("no bundle")
        return LoadedFiling(
            seed=seed,
            bundle_dir=tmp_path,
            facts=(
                _fact(_A, "us-gaap:Assets", 100.0),
                _fact(
                    _A,
                    "us-gaap:Equity",
                    41.0,
                    {"us-gaap:EquityComponents": "us-gaap:CommonStockMember"},
                ),
            ),
            calc_arcs=(),
            declarations={},
        )

    monkeypatch.setattr(fsds_driver, "load_filing", fake_load)
    run = fsds_driver.run_fsds_oracle(_store(tmp_path))
    record = fsds_driver.verdict_record(run)
    assert record["totals"]["agree"] == 1
    assert record["totals"]["diverge"] == 1
    divergence = record["divergences"][0]
    assert divergence["concept"] == "Equity"
    assert divergence["fsds_values"] == [40.0]
    assert divergence["solver_values"] == [41.0]
    coverage = {row["accession"]: row for row in record["filings"]}
    assert coverage[_A]["compared"] is True
    assert coverage[_B]["solver_facts"] is None
    assert coverage[_B]["fsds_facts"] == 1
    assert coverage[_B]["compared"] is False

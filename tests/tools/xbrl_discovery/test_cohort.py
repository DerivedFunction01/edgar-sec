"""Tests for seed cohort definitions and loading."""

from pathlib import Path

import pytest

from edgar_sec.foundation.runtime.paths import PACKAGE_ROOT
from edgar_sec.pipelines.xbrl_review.cohort import (
    canonical_probe_cohort_path,
    load_canonical_probe_cohort,
)
from edgar_sec.tools.xbrl_discovery.accession_lists import (
    canonical_seed_cohort_path,
    canonical_sp100_cohort_path,
    canonical_vintage_cohort_path,
)
from edgar_sec.tools.xbrl_discovery.cohort import SeedFiling, load_seed_cohort
from tests.support.fixtures import cohort_registry_path, fixture_path

COHORT_HOME = PACKAGE_ROOT / "tools" / "xbrl_discovery"


def load_canonical_seed_cohort() -> tuple[SeedFiling, ...]:
    """Load the canonical seed cohort registry."""
    return load_seed_cohort(canonical_seed_cohort_path())


def load_canonical_vintage_cohort() -> tuple[SeedFiling, ...]:
    """Load the canonical vintage cohort registry."""
    return load_seed_cohort(canonical_vintage_cohort_path())


def load_canonical_sp100_cohort() -> tuple[SeedFiling, ...]:
    """Load the canonical SP100 cohort registry."""
    return load_seed_cohort(canonical_sp100_cohort_path())


def load_canonical_union_cohort() -> tuple[SeedFiling, ...]:
    """Load all canonical registries: seed, then vintage, then SP100."""
    return (
        load_canonical_seed_cohort()
        + load_canonical_vintage_cohort()
        + load_canonical_sp100_cohort()
    )


def test_canonical_seed_cohort_is_the_registry() -> None:
    """Verify the canonical resolver names the maintained registry file."""
    assert canonical_seed_cohort_path() == cohort_registry_path("seed_cohort.json")
    cohort = load_canonical_seed_cohort()
    assert len(cohort) == 49
    assert len({filing.firm for filing in cohort}) == 49


def test_canonical_vintage_cohort_is_the_registry() -> None:
    """Verify the vintage resolver names the measurement-corpus registry."""
    assert canonical_vintage_cohort_path() == cohort_registry_path(
        "vintage_cohort.json"
    )
    cohort = load_canonical_vintage_cohort()
    assert len(cohort) == 16
    assert {filing.firm for filing in cohort} == {
        "BAC",
        "MSFT",
        "AAPL",
        "SHEL",
        "BP",
        "NVS",
    }


def test_canonical_sp100_cohort_is_the_registry() -> None:
    """Verify the SP100 resolver names the scale-corpus registry."""
    assert canonical_sp100_cohort_path() == cohort_registry_path("sp100_cohort.json")
    cohort = load_canonical_sp100_cohort()
    assert len(cohort) == 60
    assert len({filing.firm for filing in cohort}) == 60


def test_canonical_probe_cohort_is_the_registry() -> None:
    """Verify the probe resolver names the form-probe corpus registry."""
    assert canonical_probe_cohort_path() == cohort_registry_path("probe_cohort.json")
    cohort = load_canonical_probe_cohort()
    assert len(cohort) == 445
    forms = [f.form for f in cohort]
    assert forms.count("10-Q") == 11
    assert forms.count("10-Q/A") == 1
    assert forms.count("10-K") == 2
    assert forms.count("10-K/A") == 2
    assert forms.count("8-K") == 7
    assert forms.count("8-K/A") == 2
    assert forms.count("6-K") == 11
    assert forms.count("20-F") == 5
    assert forms.count("40-F") == 20
    assert forms.count("DEF 14A") == 12
    assert forms.count("SD") == 180
    assert forms.count("S-1") == 4
    assert forms.count("S-4") == 4
    assert forms.count("F-1") == 15
    assert forms.count("11-K") == 15
    assert forms.count("N-CSR") == 14
    assert forms.count("N-CSRS") == 14
    assert forms.count("424B2") == 1
    assert forms.count("424B3") == 1
    assert forms.count("424B5") == 1
    assert forms.count("424B7") == 1
    assert forms.count("424B8") == 1
    assert forms.count("S-8") == 1
    assert forms.count("S-3") == 1
    assert forms.count("F-3") == 1
    assert forms.count("10-KT") == 6
    assert forms.count("10-KT/A") == 1
    assert forms.count("10-QT") == 2
    for filing in cohort:
        assert len(str(filing.accession)) == 20
        assert int(filing.cik) > 0
        assert 2006 <= filing.fy <= 2026


def test_probe_cohort_stays_outside_the_union() -> None:
    """Verify the probe corpus never joins the seed/vintage/SP100 union."""
    probe_accessions = {str(f.accession) for f in load_canonical_probe_cohort()}
    union_accessions = {str(f.accession) for f in load_canonical_union_cohort()}
    assert probe_accessions.isdisjoint(union_accessions)


def test_canonical_union_cohort_covers_all_registries() -> None:
    """Verify the union loader returns all 125 filings, accessions disjoint."""
    cohort = load_canonical_union_cohort()
    assert len(cohort) == 125
    assert len({str(filing.accession) for filing in cohort}) == 125
    assert len({filing.firm for filing in cohort}) == 112


def test_load_seed_cohort_from_fixture() -> None:
    """Verify loading from explicit fixture path and field constraints."""
    cohort = load_seed_cohort(cohort_registry_path("seed_cohort.json"))
    assert len(cohort) == 49
    assert cohort[0].firm == "MSFT"
    assert cohort[1].firm == "AAPL"
    bac = [filing for filing in cohort if filing.firm == "BAC"]
    assert [(filing.fy, str(filing.accession)) for filing in bac] == [
        (2024, "0000070858-25-000139"),
    ]
    assert len({filing.firm for filing in cohort}) == 49
    for filing in cohort:
        assert len(str(filing.accession)) == 20
        assert int(filing.cik) > 0
        assert filing.form in ("10-K", "20-F")
        assert 2011 <= filing.fy <= 2024


def test_load_vintage_cohort_from_fixture() -> None:
    """Verify the vintage registry holds the longitudinal stacks and panel."""
    cohort = load_seed_cohort(cohort_registry_path("vintage_cohort.json"))
    assert len(cohort) == 16
    bac = [filing for filing in cohort if filing.firm == "BAC"]
    assert [(filing.fy, str(filing.accession)) for filing in bac] == [
        (2011, "0000070858-12-000155"),
        (2013, "0000070858-14-000012"),
        (2015, "0000070858-16-000137"),
        (2017, "0000070858-18-000009"),
        (2019, "0000070858-20-000011"),
        (2021, "0000070858-22-000062"),
        (2023, "0000070858-24-000122"),
    ]
    for filing in cohort:
        assert len(str(filing.accession)) == 20
        assert int(filing.cik) > 0
        assert filing.form in ("10-K", "20-F")
        assert 2011 <= filing.fy <= 2024


def test_load_sp100_cohort_from_fixture() -> None:
    """Verify loading 98 verified firms from the sp100 registry, the single
    home tests/support routes this fixture name to (former copy byte-exact).
    """
    cohort = load_seed_cohort(fixture_path("xbrl/taxonomy/sp100_cohort.json"))
    assert len(cohort) == 98
    firms = {f.firm for f in cohort}
    assert "AAPL" in firms
    assert "MSFT" in firms
    assert "JPM" in firms
    assert "NVDA" in firms
    for filing in cohort:
        assert len(str(filing.accession)) == 20
        assert int(filing.cik) > 0
        assert filing.form in ("10-K", "20-F")


def test_probe_cohort_path_uses_corpus_review_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify the probe registry resolves in the corpus root's review dir."""
    probe_bytes = cohort_registry_path("probe_cohort.json").read_bytes()
    review_dir = tmp_path / "review"
    review_dir.mkdir()
    (review_dir / "probe_cohort.json").write_bytes(probe_bytes)
    monkeypatch.setenv("XBRL_CORPUS_ROOT", str(tmp_path))
    assert canonical_probe_cohort_path() == review_dir / "probe_cohort.json"
    assert len(load_canonical_probe_cohort()) == 445

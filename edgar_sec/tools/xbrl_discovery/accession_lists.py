"""Tracked accession lists: the source inputs corpus regeneration reads.

Each JSON file carries the cohort registry rows (the SeedFiling schema)
for one corpus; the bundles themselves are regenerated, never tracked.
"""

from __future__ import annotations

from pathlib import Path

from edgar_sec.tools.xbrl_discovery.cohort import SeedFiling, load_seed_cohort

_LISTS_DIR = Path(__file__).resolve().parent / "accession_lists"
CORPUS_NAMES = ("seed", "vintage", "sp100")


def canonical_seed_cohort_path() -> Path:
    """Path of the canonical seed cohort registry, the single cohort source."""
    return accession_list_path("seed")


def canonical_vintage_cohort_path() -> Path:
    """Path of the canonical vintage cohort registry, the measurement corpus."""
    return accession_list_path("vintage")


def canonical_sp100_cohort_path() -> Path:
    """Path of the canonical SP100 cohort registry, the scale corpus."""
    return accession_list_path("sp100")


def accession_list_path(corpus: str) -> Path:
    """Path of one corpus's tracked accession list."""
    if corpus not in CORPUS_NAMES:
        raise ValueError(f"unknown corpus {corpus!r}; expected one of {CORPUS_NAMES}")
    return _LISTS_DIR / f"{corpus}.json"


def load_accession_list(corpus: str) -> tuple[SeedFiling, ...]:
    """Load one corpus's accession list as cohort filings."""
    return load_seed_cohort(accession_list_path(corpus))

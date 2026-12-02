"""Per-vintage taxonomy archive: official-release declarations in slices.

One slice per (taxonomy, version), built by the library builder and
resolved from the package tree or the writable archive cache, building
on first need; a failed build is honest absence, named in the registry.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
import json
import re

import pyarrow.parquet as pq

from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.engine.xbrl.paths import resolve_xbrl_paths
from edgar_sec.engine.xbrl.schema.models import ConceptDeclaration
from edgar_sec.engine.xbrl.taxonomy.archive_build import ensure_slice

# Canonical qname prefix per archived taxonomy.
TAXONOMY_PREFIXES: dict[str, str] = {
    "us-gaap": "us-gaap",
    "dei": "dei",
    "srt": "srt",
    "ecd": "ecd",
    "cyd": "cyd",
    "ffd": "ffd",
    "rxp": "rxp",
    "cef": "cef",
    "fnd": "fnd",
    "invest": "invest",
    "oef": "oef",
    "us-gaap-ebp": "us-gaap-ebp",
    "ifrs": "ifrs-full",
}

# The slice union the retired standard_item_types.json carried, plus
# ifrs at its current release: the reproduction baseline for callers
# with no filing vintage in hand.
CURRENT_SLICES: tuple[tuple[str, str], ...] = (
    ("us-gaap", "2026"),
    ("dei", "2024"),
    ("srt", "2024"),
    ("ecd", "2024"),
    ("cyd", "2024"),
    ("ifrs", "2025-03-27"),
    ("ffd", "2026"),
    ("rxp", "2026"),
    ("cef", "2026"),
    ("fnd", "2026"),
    ("invest", "2013"),
    ("oef", "2026"),
    ("us-gaap-ebp", "2026"),
)

_DATED = re.compile(r"^(\d{4})-\d{2}-\d{2}$")
_FASB_TAXONOMIES = build_alternation(("us-gaap-ebp", "us-gaap", "srt"))
_FASB = re.compile(rf"^https?://(?:www\.)?fasb\.org/({_FASB_TAXONOMIES})/([^/]+)$")
_SEC_TAXONOMIES = build_alternation(
    ("cef", "cyd", "dei", "ecd", "ffd", "fnd", "invest", "oef", "rxp")
)
_SEC = re.compile(rf"^https?://xbrl\.sec\.gov/({_SEC_TAXONOMIES})/([^/]+)$")
_XBRL_US = re.compile(r"^https?://(?:taxonomies\.)?xbrl\.us/(us-gaap)/([^/]+)$")
_IFRS = re.compile(r"^https?://xbrl\.ifrs\.org/taxonomy/([^/]+)/ifrs-full$")


def _annual_version(token: str) -> str:
    """Annual version for a namespace token (dated forms fold to the year)."""
    dated = _DATED.match(token)
    return dated.group(1) if dated else token


def namespace_key(namespace_uri: str) -> tuple[str, str] | None:
    """(Taxonomy, version) a namespace URI names, or None when unrecognized."""
    for pattern in (_FASB, _SEC, _XBRL_US):
        match = pattern.match(namespace_uri)
        if match:
            return match.group(1), _annual_version(match.group(2))
    match = _IFRS.match(namespace_uri)
    if match:
        return "ifrs", match.group(1)
    return None


def _archive_dirs() -> tuple[Path, Path]:
    """Slice search order: the shipped package tree, then the writable cache."""
    paths = resolve_xbrl_paths()
    return (paths.default_taxonomy_archive_dir, paths.taxonomy_archive_cache_dir)


def _find_slice(taxonomy: str, version: str) -> Path | None:
    """The slice's parquet path in either archive directory, or None."""
    for directory in _archive_dirs():
        candidate = directory / taxonomy / f"{version}.parquet"
        if candidate.is_file():
            return candidate
    return None


def slice_path(taxonomy: str, version: str) -> Path:
    """Archive parquet path for one (taxonomy, version) slice.

    The path the slice resolves from when one exists; otherwise the
    cache path a first-need build would write.
    """
    found = _find_slice(taxonomy, version)
    if found is not None:
        return found
    return _archive_dirs()[1] / taxonomy / f"{version}.parquet"


def slice_versions(taxonomy: str) -> tuple[str, ...]:
    """Versions archived for a taxonomy across both directories, sorted."""
    versions: set[str] = set()
    for directory in _archive_dirs():
        tax_dir = directory / taxonomy
        if tax_dir.is_dir():
            versions.update(path.stem for path in tax_dir.glob("*.parquet"))
    return tuple(sorted(versions))


# Failed first-need fetches, keyed by (taxonomy, version): the failed
# state is nameable at the operator surface even though the loaders
# below answer with their ordinary empty results.
_FETCH_FAILURES: dict[tuple[str, str], str] = {}


def archive_fetch_failure(taxonomy: str, version: str) -> str | None:
    """The named fetch failure for one slice, or None when none failed."""
    return _FETCH_FAILURES.get((taxonomy, version))


def archive_fetch_failures() -> tuple[str, ...]:
    """Every named fetch failure this process has recorded, sorted."""
    return tuple(_FETCH_FAILURES[key] for key in sorted(_FETCH_FAILURES))


def _ensure_slice(taxonomy: str, version: str) -> None:
    """Build one missing slice into the cache on first need; record failures."""
    if _find_slice(taxonomy, version) is not None:
        _FETCH_FAILURES.pop((taxonomy, version), None)
        return
    prefix = TAXONOMY_PREFIXES.get(taxonomy)
    if prefix is None:
        return
    paths = resolve_xbrl_paths()
    outcome = ensure_slice(
        taxonomy,
        version,
        prefix,
        out_dir=paths.taxonomy_archive_cache_dir,
        source_cache_dir=paths.taxonomy_archive_source_cache_dir,
    )
    if outcome.status == "failed" and outcome.failure_message is not None:
        _FETCH_FAILURES[(taxonomy, version)] = outcome.failure_message
    else:
        _FETCH_FAILURES.pop((taxonomy, version), None)
    if outcome.status == "built":
        archived_taxonomies.cache_clear()
        standard_prefixes.cache_clear()
        core_prefixes.cache_clear()


# Solver candidacy: the statement, cover, and statement-schedule
# taxonomies whose facts are solver candidates when archived.
_CANDIDACY_TAXONOMIES = frozenset({"us-gaap", "dei", "srt"})


@lru_cache(maxsize=None)
def archived_taxonomies() -> tuple[str, ...]:
    """Taxonomies with at least one slice in the archive, sorted.

    The inventory first builds each taxonomy's missing current slice:
    the prefix sets are defined by those, not the whole release set.
    """
    for taxonomy, version in CURRENT_SLICES:
        _ensure_slice(taxonomy, version)
    return tuple(
        sorted(taxonomy for taxonomy in TAXONOMY_PREFIXES if slice_versions(taxonomy))
    )


@lru_cache(maxsize=None)
def standard_prefixes() -> frozenset[str]:
    """Canonical qname prefixes of the archived taxonomies.

    The standard set is the slice inventory: a taxonomy classifies as
    standard exactly when the archive carries its slices.
    """
    return frozenset(TAXONOMY_PREFIXES[taxonomy] for taxonomy in archived_taxonomies())


@lru_cache(maxsize=None)
def core_prefixes() -> frozenset[str]:
    """Solver-candidacy prefixes: the candidacy taxonomies, when archived."""
    return frozenset(
        TAXONOMY_PREFIXES[taxonomy]
        for taxonomy in archived_taxonomies()
        if taxonomy in _CANDIDACY_TAXONOMIES
    )


@lru_cache(maxsize=None)
def _read_slice(
    path: str, _mtime_ns: int, _size: int
) -> tuple[ConceptDeclaration, ...]:
    """All declarations in one slice file; the stat pair keys the cache."""
    rows = pq.read_table(path).to_pylist()
    return tuple(
        ConceptDeclaration(
            concept_qname=row["concept_qname"],
            name=row["name"],
            period_type=row["period_type"],
            balance=row["balance"],
            substitution_group=row["substitution_group"],
            item_type=row["item_type"],
        )
        for row in rows
    )


def load_slice(taxonomy: str, version: str) -> tuple[ConceptDeclaration, ...]:
    """All declarations in one archive slice; empty when no slice exists.

    A missing slice is built on first need; a failed build stays empty
    and its fetch is named by ``archive_fetch_failure``.
    """
    path = _find_slice(taxonomy, version)
    if path is None:
        _ensure_slice(taxonomy, version)
        path = _find_slice(taxonomy, version)
    if path is None:
        return ()
    stat = path.stat()
    return _read_slice(str(path), stat.st_mtime_ns, stat.st_size)


def slice_table(
    taxonomy: str, version: str, prefix: str | None = None
) -> dict[str, str]:
    """Qname -> item-type table for one slice, under a filing's prefix."""
    bound = prefix or TAXONOMY_PREFIXES[taxonomy]
    return {
        f"{bound}:{declaration.name}": declaration.item_type
        for declaration in load_slice(taxonomy, version)
        if declaration.item_type is not None
    }


def table_for_namespaces(namespaces: Mapping[str, str]) -> dict[str, str]:
    """Item-type table for exactly the vintages a namespace map declares.

    Prefixes whose namespace is unrecognized, or whose vintage has no
    archive slice, contribute nothing.
    """
    table: dict[str, str] = {}
    for prefix, uri in namespaces.items():
        key = namespace_key(uri)
        if key is None:
            continue
        table.update(slice_table(key[0], key[1], prefix))
    return table


def current_table() -> dict[str, str]:
    """The current-vintage union table over CURRENT_SLICES."""
    table: dict[str, str] = {}
    for taxonomy, version in CURRENT_SLICES:
        table.update(slice_table(taxonomy, version))
    return table


def bundle_namespaces(bundle_dir: Path | str) -> dict[str, str]:
    """Prefix -> namespace URI map captured in a bundle's namespaces.json.

    Written at bundle generation from the filing instance; returns an
    empty map when the bundle carries no captured map.
    """
    path = Path(bundle_dir) / "namespaces.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(prefix): str(uri) for prefix, uri in data.items()}

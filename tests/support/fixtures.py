"""Fixture paths and registry loading shared by tests."""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

from tests.support.materialize import materialize_dir

TESTS_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = TESTS_ROOT / "fixtures"
CATALOG_FIXTURES = FIXTURES / "catalog"
_TAXONOMY_FIXTURES = FIXTURES / "xbrl" / "taxonomy"

#: Canonical serialization of the retired standard_item_types.json, hashed
#: when the archive replaced it; the test and harness read it here (Step 4).
RETIRED_TABLE_SHA256 = (
    "1027f18d536540b1af00354a09c2f69c96eb5e53310da10ae93cb77a5634591b"
)
RETIRED_TABLE_SIZE = 18130


_CORPUS_DIRS = ("seed", "vintage", "sp100")


def corpus_dir(corpus: str) -> Path:
    """A cohort bundle corpus, under the corpus root only."""
    from edgar_sec.engine.xbrl.paths import corpus_root

    return corpus_root() / corpus


def _package_taxonomy_dir() -> Path:
    """The package taxonomy home: single source for mirrored fixture files."""
    from edgar_sec.foundation.runtime.paths import package_taxonomy_dir

    return package_taxonomy_dir()


def _review_sp100_cohort_path() -> Path:
    """The review-plane sp100 registry: home of the former taxonomy copy."""
    from edgar_sec.pipelines.xbrl_review.paths import default_sp100_cohort_path

    return default_sp100_cohort_path()


#: Package-home members of the benchmark taxonomy (Step 2 re-base: package
#: vocabulary is the standard; inflections — plurals are its generations only).
_PACKAGE_TAXONOMY_MEMBERS = (
    "atom_relations.json",
    "industries.json",
    "inflections.json",
    "prime_heads.json",
    "subatomic_modifiers.json",
    "token_lexicon.json",
)

#: Fixture-local benchmark members: geography (no package mirror) and the
#: authored empty sibling_groups stub.
_FIXTURE_TAXONOMY_MEMBERS = (
    "geography_dag.json",
    "sibling_groups.json",
)


def _derived_relation_types() -> bytes:
    """The benchmark relation_types reduction of the package home: entries
    minus PLACEMENT and DIALECT_OF, CONTRA_OF stripped of weight and formula.
    """
    entries = json.loads(
        (_package_taxonomy_dir() / "relation_types.json").read_text(encoding="utf-8")
    )
    kept = []
    for entry in entries:
        if entry["relation_type"] in ("PLACEMENT", "DIALECT_OF"):
            continue
        entry = dict(entry)
        if entry["relation_type"] == "CONTRA_OF":
            entry.pop("algebraic_weight", None)
            entry.pop("formula", None)
        kept.append(entry)
    return (json.dumps(kept, indent=2) + "\n").encode("utf-8")


def benchmark_taxonomy_dir() -> Path:
    """Materialize the benchmark taxonomy dir from its single homes: member
    lists plus derived relation_types, rebuilt when any source byte changes.
    """
    sources: dict[str, bytes] = {}
    for member in _PACKAGE_TAXONOMY_MEMBERS:
        sources[member] = (_package_taxonomy_dir() / member).read_bytes()
    for member in _FIXTURE_TAXONOMY_MEMBERS:
        sources[member] = (_TAXONOMY_FIXTURES / member).read_bytes()
    sources["relation_types.json"] = _derived_relation_types()
    digest = hashlib.sha256()
    for member in sorted(sources):
        digest.update(member.encode("utf-8"))
        digest.update(sources[member])
    root = (
        Path(tempfile.gettempdir())
        / "edgar-benchmark-taxonomy"
        / digest.hexdigest()[:16]
    )

    def _write(staging: Path) -> None:
        for member, payload in sources.items():
            (staging / member).write_bytes(payload)

    return materialize_dir(root, "prime_heads.json", _write)


_CAPTURED_MANIFEST = FIXTURES / "captured_manifest.json"
_captured_full_names: frozenset[str] | None = None


def _captured_full_fixtures() -> frozenset[str]:
    """Captured fixtures the cache serves: the manifest's full-form rows."""
    global _captured_full_names
    if _captured_full_names is None:
        payload = json.loads(_CAPTURED_MANIFEST.read_text(encoding="utf-8"))
        _captured_full_names = frozenset(
            entry["path"] for entry in payload["fixtures"] if entry["form"] == "full"
        )
    return _captured_full_names


def _captured_cache_path(name: str) -> Path:
    """One captured fixture's path inside the untracked fixture cache."""
    from edgar_sec.tools.fixtures.fixture_cache import cache_path

    return cache_path(name)


def _index_pages_dir() -> Path:
    """The index-pages dir: tracked members composed with cached daily files."""
    sources: dict[str, bytes] = {}
    for member in sorted((FIXTURES / "index_pages").iterdir()):
        if member.is_file():
            sources[member.name] = member.read_bytes()
    for name in sorted(_captured_full_fixtures()):
        if not name.startswith("index_pages/"):
            continue
        cached = _captured_cache_path(name)
        if not cached.is_file():
            raise FileNotFoundError(
                f"captured fixture {name} is not in the fixture cache; "
                "run python -m edgar_sec.tools.fixtures.fixture_cache"
            )
        sources[Path(name).name] = cached.read_bytes()
    digest = hashlib.sha256()
    for member in sorted(sources):
        digest.update(member.encode("utf-8"))
        digest.update(sources[member])
    root = Path(tempfile.gettempdir()) / "edgar-index-pages" / digest.hexdigest()[:16]

    def _write(staging: Path) -> None:
        for member, payload in sources.items():
            (staging / member).write_bytes(payload)

    return materialize_dir(root, "ground_truth.json", _write)


def _generated_catalog_path(name: str) -> Path | None:
    """The generated catalog fixtures, materialized from authored rows."""
    from tests.support.catalog_fixtures import (
        GENERATED_CATALOG_FIXTURES,
        catalog_fixture_dir,
    )

    if name in GENERATED_CATALOG_FIXTURES:
        return catalog_fixture_dir() / name
    return None


def _resolve_fixture(name: str) -> Path:
    parts = name.split("/")
    if len(parts) == 2 and parts[0] == "catalog":
        generated = _generated_catalog_path(parts[1])
        if generated is not None:
            return generated
    if len(parts) >= 2 and parts[0] == "xbrl" and parts[1] in _CORPUS_DIRS:
        return corpus_dir(parts[1]).joinpath(*parts[2:])
    if name == "xbrl/taxonomy":
        return benchmark_taxonomy_dir()
    if name == "xbrl/taxonomy/sp100_cohort.json":
        return _review_sp100_cohort_path()
    if name in (
        "xbrl/taxonomy/industries.json",
        "xbrl/taxonomy/prime_heads.json",
    ):
        return _package_taxonomy_dir() / Path(name).name
    if name == "index_pages":
        return _index_pages_dir()
    if name in _captured_full_fixtures():
        return _captured_cache_path(name)
    return FIXTURES / name


def load_fixture(name: str) -> Any:
    return json.loads(_resolve_fixture(name).read_text(encoding="utf-8"))


def fixture_path(name: str) -> Path:
    return _resolve_fixture(name)


def cohort_registry_path(name: str) -> Path:
    """Canonical cohort registries are package data, beside their loaders."""
    from edgar_sec.pipelines.xbrl_review.cohort import (
        PROBE_COHORT_FILE,
        canonical_probe_cohort_path,
    )

    if name == PROBE_COHORT_FILE:
        return canonical_probe_cohort_path()
    from edgar_sec.tools.xbrl_discovery.accession_lists import (
        canonical_seed_cohort_path,
        canonical_sp100_cohort_path,
        canonical_vintage_cohort_path,
    )

    canonical = {
        "seed_cohort.json": canonical_seed_cohort_path,
        "sp100_cohort.json": canonical_sp100_cohort_path,
        "vintage_cohort.json": canonical_vintage_cohort_path,
    }
    resolver = canonical.get(name)
    if resolver is not None:
        return resolver()
    return canonical_seed_cohort_path().parent / name


def load_cohort_registry(name: str) -> Any:
    return json.loads(cohort_registry_path(name).read_text(encoding="utf-8"))


def catalog_fixture_path(name: str) -> Path:
    generated = _generated_catalog_path(name)
    if generated is not None:
        return generated
    return CATALOG_FIXTURES / name


def load_catalog_fixture(name: str) -> Any:
    return json.loads((CATALOG_FIXTURES / name).read_text(encoding="utf-8"))


__all__ = [
    "CATALOG_FIXTURES",
    "FIXTURES",
    "RETIRED_TABLE_SHA256",
    "RETIRED_TABLE_SIZE",
    "TESTS_ROOT",
    "benchmark_taxonomy_dir",
    "catalog_fixture_path",
    "cohort_registry_path",
    "corpus_dir",
    "fixture_path",
    "load_catalog_fixture",
    "load_cohort_registry",
    "load_fixture",
]

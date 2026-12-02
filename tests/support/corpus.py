"""Corpus bundle access: bundle folders, texts, registry rows, and traces."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

from tests.support.fixtures import FIXTURES, corpus_dir, load_cohort_registry

_CORPUS_NAMES = ("seed", "vintage", "sp100")

_TRACES_DIR = FIXTURES / "verification_traces"

_REGENERATE_ROUTE = "python -m edgar_sec.tools.xbrl_discovery.regenerate_corpus"


class CorpusAbsentError(Exception):
    """A corpus bundle or source registry is absent from the corpus root."""


def _absent(detail: str) -> CorpusAbsentError:
    """The typed absence for a missing corpus, naming its regeneration route."""
    return CorpusAbsentError(f"{detail}; regenerate the corpus via {_REGENERATE_ROUTE}")


def bundle_dir(folder: str) -> Path:
    """A corpus bundle folder; it must exist in exactly one corpus root."""
    hits = [
        corpus_dir(corpus) / folder
        for corpus in _CORPUS_NAMES
        if (corpus_dir(corpus) / folder).is_dir()
    ]
    if not hits:
        raise _absent(f"bundle folder {folder} in no corpus root")
    if len(hits) != 1:
        raise ValueError(f"bundle folder {folder} in {len(hits)} corpus roots")
    return hits[0]


def bundle_text(folder: str) -> str:
    """A corpus bundle's normalized filing text (stored gzipped)."""
    path = bundle_dir(folder) / "normalized_text.txt.gz"
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return handle.read()


def corpus_cohort_rows() -> list[dict[str, Any]]:
    """All canonical cohort registry rows: seed, vintage, then SP100."""
    rows: list[dict[str, Any]] = []
    for name in ("seed_cohort.json", "vintage_cohort.json", "sp100_cohort.json"):
        rows.extend(load_cohort_registry(name))
    return rows


def verification_trace(folder: str) -> dict[str, Any]:
    """One bundle's authored verification trace, from its tracked fixture home."""
    hits = [
        _TRACES_DIR / corpus / f"{folder}.json"
        for corpus in _CORPUS_NAMES
        if (_TRACES_DIR / corpus / f"{folder}.json").is_file()
    ]
    if len(hits) != 1:
        raise ValueError(f"verification trace for {folder} in {len(hits)} corpora")
    return json.loads(hits[0].read_text(encoding="utf-8"))


def assert_rendered_row(text: str, label: str, *tokens: str) -> str:
    """The rendered row carrying a label and its printed tokens.

    Rows are addressed by content, never by line number: the normalized
    text drifts as the normalizer's own defects are cured.
    """
    for line in text.splitlines():
        if label in line and all(token in line for token in tokens):
            return line
    raise AssertionError(f"no rendered row carries {label!r} with {tokens!r}")


def corpus_source_bundles() -> list[dict[str, Any]]:
    """All fixture source registry rows, delegated to the tools owner."""
    from edgar_sec.tools.xbrl_eval.xbrl_census_corpus import (
        corpus_source_bundles as _tools_corpus_source_bundles,
    )

    try:
        return _tools_corpus_source_bundles()
    except FileNotFoundError as exc:
        raise _absent("fixture source registry absent from the corpus root") from exc


__all__ = [
    "CorpusAbsentError",
    "bundle_dir",
    "bundle_text",
    "corpus_cohort_rows",
    "corpus_source_bundles",
    "verification_trace",
]

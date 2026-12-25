"""Facade search over our own acquired holdings, via the text index.

This surface answers over the corpus the index was built from; the SEC's
own full-text index is a different surface and is never consulted here.
"""

from __future__ import annotations

from pathlib import Path

from edgar_sec.engine.text_search.engine import (
    evaluate_sentence_form,
    search_index,
    search_leaves,
)
from edgar_sec.engine.text_search.models import (
    LeafQuery,
    LeafResult,
    SearchResult,
    SearchScope,
    SentenceForm,
    SentenceLeaf,
)
from edgar_sec.infra.storage.text_index import default_index_root

__all__ = [
    "search_documents",
    "search_documents_leaves",
    "search_documents_sentence_form",
]


def _scope(
    accessions: tuple[str, ...],
    ciks: tuple[int, ...],
    forms: tuple[str, ...],
    date_from: str | None,
    date_to: str | None,
    attachment_scope: str,
) -> SearchScope:
    return SearchScope(
        accessions=tuple(accessions),
        ciks=tuple(ciks),
        forms=tuple(forms),
        date_from=date_from,
        date_to=date_to,
        attachment_scope=attachment_scope,
    )


def _root(artifacts_root: Path | str | None, index_root: Path | str | None) -> Path:
    return (
        Path(index_root)
        if index_root is not None
        else default_index_root(artifacts_root)
    )


def search_documents(
    query: str,
    *,
    mode: str = "bm25",
    artifacts_root: Path | str | None = None,
    index_root: Path | str | None = None,
    accessions: tuple[str, ...] = (),
    ciks: tuple[int, ...] = (),
    forms: tuple[str, ...] = (),
    date_from: str | None = None,
    date_to: str | None = None,
    attachment_scope: str = "all_documents",
    limit: int = 50,
) -> SearchResult:
    """Search the stored index; every result carries its coverage block."""
    scope = _scope(accessions, ciks, forms, date_from, date_to, attachment_scope)
    return search_index(
        _root(artifacts_root, index_root),
        query,
        mode=mode,
        scope=scope,
        limit=limit,
    )


def search_documents_leaves(
    query: LeafQuery | SentenceLeaf,
    *,
    artifacts_root: Path | str | None = None,
    index_root: Path | str | None = None,
    accessions: tuple[str, ...] = (),
    ciks: tuple[int, ...] = (),
    forms: tuple[str, ...] = (),
    date_from: str | None = None,
    date_to: str | None = None,
    attachment_scope: str = "all_documents",
    limit: int = 50,
) -> LeafResult:
    """Evaluate a typed leaf query over the stored positional index."""
    scope = _scope(accessions, ciks, forms, date_from, date_to, attachment_scope)
    return search_leaves(
        _root(artifacts_root, index_root), query, scope=scope, limit=limit
    )


def search_documents_sentence_form(
    form: SentenceForm,
    *,
    artifacts_root: Path | str | None = None,
    index_root: Path | str | None = None,
    accessions: tuple[str, ...] = (),
    ciks: tuple[int, ...] = (),
    forms: tuple[str, ...] = (),
    date_from: str | None = None,
    date_to: str | None = None,
    attachment_scope: str = "all_documents",
    limit: int = 50,
) -> LeafResult:
    """Run a presented sentence form through the index backend."""
    scope = _scope(accessions, ciks, forms, date_from, date_to, attachment_scope)
    return evaluate_sentence_form(
        _root(artifacts_root, index_root), form, scope=scope, limit=limit
    )

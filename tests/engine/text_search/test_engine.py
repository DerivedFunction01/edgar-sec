"""Tests for BM25, exact, and regex search over a stored index."""

from __future__ import annotations

import pytest

from edgar_sec.engine.text_search.engine import search_index
from edgar_sec.engine.text_search.models import SearchScope

from .support import build_index

_DOCS = [
    (
        "0000000001-26-000001",
        1,
        "10-K",
        "primary.txt",
        "primary",
        "Revenue grew strongly this year.\nLiquidity remains adequate.\n",
    ),
    (
        "0000000001-26-000001",
        1,
        "10-K",
        "exhibit.txt",
        "exhibit",
        "Revenue exhibit table follows.\n",
    ),
    (
        "0000000002-26-000001",
        2,
        "10-Q",
        "quarter.txt",
        "primary",
        "Goodwill impairment was recorded.\nRevenue was flat.\n",
    ),
]


def _root(tmp_path):  # noqa: ANN001, ANN202
    root = tmp_path / "index"
    build_index(root, _DOCS)
    return root


def test_bm25_ranks_and_scores(tmp_path) -> None:  # noqa: ANN001
    result = search_index(_root(tmp_path), "revenue", mode="bm25")
    assert result.hits
    assert all(hit.score is not None and hit.score > 0 for hit in result.hits)
    assert result.coverage.index_present
    assert result.coverage.chunks_searched == 3
    assert result.coverage.accessions_searched == 2
    assert "Revenue" in result.hits[0].excerpt


def test_bm25_every_hit_is_a_true_match(tmp_path) -> None:  # noqa: ANN001
    result = search_index(_root(tmp_path), "goodwill", mode="bm25")
    assert len(result.hits) == 1
    assert result.hits[0].accession == "0000000002-26-000001"


def test_exact_mode_has_no_score_and_matches_phrase(tmp_path) -> None:  # noqa: ANN001
    result = search_index(_root(tmp_path), "net income", mode="exact")
    assert result.hits == ()
    result = search_index(_root(tmp_path), "revenue grew", mode="exact")
    assert len(result.hits) == 1
    assert result.hits[0].score is None
    assert result.hits[0].filename == "primary.txt"


def test_regex_mode(tmp_path) -> None:  # noqa: ANN001
    result = search_index(_root(tmp_path), r"[Ll]iquid\w+", mode="regex")
    assert len(result.hits) == 1
    with pytest.raises(ValueError):
        search_index(_root(tmp_path), r"([", mode="regex")


def test_scope_filters_and_primary_only(tmp_path) -> None:  # noqa: ANN001
    root = _root(tmp_path)
    scoped = search_index(
        root,
        "revenue",
        mode="exact",
        scope=SearchScope(accessions=("0000000002-26-000001",)),
    )
    assert {hit.accession for hit in scoped.hits} == {"0000000002-26-000001"}
    primary = search_index(
        root,
        "revenue",
        mode="exact",
        scope=SearchScope(attachment_scope="primary_only"),
    )
    assert {hit.filename for hit in primary.hits} == {"primary.txt", "quarter.txt"}


def test_absent_target_reports_not_in_corpus(tmp_path) -> None:  # noqa: ANN001
    result = search_index(
        _root(tmp_path),
        "revenue",
        mode="exact",
        scope=SearchScope(accessions=("9999999999-26-000001",)),
    )
    assert result.hits == ()
    assert result.not_in_corpus == ("9999999999-26-000001",)
    assert result.coverage.targets[0].covered is False


def test_missing_index_reports_absence(tmp_path) -> None:  # noqa: ANN001
    result = search_index(
        tmp_path / "nope",
        "revenue",
        scope=SearchScope(accessions=("0000000001-26-000001",)),
    )
    assert result.hits == ()
    assert result.coverage.index_present is False
    assert result.not_in_corpus == ("0000000001-26-000001",)


def test_unknown_mode_refused(tmp_path) -> None:  # noqa: ANN001
    with pytest.raises(ValueError):
        search_index(_root(tmp_path), "revenue", mode="semantic")


_LEAF_DOCS = [
    (
        "0000000003-26-000001",
        3,
        "10-K",
        "swap.txt",
        "primary",
        "The company entered an interest rate swap agreement. "
        "The swap had a notional amount outstanding.\n",
    ),
    (
        "0000000004-26-000001",
        4,
        "10-K",
        "split.txt",
        "primary",
        "The company discussed interest rate risk at length. "
        "A swap was mentioned much later in the filing.\n",
    ),
    (
        "0000000005-26-000001",
        5,
        "10-K",
        "none.txt",
        "primary",
        "The company has no derivative positions and uses no swaps.\n",
    ),
]


def _leaf_root(tmp_path):  # noqa: ANN001, ANN202
    root = tmp_path / "leaf-index"
    build_index(root, _LEAF_DOCS)
    return root


def test_leaf_token_and_phrase_queries(tmp_path) -> None:  # noqa: ANN001
    from edgar_sec.engine.text_search.engine import search_leaves
    from edgar_sec.engine.text_search.models import LeafQuery, PhraseLeaf, TokenLeaf

    result = search_leaves(_leaf_root(tmp_path), LeafQuery(legs=(TokenLeaf("swap"),)))
    assert {hit.accession for hit in result.hits} == {
        "0000000003-26-000001",
        "0000000004-26-000001",
    }
    phrase = search_leaves(
        _leaf_root(tmp_path),
        LeafQuery(legs=(PhraseLeaf("interest rate swap"),)),
    )
    assert [hit.accession for hit in phrase.hits] == ["0000000003-26-000001"]


def test_leaf_near_and_near_phrase_widths(tmp_path) -> None:  # noqa: ANN001
    from edgar_sec.engine.text_search.engine import search_leaves
    from edgar_sec.engine.text_search.models import (
        LeafQuery,
        NearLeaf,
        NearPhraseLeaf,
    )

    near = search_leaves(
        _leaf_root(tmp_path),
        LeafQuery(legs=(NearLeaf("swap", "notional", 6),)),
    )
    assert [hit.accession for hit in near.hits] == ["0000000003-26-000001"]
    near_phrase = search_leaves(
        _leaf_root(tmp_path),
        LeafQuery(legs=(NearPhraseLeaf("interest rate swap", "notional", 12),)),
    )
    assert [hit.accession for hit in near_phrase.hits] == ["0000000003-26-000001"]


def test_sentence_leaf_requires_one_sentence(tmp_path) -> None:  # noqa: ANN001
    from edgar_sec.engine.text_search.engine import search_leaves
    from edgar_sec.engine.text_search.models import PhraseLeaf, SentenceLeaf

    result = search_leaves(
        _leaf_root(tmp_path),
        SentenceLeaf(legs=(PhraseLeaf("interest rate"), PhraseLeaf("swap agreement"))),
    )
    assert [hit.accession for hit in result.hits] == ["0000000003-26-000001"]


def test_sentence_form_index_backend_and_guards(tmp_path) -> None:  # noqa: ANN001
    from edgar_sec.engine.text_search.engine import evaluate_sentence_form
    from edgar_sec.engine.text_search.models import (
        LeafQuery,
        PhraseLeaf,
        SentenceForm,
        SentenceLeaf,
        TokenLeaf,
    )

    form = SentenceForm(
        pos=LeafQuery(legs=(TokenLeaf("swap"),)),
        sentence=SentenceLeaf(legs=(PhraseLeaf("interest rate swap"),)),
    )
    result = evaluate_sentence_form(_leaf_root(tmp_path), form)
    assert [hit.accession for hit in result.hits] == ["0000000003-26-000001"]

    negated = SentenceForm(
        pos=LeafQuery(legs=(TokenLeaf("swap"),)),
        sentence=SentenceLeaf(legs=(PhraseLeaf("interest rate swap"),)),
        neg=(LeafQuery(legs=(TokenLeaf("notional"),)),),
    )
    assert evaluate_sentence_form(_leaf_root(tmp_path), negated).hits == ()

    refused = SentenceForm(
        pos=LeafQuery(legs=(TokenLeaf("swap"),)),
        sentence=SentenceLeaf(legs=(PhraseLeaf("interest rate swap"),)),
        has_sentence_neg=True,
    )
    with pytest.raises(ValueError, match="sent_neg"):
        evaluate_sentence_form(_leaf_root(tmp_path), refused)


def test_leaf_evaluation_refuses_store_less_index(tmp_path) -> None:  # noqa: ANN001
    from edgar_sec.engine.text_search.engine import (
        LeafStoreRequiredError,
        search_leaves,
    )
    from edgar_sec.engine.text_search.models import LeafQuery, TokenLeaf
    from edgar_sec.infra.storage.text_index import TextIndexStore

    root = _leaf_root(tmp_path)
    (root / "positions.parquet").unlink()
    store = TextIndexStore(root)
    assert not store.has_positions()
    with pytest.raises(LeafStoreRequiredError, match="positions relation"):
        search_leaves(root, LeafQuery(legs=(TokenLeaf("swap"),)))

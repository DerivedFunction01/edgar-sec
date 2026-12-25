"""Tests for the facade text search surface."""

from __future__ import annotations

from edgar_sec.apps.client.facade import Edgar
from edgar_sec.pipelines.text_search.builder import build_index
from edgar_sec.pipelines.text_search.options import BuildOptions

from tests.pipelines.text_search.support import make_cache_db


def _edgar(tmp_path) -> Edgar:  # noqa: ANN001, ANN202
    artifacts = tmp_path / "artifacts"
    cache_db = make_cache_db(
        artifacts / "cache" / "documents.sqlite",
        [
            (
                "0000000001-26-000001",
                1,
                "10-K",
                "filing.txt",
                "Revenue grew strongly.\nLiquidity remains adequate.\n",
            )
        ],
    )
    build_index(BuildOptions(artifacts_root=artifacts, cache_db=cache_db))
    return Edgar(artifacts_root=artifacts)


def test_facade_bm25_search_with_coverage(tmp_path) -> None:  # noqa: ANN001
    result = _edgar(tmp_path).search_documents("revenue")
    assert result.hits
    assert result.hits[0].accession == "0000000001-26-000001"
    assert result.coverage.index_present
    assert result.coverage.documents_searched == 1


def test_facade_exact_search(tmp_path) -> None:  # noqa: ANN001
    result = _edgar(tmp_path).search_documents("liquidity remains", mode="exact")
    assert len(result.hits) == 1
    assert result.hits[0].score is None


def test_facade_scoped_absent_accession(tmp_path) -> None:  # noqa: ANN001
    result = _edgar(tmp_path).search_documents(
        "revenue", accessions=("9999999999-26-000001",)
    )
    assert result.hits == ()
    assert result.not_in_corpus == ("9999999999-26-000001",)


def _leaf_edgar_index(tmp_path):  # noqa: ANN001, ANN202
    artifacts = tmp_path / "artifacts"
    cache_db = make_cache_db(
        artifacts / "cache" / "documents.sqlite",
        [
            (
                "0000000007-26-000001",
                7,
                "10-K",
                "filing.txt",
                "The company entered an interest rate swap agreement. "
                "The swap had a notional amount outstanding.\n",
            ),
            (
                "0000000008-26-000001",
                8,
                "10-K",
                "other.txt",
                "The company discussed interest rate risk. "
                "A swap appeared in a later sentence entirely.\n",
            ),
        ],
    )
    result = build_index(BuildOptions(artifacts_root=artifacts, cache_db=cache_db))
    return result.index_root


def test_search_documents_leaves_over_built_index(tmp_path) -> None:  # noqa: ANN001
    from edgar_sec.apps.client.search.text_search import search_documents_leaves
    from edgar_sec.engine.text_search.models import LeafQuery, NearPhraseLeaf

    root = _leaf_edgar_index(tmp_path)
    result = search_documents_leaves(
        LeafQuery(legs=(NearPhraseLeaf("interest rate swap", "notional", 12),)),
        index_root=root,
    )
    assert [hit.accession for hit in result.hits] == ["0000000007-26-000001"]
    assert result.coverage.index_present


def test_search_documents_sentence_form_over_built_index(tmp_path) -> None:  # noqa: ANN001
    from edgar_sec.apps.client.search.text_search import (
        search_documents_sentence_form,
    )
    from edgar_sec.engine.text_search.models import (
        LeafQuery,
        PhraseLeaf,
        SentenceForm,
        SentenceLeaf,
        TokenLeaf,
    )

    root = _leaf_edgar_index(tmp_path)
    form = SentenceForm(
        pos=LeafQuery(legs=(TokenLeaf("swap"),)),
        sentence=SentenceLeaf(legs=(PhraseLeaf("interest rate swap"),)),
    )
    result = search_documents_sentence_form(form, index_root=root)
    assert [hit.accession for hit in result.hits] == ["0000000007-26-000001"]

"""Leaf type contracts: normalization, validation, dropped forms."""

from __future__ import annotations

import pytest

from edgar_sec.engine.text_search.models import (
    LeafQuery,
    NearLeaf,
    NearPhraseLeaf,
    PhraseLeaf,
    SentenceForm,
    SentenceLeaf,
    TokenLeaf,
)


def test_token_leaf_normalizes_to_index_token_space() -> None:
    assert TokenLeaf("Swap").token == "swap"


def test_token_leaf_rejects_multi_token_and_sub_token_operands() -> None:
    with pytest.raises(ValueError, match="one index token"):
        TokenLeaf("interest rate")
    with pytest.raises(ValueError, match="one index token"):
        TokenLeaf("a")


def test_dynamic_fiscal_year_tokens_do_not_carry() -> None:
    with pytest.raises(ValueError, match="do not carry"):
        TokenLeaf("{fy}")


def test_phrase_leaf_normalizes_and_rejects_empty() -> None:
    assert PhraseLeaf("Interest   Rate Swap").text == "interest rate swap"
    with pytest.raises(ValueError, match="no index token"):
        PhraseLeaf("")


def test_near_leaf_requires_bare_tokens_and_positive_width() -> None:
    leaf = NearLeaf("swap", "notional", 12, ordered=True)
    assert (leaf.left, leaf.right, leaf.width, leaf.ordered) == (
        "swap",
        "notional",
        12,
        True,
    )
    with pytest.raises(ValueError, match="one index token"):
        NearLeaf("interest rate", "swap", 12)
    with pytest.raises(ValueError, match="width"):
        NearLeaf("swap", "notional", 0)


def test_near_phrase_leaf_accepts_phrase_operands() -> None:
    leaf = NearPhraseLeaf("interest rate swap", "notional amount", 20)
    assert leaf.left == "interest rate swap"
    assert leaf.right == "notional amount"


def test_leaf_query_requires_legs_and_normalizes_or_series() -> None:
    with pytest.raises(ValueError, match="no legs"):
        LeafQuery()
    query = LeafQuery(legs=(TokenLeaf("swap"),), or_series=("Credit Default",))
    assert query.or_series == ("credit default",)


def test_sentence_leaf_requires_legs() -> None:
    with pytest.raises(ValueError, match="no legs"):
        SentenceLeaf()
    leaf = SentenceLeaf(legs=(PhraseLeaf("interest rate swap"),))
    assert leaf.legs[0].text == "interest rate swap"  # type: ignore[union-attr]


def test_sentence_form_defaults_match_translator_form() -> None:
    form = SentenceForm(
        pos=LeafQuery(legs=(TokenLeaf("swap"),)),
        sentence=SentenceLeaf(legs=(TokenLeaf("swap"),)),
    )
    assert form.local_neg_win == 12
    assert form.min_hits == 1
    assert form.has_sentence_neg is False

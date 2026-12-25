"""Typed leaf compilation for the live EFTS endpoint.

Token and phrase leaves compile into the query record; near,
near-phrase, and sentence forms refuse or widen, with reasons named.
"""

from __future__ import annotations

from dataclasses import dataclass

from edgar_sec.engine.text_search.models import (
    LeafQuery,
    NearLeaf,
    NearPhraseLeaf,
    PhraseLeaf,
    SentenceLeaf,
    TokenLeaf,
)

from .efts import EftsHit, EftsLeafError, EftsQuery

__all__ = [
    "SentenceApproximation",
    "compile_leaf_query",
    "compile_sentence_approximation",
    "hits_in_period_years",
]


_NEAR_PROBE_REFUSAL = (
    "near leaves are not probe-verified on the live endpoint: the "
    "2026-12-24 probe of the slop form could not distinguish it from "
    "an exact phrase within the result window, and the width-1 form "
    "returned an error body; near forms evaluate on the local "
    "positional index only"
)

_SENTENCE_NEG_REFUSAL = (
    "refused: sentence-negation (sent_neg) forms have no document-level "
    "NEAR equivalent; sentence exhaustion cannot be carried"
)


def _leaf_fragment(leaf: object) -> str:
    """The live ``q`` fragment for one leaf leg, or a named refusal."""
    if isinstance(leaf, TokenLeaf):
        return leaf.token
    if isinstance(leaf, PhraseLeaf):
        return f'"{leaf.text}"'
    if isinstance(leaf, NearLeaf):
        raise EftsLeafError(_NEAR_PROBE_REFUSAL)
    if isinstance(leaf, NearPhraseLeaf):
        raise EftsLeafError(
            "near-phrase leaves are index-side only: the endpoint takes "
            "bare-token NEAR operands, and a phrase operand's positions "
            "exist only in a positional index"
        )
    raise EftsLeafError(f"unsupported leaf leg for the live endpoint: {leaf!r}")


def compile_leaf_query(
    query: LeafQuery,
    *,
    forms: tuple[str, ...] = (),
    ciks: tuple[str, ...] = (),
    items: tuple[str, ...] = (),
    startdt: str | None = None,
    enddt: str | None = None,
) -> EftsQuery:
    """Compile a typed leaf query into the live query record.

    Near, near-phrase, and sentence forms refuse, reasons named.
    """
    fragments = [_leaf_fragment(leg) for leg in query.legs]
    if query.or_series:
        group = " OR ".join(f'"{item}"' for item in query.or_series)
        syntax = " ".join([*fragments, f"({group})"]).strip()
        return EftsQuery(
            forms=forms,
            ciks=ciks,
            items=items,
            startdt=startdt,
            enddt=enddt,
            sec_syntax=syntax,
        )
    return EftsQuery(
        text=" ".join(fragments),
        forms=forms,
        ciks=ciks,
        items=items,
        startdt=startdt,
        enddt=enddt,
    )


@dataclass(frozen=True, slots=True)
class SentenceApproximation:
    """A sentence form's wider document-level form, labelled as such.

    ``leaf_query`` is the local NEAR form; ``live_query`` carries the label.
    """

    leaf_query: LeafQuery
    live_query: EftsQuery
    approximation_class: str
    slack_basis: str


def compile_sentence_approximation(
    form: SentenceLeaf,
    *,
    slack: int = 100,
    has_sentence_neg: bool = False,
    forms: tuple[str, ...] = (),
    ciks: tuple[str, ...] = (),
    items: tuple[str, ...] = (),
    startdt: str | None = None,
    enddt: str | None = None,
) -> SentenceApproximation:
    """The translator's NEAR emission: a sentence form, widened, labelled.

    Legs become pairwise near-phrase legs at ``slack`` width.
    """
    if has_sentence_neg:
        raise EftsLeafError(_SENTENCE_NEG_REFUSAL)
    operands: list[str] = []
    for leg in form.legs:
        if isinstance(leg, (TokenLeaf, PhraseLeaf)):
            operands.append(leg.token if isinstance(leg, TokenLeaf) else leg.text)
        elif isinstance(leg, (NearLeaf, NearPhraseLeaf)):
            operands.append(leg.left)
            operands.append(leg.right)
    if not operands:
        raise EftsLeafError("a sentence form carries no compilable legs")
    near_legs: list[NearPhraseLeaf] = [
        NearPhraseLeaf(operands[i], operands[i + 1], slack)
        for i in range(len(operands) - 1)
    ]
    leaf_query = LeafQuery(
        legs=tuple(near_legs) if near_legs else (TokenLeaf(operands[0]),),
        or_series=form.or_series,
    )
    fragments = [f'"{operand}"' if " " in operand else operand for operand in operands]
    if form.or_series:
        fragments.extend(f'"{item}"' for item in form.or_series)
    live_query = EftsQuery(
        text=" ".join(fragments),
        forms=forms,
        ciks=ciks,
        items=items,
        startdt=startdt,
        enddt=enddt,
        approximation="slack_wider:doc_level_near",
    )
    return SentenceApproximation(
        leaf_query=leaf_query,
        live_query=live_query,
        approximation_class="slack_wider",
        slack_basis=(
            f"near width {slack} (source p99 sentence-length basis, "
            "source token space; re-derivation in this repo's token "
            "space owed)"
        ),
    )


def hits_in_period_years(
    hits: tuple[EftsHit, ...], years: set[int]
) -> tuple[EftsHit, ...]:
    """Hits whose ``period_ending`` year is in ``years``.

    The live binding for year-offset forms, over the carried field.
    """
    out: list[EftsHit] = []
    for hit in hits:
        if hit.period_ending is None:
            continue
        try:
            year = int(hit.period_ending[:4])
        except ValueError:
            continue
        if year in years:
            out.append(hit)
    return tuple(out)

"""Result and scope types for text search over acquired holdings.

Leaf types port the lifecycle's typed EFTS leaves (pin 766b6bb) into
this repo's token space; fiscal-year forms are dropped at the port.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from edgar_sec.infra.storage.text_index import tokenize_query

__all__ = [
    "Coverage",
    "Leaf",
    "LeafHit",
    "LeafQuery",
    "LeafResult",
    "NearLeaf",
    "NearPhraseLeaf",
    "PhraseLeaf",
    "SearchHit",
    "SearchResult",
    "SearchScope",
    "SentenceForm",
    "SentenceLeaf",
    "TargetVerdict",
    "TokenLeaf",
]


def _tokens(text: str) -> tuple[str, ...]:
    """Normalized token stream for one leaf operand, in index token space."""
    if "{" in text or "}" in text:
        raise ValueError(
            "dynamic fiscal-year tokens do not carry at the port: "
            f"{text!r} (they return only through the one-owner year pipeline)"
        )
    return tuple(tokenize_query(text))


def _single_token(text: str, kind: str) -> str:
    tokens = _tokens(text)
    if len(tokens) != 1:
        raise ValueError(f"{kind} operand must be one index token: {text!r}")
    return tokens[0]


def _phrase_text(text: str, kind: str) -> str:
    tokens = _tokens(text)
    if not tokens:
        raise ValueError(f"{kind} operand carries no index token: {text!r}")
    return " ".join(tokens)


@dataclass(frozen=True, slots=True)
class TokenLeaf:
    """One bare token, matched on its stored positions."""

    token: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "token", _single_token(self.token, "token"))


@dataclass(frozen=True, slots=True)
class PhraseLeaf:
    """A contiguous token phrase; its position is its first token's."""

    text: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "text", _phrase_text(self.text, "phrase"))


@dataclass(frozen=True, slots=True)
class NearLeaf:
    """Two bare tokens within ``width`` tokens of each other."""

    left: str
    right: str
    width: int
    ordered: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "left", _single_token(self.left, "near"))
        object.__setattr__(self, "right", _single_token(self.right, "near"))
        if self.width < 1:
            raise ValueError(f"near width must be >= 1: {self.width}")


@dataclass(frozen=True, slots=True)
class NearPhraseLeaf:
    """Two token-or-phrase operands within ``width`` tokens.

    Index-side only: phrase operands position at their start token.
    """

    left: str
    right: str
    width: int
    ordered: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "left", _phrase_text(self.left, "near-phrase"))
        object.__setattr__(self, "right", _phrase_text(self.right, "near-phrase"))
        if self.width < 1:
            raise ValueError(f"near width must be >= 1: {self.width}")


Leaf = TokenLeaf | PhraseLeaf | NearLeaf | NearPhraseLeaf


@dataclass(frozen=True, slots=True)
class LeafQuery:
    """A leg tree: every leg must hit, and one ``or_series`` item must hit."""

    legs: tuple[Leaf, ...] = ()
    or_series: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.legs and not self.or_series:
            raise ValueError("a leaf query carries no legs")
        object.__setattr__(
            self,
            "or_series",
            tuple(_phrase_text(item, "or_series") for item in self.or_series),
        )


@dataclass(frozen=True, slots=True)
class SentenceLeaf:
    """Sentence scope: every leg must co-occur inside one sentence."""

    legs: tuple[Leaf, ...] = ()
    or_series: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.legs and not self.or_series:
            raise ValueError("a sentence-scope leaf carries no legs")
        object.__setattr__(
            self,
            "or_series",
            tuple(_phrase_text(item, "or_series") for item in self.or_series),
        )


@dataclass(frozen=True, slots=True)
class SentenceForm:
    """A presented sentence form for the index backend.

    ``has_sentence_neg`` forms are refused by both translator paths.
    """

    pos: LeafQuery
    sentence: SentenceLeaf
    neg: tuple[LeafQuery, ...] = ()
    local_neg: tuple[LeafQuery, ...] = ()
    local_neg_win: int = 12
    min_hits: int = 1
    has_sentence_neg: bool = False

    def __post_init__(self) -> None:
        if self.local_neg_win < 1:
            raise ValueError(f"local_neg_win must be >= 1: {self.local_neg_win}")
        if self.min_hits < 1:
            raise ValueError(f"min_hits must be >= 1: {self.min_hits}")


@dataclass(frozen=True, slots=True)
class LeafHit:
    """One document-level leaf hit with its primary-leg count."""

    accession: str
    filename: str
    payload_sha256: str
    primary_count: int


@dataclass(frozen=True, slots=True)
class LeafResult:
    """Leaf hits plus coverage, in the engine's result form."""

    hits: tuple[LeafHit, ...]
    coverage: Coverage
    not_in_corpus: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class SearchScope:
    """Caller filters; attachment scope is explicit, never silently primary."""

    accessions: tuple[str, ...] = ()
    ciks: tuple[int, ...] = ()
    forms: tuple[str, ...] = ()
    date_from: str | None = None
    date_to: str | None = None
    attachment_scope: str = "all_documents"


@dataclass(frozen=True, slots=True)
class SearchHit:
    """One chunk-level hit with its document identity and excerpt."""

    accession: str
    filename: str
    logical_document_id: str | None
    document_role: str | None
    section_name: str | None
    note_label: str | None
    start_line: int
    end_line: int
    excerpt: str
    score: float | None = None


@dataclass(frozen=True, slots=True)
class TargetVerdict:
    """Whether one caller-named target is in the indexed corpus at all."""

    target: str
    covered: bool


@dataclass(frozen=True, slots=True)
class Coverage:
    """What the search actually ran over, stated on every result."""

    index_present: bool
    source_snapshot_id: str | None
    built_at: str | None
    accessions_searched: int
    documents_searched: int
    chunks_searched: int
    targets: tuple[TargetVerdict, ...] = ()


@dataclass(frozen=True, slots=True)
class SearchResult:
    """Hits plus coverage; an absent target is never a plain no-match."""

    query: str
    mode: str
    hits: tuple[SearchHit, ...]
    coverage: Coverage
    not_in_corpus: tuple[str, ...] = field(default_factory=tuple)

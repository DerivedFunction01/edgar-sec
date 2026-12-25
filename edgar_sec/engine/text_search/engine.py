"""BM25 ranking and exact/regex matching over the text index store.

Scores come from the index's stored corpus statistics; exact and regex
modes scan chunk text in DuckDB and carry no score.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from bisect import bisect_right

from edgar_sec.infra.storage.duckdb import DuckDBError
from edgar_sec.infra.storage.text_index import TextIndexStore, tokenize_query

from .models import (
    Coverage,
    Leaf,
    LeafHit,
    LeafQuery,
    LeafResult,
    NearLeaf,
    NearPhraseLeaf,
    PhraseLeaf,
    SearchHit,
    SearchResult,
    SearchScope,
    SentenceForm,
    SentenceLeaf,
    TargetVerdict,
    TokenLeaf,
)

_K1 = 1.2
_B = 0.75
_EXCERPT_RADIUS = 160
_MODES = ("bm25", "exact", "regex")


class LeafStoreRequiredError(ValueError):
    """A leaf evaluation needs a store relation the index does not carry.

    Raised, never degraded to a silent fallback.
    """


def _filter_sql(scope: SearchScope, params: list[object]) -> str:
    """WHERE clauses over the documents alias ``d``, values bound as params."""
    clauses: list[str] = []
    if scope.accessions:
        marks = ", ".join("?" for _ in scope.accessions)
        clauses.append(f"d.accession IN ({marks})")
        params.extend(scope.accessions)
    if scope.ciks:
        marks = ", ".join("?" for _ in scope.ciks)
        clauses.append(f"d.cik IN ({marks})")
        params.extend(scope.ciks)
    if scope.forms:
        marks = ", ".join("?" for _ in scope.forms)
        clauses.append(f"d.form IN ({marks})")
        params.extend(scope.forms)
    if scope.date_from is not None:
        clauses.append("d.filing_date >= ?")
        params.append(scope.date_from)
    if scope.date_to is not None:
        clauses.append("d.filing_date <= ?")
        params.append(scope.date_to)
    if scope.attachment_scope == "primary_only":
        clauses.append("d.document_role = 'primary'")
    elif scope.attachment_scope != "all_documents":
        raise ValueError(f"unknown attachment_scope: {scope.attachment_scope!r}")
    return (" WHERE " + " AND ".join(clauses)) if clauses else ""


def _excerpt(text: str, needle: str | None, pattern: re.Pattern[str] | None) -> str:
    """A slice of the stored chunk text around the first match."""
    start = 0
    if pattern is not None:
        match = pattern.search(text)
        if match is not None:
            start = match.start()
    elif needle:
        found = text.lower().find(needle.lower())
        if found >= 0:
            start = found
    low = max(0, start - _EXCERPT_RADIUS)
    high = min(len(text), start + _EXCERPT_RADIUS)
    return text[low:high]


def _coverage(con, store: TextIndexStore, scope: SearchScope) -> Coverage:  # noqa: ANN001, ANN202
    stats = store.corpus_stats() or {}
    params: list[object] = []
    where = _filter_sql(scope, params)
    row = con.execute(
        f"SELECT count(DISTINCT d.accession), count(*), "
        f"count(DISTINCT c.chunk_id) FROM documents d "
        f"JOIN chunks c ON c.payload_sha256 = d.payload_sha256{where}",
        params,
    ).fetchone()
    targets: list[TargetVerdict] = []
    for accession in scope.accessions:
        found = con.execute(
            "SELECT count(*) FROM documents WHERE accession = ?", [accession]
        ).fetchone()
        targets.append(TargetVerdict(accession, bool(found and found[0])))
    for cik in scope.ciks:
        found = con.execute(
            "SELECT count(*) FROM documents WHERE cik = ?", [cik]
        ).fetchone()
        targets.append(TargetVerdict(str(cik), bool(found and found[0])))
    return Coverage(
        index_present=True,
        source_snapshot_id=stats.get("source_snapshot_id"),  # type: ignore[arg-type]
        built_at=stats.get("built_at"),  # type: ignore[arg-type]
        accessions_searched=int(row[0]) if row else 0,
        documents_searched=int(row[1]) if row else 0,
        chunks_searched=int(row[2]) if row else 0,
        targets=tuple(targets),
    )


def _hit(row, excerpt: str, score: float | None) -> SearchHit:  # noqa: ANN001, ANN202
    return SearchHit(
        accession=str(row[0]),
        filename=str(row[1]),
        logical_document_id=str(row[2]) if row[2] is not None else None,
        document_role=str(row[3]) if row[3] is not None else None,
        section_name=str(row[4]) if row[4] is not None else None,
        note_label=str(row[5]) if row[5] is not None else None,
        start_line=int(row[6]),
        end_line=int(row[7]),
        excerpt=excerpt,
        score=score,
    )


_COLUMNS = (
    "d.accession, d.filename, d.logical_document_id, d.document_role, "
    "c.section_name, c.note_label, c.start_line, c.end_line, c.chunk_text"
)


def _bm25_hits(con, query: str, scope: SearchScope, limit: int) -> list[SearchHit]:  # noqa: ANN001, ANN202
    terms = tokenize_query(query)
    if not terms:
        return []
    stats_rows = con.execute(
        "SELECT term, chunk_frequency FROM term_stats WHERE term IN "
        f"({', '.join('?' for _ in terms)})",
        terms,
    ).fetchall()
    if not stats_rows:
        return []
    total_chunks_row = con.execute("SELECT chunk_count FROM corpus_stats").fetchone()
    total_chunks = float(total_chunks_row[0]) if total_chunks_row else 0.0
    avg_row = con.execute("SELECT avg_chunk_length FROM corpus_stats").fetchone()
    avg_length = float(avg_row[0]) if avg_row and avg_row[0] else 1.0
    con.execute("CREATE OR REPLACE TEMP TABLE query_terms (term VARCHAR, idf DOUBLE)")
    con.executemany(
        "INSERT INTO query_terms VALUES (?, ?)",
        [
            (
                str(term),
                math.log(1.0 + (total_chunks - float(df) + 0.5) / (float(df) + 0.5)),
            )
            for term, df in stats_rows
        ],
    )
    return _bm25_rows(con, scope, limit, avg_length, terms)


def _bm25_rows(
    con, scope: SearchScope, limit: int, avg_length: float, terms
) -> list[SearchHit]:  # noqa: ANN001, ANN202
    params: list[object] = []
    where = _filter_sql(scope, params)
    sql = (
        f"SELECT {_COLUMNS}, sum("
        f"p.term_frequency * (? + 1) / "
        f"(p.term_frequency + ? * (1 - ? + ? * p.chunk_length / ?)) "
        f"* qt.idf) AS score "
        f"FROM postings p "
        f"JOIN query_terms qt ON qt.term = p.term "
        f"JOIN chunks c ON c.chunk_id = p.chunk_id "
        f"JOIN documents d ON d.payload_sha256 = c.payload_sha256"
        f"{where} "
        f"GROUP BY ALL ORDER BY score DESC, d.accession, d.filename, c.start_line "
        f"LIMIT ?"
    )
    rows = con.execute(
        sql, [_K1, _K1, _B, _B, avg_length, *params, int(limit)]
    ).fetchall()
    hits: list[SearchHit] = []
    for row in rows:
        hits.append(_hit(row, _excerpt(str(row[8]), terms[0], None), float(row[9])))
    return hits


def _scan_hits(
    con, query: str, mode: str, scope: SearchScope, limit: int
) -> list[SearchHit]:  # noqa: ANN001, ANN202
    params: list[object] = []
    where = _filter_sql(scope, params)
    if mode == "exact":
        predicate = "contains(lower(c.chunk_text), lower(?))"
        params.insert(0, query)
        pattern = None
        needle: str | None = query
    else:
        predicate = "regexp_matches(c.chunk_text, ?)"
        params.insert(0, query)
        try:
            pattern = re.compile(query)
        except re.error as exc:
            raise ValueError(f"invalid regex: {exc}") from exc
        needle = None
    sql = (
        f"SELECT {_COLUMNS} FROM chunks c "
        f"JOIN documents d ON d.payload_sha256 = c.payload_sha256 "
        f"WHERE {predicate}"
        f"{where.replace(' WHERE ', ' AND ', 1) if where else ''} "
        f"ORDER BY d.accession, d.filename, c.start_line LIMIT ?"
    )
    try:
        rows = con.execute(sql, [*params, int(limit)]).fetchall()
    except DuckDBError as exc:
        raise ValueError(f"invalid {mode} query: {exc}") from exc
    return [_hit(row, _excerpt(str(row[8]), needle, pattern), None) for row in rows]


def _two_pointer_near(p1, p2, width: int, ordered: bool = False) -> bool:  # noqa: ANN001, ANN202
    """True when any left/right position pair lies within ``width``."""
    i = 0
    j = 0
    if ordered:
        while i < len(p1) and j < len(p2):
            a = p1[i]
            b = p2[j]
            if b <= a:
                j += 1
            elif (b - a) <= width:
                return True
            else:
                i += 1
        return False
    while i < len(p1) and j < len(p2):
        a = p1[i]
        b = p2[j]
        if a == b:
            i += 1
            continue
        if abs(a - b) <= width:
            return True
        if a < b:
            i += 1
        else:
            j += 1
    return False


def _near_anchor_positions(p1, p2, width: int, ordered: bool = False) -> list[int]:  # noqa: ANN001, ANN202
    """Left positions with a right position within ``width``."""
    out: list[int] = []
    j = 0
    for a in p1:
        while j < len(p2) and p2[j] < a - width:
            j += 1
        k = j
        while k < len(p2) and p2[k] <= a + width:
            if ordered:
                if a < p2[k] <= a + width:
                    out.append(a)
                    break
            elif p2[k] != a:
                out.append(a)
                break
            k += 1
    return out


def _count_near_pairs(pl, pr, width: int, ordered: bool = False) -> int:  # noqa: ANN001, ANN202
    """Left positions with a right partner within ``width``, consumed in order."""
    cnt, j = 0, 0
    for a in pl:
        if ordered:
            while j < len(pr) and pr[j] <= a:
                j += 1
            if j < len(pr) and (pr[j] - a) <= width:
                cnt += 1
                j += 1
        else:
            while j < len(pr) and pr[j] < a - width:
                j += 1
            if j < len(pr) and abs(pr[j] - a) <= width and pr[j] != a:
                cnt += 1
                j += 1
    return cnt


def _operand_positions(operand: str, per_term: dict[str, list[int]]) -> list[int]:
    """Anchor positions of a token-or-phrase operand in one payload."""
    words = operand.split()
    if not words:
        return []
    lists = [per_term.get(word) for word in words]
    if any(not positions for positions in lists):
        return []
    if len(words) == 1:
        return list(lists[0])  # type: ignore[arg-type]
    tail = [set(positions) for positions in lists[1:]]  # type: ignore[arg-type]
    return [
        start
        for start in lists[0]  # type: ignore[union-attr]
        if all((start + k) in tail[k - 1] for k in range(1, len(words)))
    ]


def _leg_anchor_positions(leg: Leaf, per_term: dict[str, list[int]]) -> list[int]:
    """Anchor positions where one leaf leg fires in one payload."""
    if isinstance(leg, TokenLeaf):
        return list(per_term.get(leg.token, ()))
    if isinstance(leg, PhraseLeaf):
        return _operand_positions(leg.text, per_term)
    if isinstance(leg, NearLeaf):
        left = per_term.get(leg.left, ())
        right = per_term.get(leg.right, ())
        if not left or not right:
            return []
        return _near_anchor_positions(left, right, leg.width, leg.ordered)
    if isinstance(leg, NearPhraseLeaf):
        left = _operand_positions(leg.left, per_term)
        right = _operand_positions(leg.right, per_term)
        if not left or not right:
            return []
        return _near_anchor_positions(left, right, leg.width, leg.ordered)
    raise TypeError(f"unknown leaf leg: {leg!r}")


def _leg_count(leg: Leaf, per_term: dict[str, list[int]]) -> int:
    """Occurrence count of one leg in one payload, for primary counts."""
    if isinstance(leg, (NearLeaf, NearPhraseLeaf)):
        if isinstance(leg, NearLeaf):
            left = list(per_term.get(leg.left, ()))
            right = list(per_term.get(leg.right, ()))
        else:
            left = _operand_positions(leg.left, per_term)
            right = _operand_positions(leg.right, per_term)
        if not left or not right:
            return 0
        return _count_near_pairs(left, right, leg.width, leg.ordered)
    return len(_leg_anchor_positions(leg, per_term))


def _query_terms(query: LeafQuery | SentenceLeaf) -> list[str]:
    """Every index token any leg or or_series item can touch."""
    terms: list[str] = []

    def add(text: str) -> None:
        for token in text.split():
            if token not in terms:
                terms.append(token)

    for leg in query.legs:
        if isinstance(leg, TokenLeaf):
            add(leg.token)
        elif isinstance(leg, PhraseLeaf):
            add(leg.text)
        elif isinstance(leg, (NearLeaf, NearPhraseLeaf)):
            add(leg.left)
            add(leg.right)
    for item in query.or_series:
        add(item)
    return terms


def _candidate_documents(con, scope: SearchScope):  # noqa: ANN001, ANN202
    """payload -> (accession, filename) for documents inside the scope."""
    params: list[object] = []
    where = _filter_sql(scope, params)
    rows = con.execute(
        f"SELECT d.payload_sha256, d.accession, d.filename FROM documents d{where}",
        params,
    ).fetchall()
    return {str(row[0]): (str(row[1]), str(row[2])) for row in rows}


def _positions_by_payload(con, terms: list[str], payloads: set[str]):  # noqa: ANN001, ANN202
    """term positions per payload, fetched for the query's terms only."""
    out: dict[str, dict[str, list[int]]] = {payload: {} for payload in payloads}
    if not terms or not payloads:
        return out
    con.execute("CREATE OR REPLACE TEMP TABLE leaf_payloads (payload_sha256 VARCHAR)")
    con.executemany(
        "INSERT INTO leaf_payloads VALUES (?)", [(p,) for p in sorted(payloads)]
    )
    marks = ", ".join("?" for _ in terms)
    rows = con.execute(
        f"SELECT term, payload_sha256, positions FROM positions "
        f"WHERE term IN ({marks}) "
        f"AND payload_sha256 IN (SELECT payload_sha256 FROM leaf_payloads)",
        terms,
    ).fetchall()
    for term, payload, positions in rows:
        out[str(payload)][str(term)] = [int(p) for p in positions]
    return out


def _eval_leaf_query(positions, query: LeafQuery):  # noqa: ANN001, ANN202
    """payload -> primary count for payloads where every leg hits."""
    out: dict[str, int] = {}
    for payload, per_term in positions.items():
        counts: list[int] = []
        for leg in query.legs:
            count = _leg_count(leg, per_term)
            if count == 0:
                counts = []
                break
            counts.append(count)
        if not counts and query.legs:
            continue
        if query.or_series:
            or_count = sum(
                len(_operand_positions(item, per_term)) for item in query.or_series
            )
            if or_count == 0:
                continue
            counts.append(or_count)
        out[payload] = min(counts) if counts else 0
    return out


def _eval_sentence_leaf(positions, ends_by_payload, query: SentenceLeaf):  # noqa: ANN001, ANN202
    """payload -> qualifying anchor positions, one sentence carrying all legs."""
    out: dict[str, list[int]] = {}
    for payload, per_term in positions.items():
        ends = ends_by_payload.get(payload)
        if ends is None:
            continue
        leg_sentences: list[set[int]] = []
        anchors: list[int] = []
        for leg in query.legs:
            leg_anchors = _leg_anchor_positions(leg, per_term)
            if not leg_anchors:
                leg_sentences = []
                break
            leg_sentences.append({bisect_right(ends, p) for p in leg_anchors})
            anchors.extend(leg_anchors)
        if query.legs and not leg_sentences:
            continue
        if query.or_series:
            or_sentences: set[int] = set()
            for item in query.or_series:
                for start in _operand_positions(item, per_term):
                    or_sentences.add(bisect_right(ends, start))
            if not or_sentences:
                continue
            leg_sentences.append(or_sentences)
        if not leg_sentences:
            continue
        common = set.intersection(*leg_sentences)
        if not common:
            continue
        out[payload] = sorted(p for p in anchors if bisect_right(ends, p) in common)
    return out


def _sentence_ends_by_payload(con, payloads: set[str]):  # noqa: ANN001, ANN202
    """payload -> sentence-end token counts, for candidate payloads."""
    con.execute("CREATE OR REPLACE TEMP TABLE leaf_payloads (payload_sha256 VARCHAR)")
    con.executemany(
        "INSERT INTO leaf_payloads VALUES (?)", [(p,) for p in sorted(payloads)]
    )
    rows = con.execute(
        "SELECT payload_sha256, ends FROM sentence_ends "
        "WHERE payload_sha256 IN (SELECT payload_sha256 FROM leaf_payloads)"
    ).fetchall()
    return {str(payload): [int(e) for e in ends] for payload, ends in rows}


def _leaf_result(documents, counts, coverage, limit: int) -> LeafResult:  # noqa: ANN001, ANN202
    hits = tuple(
        LeafHit(
            accession=documents[payload][0],
            filename=documents[payload][1],
            payload_sha256=payload,
            primary_count=int(count),
        )
        for payload, count in sorted(
            counts.items(), key=lambda item: documents[item[0]]
        )[: int(limit)]
    )
    not_in_corpus = tuple(t.target for t in coverage.targets if not t.covered)
    return LeafResult(hits=hits, coverage=coverage, not_in_corpus=not_in_corpus)


def search_leaves(
    index_root: Path | str,
    query: LeafQuery | SentenceLeaf,
    *,
    scope: SearchScope | None = None,
    limit: int = 50,
) -> LeafResult:
    """Evaluate a leaf query over the stored positional index.

    Raises LeafStoreRequiredError when a needed relation is absent.
    """
    effective_scope = scope if scope is not None else SearchScope()
    store = TextIndexStore(index_root)
    if not store.exists() and not store.chunks_path.is_file():
        targets = tuple(
            TargetVerdict(target, False)
            for target in (
                *effective_scope.accessions,
                *(str(c) for c in effective_scope.ciks),
            )
        )
        return LeafResult(
            hits=(),
            coverage=Coverage(
                index_present=False,
                source_snapshot_id=None,
                built_at=None,
                accessions_searched=0,
                documents_searched=0,
                chunks_searched=0,
                targets=targets,
            ),
            not_in_corpus=tuple(t.target for t in targets),
        )
    if not store.has_positions():
        raise LeafStoreRequiredError(
            "leaf evaluation requires the positions relation; "
            "rebuild the index with the current builder"
        )
    if isinstance(query, SentenceLeaf) and not store.has_sentence_ends():
        raise LeafStoreRequiredError(
            "[SENTENCE_ENDS_REQUIRED] sentence evaluation requires the "
            "sentence_ends relation; rebuild the index with the current builder"
        )
    con = store.connect()
    try:
        coverage = _coverage(con, store, effective_scope)
        documents = _candidate_documents(con, effective_scope)
        positions = _positions_by_payload(con, _query_terms(query), set(documents))
        if isinstance(query, SentenceLeaf):
            ends = _sentence_ends_by_payload(con, set(documents))
            anchors = _eval_sentence_leaf(positions, ends, query)
            counts = {payload: len(pos) for payload, pos in anchors.items()}
        else:
            counts = _eval_leaf_query(positions, query)
    finally:
        con.close()
    return _leaf_result(documents, counts, coverage, limit)


_SENTENCE_NEG_REFUSAL = (
    "refused: sentence-negation (sent_neg) forms have no document-level "
    "NEAR/index equivalent; sentence exhaustion cannot be carried"
)


def evaluate_sentence_form(
    index_root: Path | str,
    form: SentenceForm,
    *,
    scope: SearchScope | None = None,
    limit: int = 50,
) -> LeafResult:
    """The translator's index backend: exact sentence form over survivors.

    Positive pass, sentence leaf, neg exclusion, local-neg subtraction.
    """
    if form.has_sentence_neg:
        raise ValueError(_SENTENCE_NEG_REFUSAL)
    effective_scope = scope if scope is not None else SearchScope()
    store = TextIndexStore(index_root)
    if not store.has_positions():
        raise LeafStoreRequiredError(
            "leaf evaluation requires the positions relation; "
            "rebuild the index with the current builder"
        )
    if not store.has_sentence_ends():
        raise LeafStoreRequiredError(
            "[SENTENCE_ENDS_REQUIRED] sentence evaluation requires the "
            "sentence_ends relation; rebuild the index with the current builder"
        )
    con = store.connect()
    try:
        coverage = _coverage(con, store, effective_scope)
        documents = _candidate_documents(con, effective_scope)
        terms = _query_terms(form.pos)
        for extra in (form.sentence, *form.neg, *form.local_neg):
            for token in _query_terms(extra):  # type: ignore[arg-type]
                if token not in terms:
                    terms.append(token)
        positions = _positions_by_payload(con, terms, set(documents))
        survivors = set(_eval_leaf_query(positions, form.pos))
        ends = _sentence_ends_by_payload(con, survivors)
        scoped = {p: positions[p] for p in survivors}
        anchors = _eval_sentence_leaf(scoped, ends, form.sentence)
        for neg_query in form.neg:
            anchors = {
                p: a
                for p, a in anchors.items()
                if p not in _eval_leaf_query({p: positions[p]}, neg_query)
            }
        counts: dict[str, int] = {}
        local_anchors: dict[str, list[int]] = {}
        for neg_query in form.local_neg:
            for payload in anchors:
                local_anchors.setdefault(payload, []).extend(
                    anchor
                    for leg in neg_query.legs
                    for anchor in _leg_anchor_positions(leg, positions[payload])
                )
        for payload, payload_anchors in anchors.items():
            blockers = local_anchors.get(payload, [])
            remaining = [
                anchor
                for anchor in payload_anchors
                if all(
                    abs(anchor - blocker) > form.local_neg_win for blocker in blockers
                )
            ]
            if len(remaining) >= form.min_hits:
                counts[payload] = len(remaining)
    finally:
        con.close()
    return _leaf_result(documents, counts, coverage, limit)


def search_index(
    index_root: Path | str,
    query: str,
    *,
    mode: str = "bm25",
    scope: SearchScope | None = None,
    limit: int = 50,
) -> SearchResult:
    """Search the stored index; absence of the index is reported, not hidden."""
    if mode not in _MODES:
        raise ValueError(f"unknown search mode: {mode!r}")
    effective_scope = scope if scope is not None else SearchScope()
    store = TextIndexStore(index_root)
    if not store.exists():
        targets = tuple(
            TargetVerdict(target, False)
            for target in (
                *effective_scope.accessions,
                *(str(c) for c in effective_scope.ciks),
            )
        )
        return SearchResult(
            query=query,
            mode=mode,
            hits=(),
            coverage=Coverage(
                index_present=False,
                source_snapshot_id=None,
                built_at=None,
                accessions_searched=0,
                documents_searched=0,
                chunks_searched=0,
                targets=targets,
            ),
            not_in_corpus=tuple(t.target for t in targets),
        )
    con = store.connect()
    try:
        coverage = _coverage(con, store, effective_scope)
        if mode == "bm25":
            hits = _bm25_hits(con, query, effective_scope, limit)
        else:
            hits = _scan_hits(con, query, mode, effective_scope, limit)
    finally:
        con.close()
    not_in_corpus = tuple(t.target for t in coverage.targets if not t.covered)
    return SearchResult(
        query=query,
        mode=mode,
        hits=tuple(hits),
        coverage=coverage,
        not_in_corpus=not_in_corpus,
    )


__all__ = [
    "LeafStoreRequiredError",
    "evaluate_sentence_form",
    "search_index",
    "search_leaves",
]

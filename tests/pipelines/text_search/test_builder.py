"""Tests for the out-of-core text index build."""

from __future__ import annotations

from edgar_sec.infra.storage.text_index import TextIndexStore
from edgar_sec.pipelines.text_search.builder import build_index
from edgar_sec.pipelines.text_search.options import BuildOptions

from .support import make_cache_db

_DOCS = [
    (
        "0000000001-26-000001",
        1,
        "10-K",
        "filing.txt",
        "Revenue grew strongly.\nLiquidity remains adequate.\n" * 3,
    ),
    (
        "0000000002-26-000001",
        2,
        "10-Q",
        "quarter.txt",
        "Goodwill impairment was recorded.\nRevenue was flat.\n",
    ),
]


def _options(tmp_path):  # noqa: ANN001, ANN202
    artifacts = tmp_path / "artifacts"
    cache_db = make_cache_db(artifacts / "cache" / "documents.sqlite", _DOCS)
    return BuildOptions(artifacts_root=artifacts, cache_db=cache_db)


def test_build_covers_cache_payloads(tmp_path) -> None:  # noqa: ANN001
    options = _options(tmp_path)
    result = build_index(options)
    assert result.payload_count == 2
    assert result.new_payload_count == 2
    assert result.reused_payload_count == 0
    assert result.document_count == 2
    assert result.accession_count == 2
    assert result.chunk_count >= 2
    assert result.posting_count > 0
    store = TextIndexStore(options.resolved_index_root())
    assert store.exists()
    stats = store.corpus_stats()
    assert stats is not None
    assert stats["payload_count"] == 2
    assert stats["chunk_count"] == result.chunk_count


def test_rebuild_over_unchanged_corpus_indexes_zero_new(tmp_path) -> None:  # noqa: ANN001
    options = _options(tmp_path)
    first = build_index(options)
    second = build_index(options)
    assert second.new_payload_count == 0
    assert second.reused_payload_count == 2
    assert second.chunk_count == first.chunk_count
    assert second.posting_count == first.posting_count


def test_build_with_no_corpus_writes_empty_index(tmp_path) -> None:  # noqa: ANN001
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    options = BuildOptions(
        artifacts_root=artifacts, cache_db=artifacts / "cache" / "documents.sqlite"
    )
    result = build_index(options)
    assert result.payload_count == 0
    assert result.chunk_count == 0
    assert TextIndexStore(options.resolved_index_root()).exists()


def test_build_emits_sentence_ends_and_positions(tmp_path) -> None:  # noqa: ANN001
    options = _options(tmp_path)
    build_index(options)
    store = TextIndexStore(options.resolved_index_root())
    assert store.has_sentence_ends()
    assert store.has_positions()
    con = store.connect()
    try:
        ends_rows = con.execute(
            "SELECT payload_sha256, ends, token_count FROM sentence_ends"
        ).fetchall()
        assert len(ends_rows) == 2
        for _sha, ends, token_count in ends_rows:
            assert ends[-1] == token_count
        swap = con.execute(
            "SELECT positions FROM positions WHERE term = 'revenue' "
            "ORDER BY payload_sha256 LIMIT 1"
        ).fetchone()
        assert swap is not None and list(swap[0]) == [0, 6, 12]
    finally:
        con.close()
    stats = store.corpus_stats()
    assert stats is not None
    assert stats["sentence_ends_count"] == 2
    assert stats["position_count"] > 0


def test_rebuild_reuses_sentence_ends_and_positions(tmp_path) -> None:  # noqa: ANN001
    options = _options(tmp_path)
    build_index(options)
    store = TextIndexStore(options.resolved_index_root())
    con = store.connect()
    try:
        before = con.execute("SELECT count(*) FROM positions").fetchone()[0]
    finally:
        con.close()
    second = build_index(options)
    assert second.new_payload_count == 0
    con = store.connect()
    try:
        after = con.execute("SELECT count(*) FROM positions").fetchone()[0]
        ends = con.execute("SELECT count(*) FROM sentence_ends").fetchone()[0]
    finally:
        con.close()
    assert after == before
    assert ends == 2

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from edgar_sec.infra.storage.sqlite import (
    connect_readonly,
    open_readonly,
    user_tables,
)


def _build(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path))
    try:
        con.execute(
            "CREATE TABLE payloads (id INTEGER PRIMARY KEY AUTOINCREMENT, body BLOB)"
        )
        con.execute("CREATE TABLE audits (doc_id TEXT)")
        con.execute("INSERT INTO payloads (body) VALUES (?)", (b"x",))
        con.commit()
    finally:
        con.close()
    return path


def test_user_tables_lists_user_tables_in_name_order(tmp_path: Path) -> None:
    database = _build(tmp_path / "store.db")
    assert user_tables(database) == ["audits", "payloads"]


def test_open_readonly_reads_and_refuses_writes(tmp_path: Path) -> None:
    database = _build(tmp_path / "store.db")
    with open_readonly(database) as con:
        assert con.execute("SELECT COUNT(*) FROM payloads").fetchone()[0] == 1
        with pytest.raises(sqlite3.OperationalError):
            con.execute("INSERT INTO payloads (body) VALUES (?)", (b"y",))


def test_connect_readonly_survives_a_question_mark_in_the_path(
    tmp_path: Path,
) -> None:
    """The quoted URI form reads paths the raw f-string form cannot address."""
    database = _build(tmp_path / "what?.db")
    con = connect_readonly(database)
    try:
        assert con.execute("SELECT COUNT(*) FROM audits").fetchone()[0] == 0
    finally:
        con.close()

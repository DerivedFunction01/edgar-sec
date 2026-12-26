"""Native SQLite access shared by every consumer: read-only opens and the
user-table listing live here, so no consumer builds its own read-only URI
or sqlite_master query."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

__all__ = ["connect_readonly", "open_readonly", "user_tables"]


def connect_readonly(path: str | Path) -> sqlite3.Connection:
    """Open the SQLite database at ``path`` read-only, URI correctly quoted."""
    uri = f"file:{quote(str(Path(path).resolve()), safe='/')}?mode=ro"
    return sqlite3.connect(uri, uri=True)


@contextmanager
def open_readonly(path: str | Path) -> Iterator[sqlite3.Connection]:
    """Yield a read-only connection to ``path`` and close it on exit."""
    con = connect_readonly(path)
    try:
        yield con
    finally:
        con.close()


def user_tables(path: str | Path) -> list[str]:
    """User table names in the database at ``path``, in name order."""
    with open_readonly(path) as con:
        rows = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    return [str(row[0]) for row in rows]

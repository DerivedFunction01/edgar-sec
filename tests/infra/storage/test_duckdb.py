from __future__ import annotations

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from edgar_sec.infra.storage.duckdb import (
    STORAGE_COMPATIBILITY_VERSION,
    SqliteScannerUnavailable,
    arrow_reader,
    arrow_table,
    connect,
    copy_query_to_parquet,
    ensure_sqlite_scanner,
    find_duplicate_keys,
    find_null_keys,
    sql_identifier,
    sql_literal,
    sql_path_list,
    sql_quoted_identifier,
    sqlite_scan_expression,
    sqlite_scanner_installed,
)
from edgar_sec.infra.storage.parquet import (
    write_parquet_table,
)

SCHEMA = pa.schema([("cik", pa.string()), ("val", pa.int64())])


def _write(path: Path, ciks: list[str], values: list[int]) -> str:
    table = pa.Table.from_arrays([pa.array(ciks), pa.array(values)], schema=SCHEMA)
    write_parquet_table(table, path)
    return str(path)


def test_sql_literal_escapes_embedded_quotes() -> None:
    assert sql_literal("a'b") == "'a''b'"
    assert sql_literal("plain") == "'plain'"


def test_sql_literal_cannot_be_escaped_out_of() -> None:
    """A hostile path must not be able to close the literal and append SQL."""
    hostile = "x.parquet' ; DROP TABLE source; --"
    literal = sql_literal(hostile)
    assert literal.count("'") % 2 == 0
    assert literal.endswith("'")
    assert literal.startswith("'")


def test_sql_identifier_accepts_bare_and_dotted_names() -> None:
    assert sql_identifier("source") == "source"
    assert sql_identifier("alias.column") == "alias.column"


def test_sql_identifier_rejects_unsafe_names() -> None:
    for name in ("source; DROP TABLE source", "column) OR 1=1 --", "", "a.b-c"):
        with pytest.raises(ValueError, match="unsafe SQL identifier"):
            sql_identifier(name)


def test_sql_quoted_identifier_quotes_each_segment() -> None:
    assert sql_quoted_identifier("order") == '"order"'
    assert sql_quoted_identifier("alias.column") == '"alias"."column"'


def test_sql_quoted_identifier_rejects_unsafe_names() -> None:
    for name in ("source; DROP TABLE source", "column) OR 1=1 --", "", "a.b-c"):
        with pytest.raises(ValueError, match="unsafe SQL identifier"):
            sql_quoted_identifier(name)


def test_sql_path_list_escapes_each_element() -> None:
    listed = sql_path_list(["data/it's.parquet", "data/plain.parquet"])
    assert listed == "['data/it''s.parquet', 'data/plain.parquet']"


def test_duplicate_and_null_key_detection(tmp_path: Path) -> None:
    first = _write(tmp_path / "chunk1.parquet", ["0000000001"], [1])
    second = _write(tmp_path / "chunk2.parquet", ["0000000002"], [2])
    con = connect()
    try:
        assert find_duplicate_keys(con, [first, second], key_column="cik") == []
        assert find_null_keys(con, [first, second], key_column="cik") == 0
    finally:
        con.close()


def test_duplicate_and_null_keys_are_reported(tmp_path: Path) -> None:
    first = _write(tmp_path / "chunk1.parquet", ["0000000001"], [1])
    second = _write(tmp_path / "chunk2.parquet", ["0000000001", "0000000002"], [2, 3])
    con = connect()
    try:
        assert find_duplicate_keys(con, [first, second], key_column="cik") == [
            "0000000001"
        ]
    finally:
        con.close()


def test_every_connection_carries_the_resource_budget() -> None:
    """`duckdb.connect` is reachable from one place, so no connection is unconfigured."""
    import edgar_sec

    package_root = Path(edgar_sec.__file__).parent
    offenders = sorted(
        f"edgar_sec/{p.relative_to(package_root)}"
        for p in package_root.rglob("*.py")
        if "__pycache__" not in p.parts
        and "duckdb.connect(" in p.read_text(encoding="utf-8", errors="ignore")
    )
    assert offenders == ["edgar_sec/infra/storage/duckdb.py"], offenders

    with connect() as con:
        threads = con.execute("SELECT current_setting('threads')").fetchone()[0]
        memory_limit = con.execute("SELECT current_setting('memory_limit')").fetchone()[
            0
        ]
        preserve = con.execute(
            "SELECT current_setting('preserve_insertion_order')"
        ).fetchone()[0]
        temp_dir = con.execute("SELECT current_setting('temp_directory')").fetchone()[0]

    assert int(threads) >= 1
    assert memory_limit, "memory_limit is unset"
    assert bool(preserve) is False, "preserve_insertion_order must be false"
    assert temp_dir, "temp_directory is unset"


def test_connection_threads_derive_from_the_stamped_share() -> None:
    """Two declared connections on a stamped share of eight carry four
    threads each, so the connections together sum to the share."""
    from edgar_sec.foundation.runtime.resources import derive_resources

    profile = derive_resources(
        cli_overrides={"runtime.thread_share": 8, "runtime.connections": 2}
    )
    assert profile.threads == 4
    with connect(profile=profile) as con:
        threads = con.execute("SELECT current_setting('threads')").fetchone()[0]
    assert int(threads) == 4


def test_copy_query_to_parquet_binds_its_parameters(tmp_path: Path) -> None:
    """A quoted path proves the binding is real: interpolation would misparse."""
    source = tmp_path / "it's a source.parquet"
    _write(source, ["0000001985"], [7])
    destination = tmp_path / "out.parquet"

    with connect() as con:
        rows = copy_query_to_parquet(
            con,
            "SELECT cik, val FROM read_parquet(?)",
            destination,
            params=[str(source)],
        )

    assert rows == 1
    assert pq.read_table(destination).column("cik")[0].as_py() == "0000001985"


def test_copy_query_to_parquet_keeps_a_parametrised_query_constant(
    tmp_path: Path,
) -> None:
    """One query constant serves several sources only if the path never enters SQL."""
    first = _write(tmp_path / "a.parquet", ["0000000001"], [1])
    second = _write(tmp_path / "b.parquet", ["0000000002"], [2])
    query = "SELECT cik FROM read_parquet(?) ORDER BY cik"

    written = []
    with connect() as con:
        for index, path in enumerate((first, second)):
            destination = tmp_path / f"out{index}.parquet"
            assert copy_query_to_parquet(con, query, destination, params=[path]) == 1
            written.append(destination)

    assert pq.read_table(written[0]).column("cik")[0].as_py() == "0000000001"
    assert pq.read_table(written[1]).column("cik")[0].as_py() == "0000000002"


def test_connect_persists_to_a_configured_database(tmp_path: Path) -> None:
    database = tmp_path / "progress" / "state.duckdb"
    with connect(database=database) as con:
        con.execute("CREATE TABLE progress(value VARCHAR)")
        con.execute("INSERT INTO progress VALUES ('saved')")
    with connect(database=database) as con:
        assert con.execute("SELECT value FROM progress").fetchone() == ("saved",)


_NOT_NULL_SCHEMA = pa.schema(
    [
        pa.field("cik", pa.string(), nullable=False),
        pa.field("val", pa.int64(), nullable=False),
    ]
)


def test_copy_with_declared_schema_round_trips_nullability(tmp_path: Path) -> None:
    source = tmp_path / "source.parquet"
    table = pa.table({"cik": ["0000000001"], "val": [7]}, schema=_NOT_NULL_SCHEMA)
    pq.write_table(table, source)
    destination = tmp_path / "out.parquet"
    with connect() as con:
        rows = copy_query_to_parquet(
            con,
            "SELECT cik, val FROM read_parquet(?)",
            destination,
            params=[str(source)],
            schema=_NOT_NULL_SCHEMA,
        )
    assert rows == 1
    assert pq.read_schema(destination).equals(_NOT_NULL_SCHEMA, check_metadata=False)


def test_copy_with_declared_schema_streams_past_one_read_batch(
    tmp_path: Path,
) -> None:
    """A row count above the Parquet read-batch size proves the rewrite streams."""
    destination = tmp_path / "big.parquet"
    total = 70_000
    with connect() as con:
        rows = copy_query_to_parquet(
            con,
            f"SELECT printf('%010d', i) AS cik, i AS val FROM range({total}) AS t(i)",
            destination,
            schema=_NOT_NULL_SCHEMA,
        )
    assert rows == total
    assert pq.read_schema(destination).equals(_NOT_NULL_SCHEMA, check_metadata=False)


def test_arrow_table_binds_positional_and_named_params() -> None:
    with connect() as con:
        positional = arrow_table(con, "SELECT ?::VARCHAR AS cik", ["0000000001"])
        named = arrow_table(con, "SELECT $cik AS cik", {"cik": "0000000002"})
    assert positional.column("cik")[0].as_py() == "0000000001"
    assert named.column("cik")[0].as_py() == "0000000002"


def test_arrow_table_casts_to_the_declared_schema() -> None:
    with connect() as con:
        con.register(
            "registered",
            pa.table({"cik": ["0000000001"], "val": [7]}, schema=_NOT_NULL_SCHEMA),
        )
        table = arrow_table(con, "SELECT * FROM registered", schema=_NOT_NULL_SCHEMA)
    assert table.schema.equals(_NOT_NULL_SCHEMA, check_metadata=False)


def test_arrow_reader_batches_and_casts() -> None:
    with connect() as con:
        reader = arrow_reader(
            con,
            "SELECT printf('%010d', i) AS cik, i AS val FROM range(5) AS t(i)",
            batch_size=2,
            schema=_NOT_NULL_SCHEMA,
        )
        batches = list(reader)
    assert [batch.num_rows for batch in batches] == [2, 2, 1]
    assert all(
        batch.schema.equals(_NOT_NULL_SCHEMA, check_metadata=False) for batch in batches
    )


def test_file_database_carries_the_storage_compatibility_version(
    tmp_path: Path,
) -> None:
    with connect(database=tmp_path / "state.duckdb") as con:
        version = con.execute(
            "SELECT current_setting('storage_compatibility_version')"
        ).fetchone()[0]
    assert str(version) == STORAGE_COMPATIBILITY_VERSION


def test_sqlite_scan_expression_escapes_path_and_table() -> None:
    expression = sqlite_scan_expression("/tmp/a'b.db", "pay'loads")
    assert expression == "sqlite_scan('/tmp/a''b.db', 'pay''loads')"


def test_sqlite_scanner_installed_matches_the_extension_table() -> None:
    with connect() as con:
        row = con.execute(
            "SELECT installed FROM duckdb_extensions() "
            "WHERE extension_name = 'sqlite_scanner'"
        ).fetchone()
        expected = row is not None and bool(row[0])
        assert sqlite_scanner_installed(con) == expected


def test_ensure_sqlite_scanner_loads_or_raises_the_shared_error(
    tmp_path: Path,
) -> None:
    """Installed: the scan runs. Absent: the one shared error, never a raw one."""
    import sqlite3

    database = tmp_path / "store.db"
    seed = sqlite3.connect(str(database))
    seed.execute("CREATE TABLE payloads (doc_id TEXT)")
    seed.commit()
    seed.close()
    with connect() as con:
        if sqlite_scanner_installed(con):
            ensure_sqlite_scanner(con)
            rows = con.execute(
                "SELECT name FROM "
                + sqlite_scan_expression(database, "sqlite_master")
                + " WHERE type = 'table'"
            ).fetchall()
            assert [str(row[0]) for row in rows] == ["payloads"]
        else:
            with pytest.raises(SqliteScannerUnavailable):
                ensure_sqlite_scanner(con)
            with pytest.raises(SqliteScannerUnavailable):
                connect(sqlite=True)

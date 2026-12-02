"""Tests for structural index-page parsing."""

import ast
import typing

import pytest

from edgar_sec.domain.identity import AccessionNumber
from edgar_sec.domain.document_inventory.models import (
    IndexPageInput,
    IndexParseFailure,
    IndexParseOutcome,
    ParsedIndexPage,
    ParserDiagnostic,
    UnrecognizedIndexPage,
)
from edgar_sec.engine.index_pages.parser import (
    PARSER_FINGERPRINT,
    parse_html_index,
)
from tests.support.fixtures import fixture_path

ACCESSION = AccessionNumber("0000123456-26-000016")
INDEX_URL = (
    "https://www.sec.gov/Archives/edgar/data/123456/000012345626000016/"
    "0000123456-26-000016-index.html"
)


def _parse(source: bytes) -> IndexParseOutcome:
    return parse_html_index(IndexPageInput(ACCESSION, INDEX_URL, source))


def test_standard_index_page_extracts_tables_and_bundle() -> None:
    page = _parse(fixture_path("document_inventory_index_page.html").read_bytes())

    assert isinstance(page, ParsedIndexPage)
    assert page.page_sha256
    assert [
        (row.table_kind, row.row_ordinal, row.sequence) for row in page.entries
    ] == [
        ("document_format", 0, 1),
        ("document_format", 1, 2),
        ("data_file", 0, 3),
    ]
    primary = page.entries[0]
    assert primary.filename == "report.htm"
    assert primary.document_label == "report.htm iXBRL"
    assert primary.href == (
        "/ix?doc=/Archives/edgar/data/123456/000012345626000016/report.htm"
    )
    assert primary.archive_url == (
        "https://www.sec.gov/Archives/edgar/data/123456/000012345626000016/report.htm"
    )
    assert page.bundle_url == (
        "https://www.sec.gov/Archives/edgar/data/123456/"
        "000012345626000016/0000123456-26-000016.txt"
    )
    assert page.bundle_size == 24_877_468
    assert page.xbrl_candidate_url is None
    assert page.diagnostics.items == ()


def test_unlinked_child_row_is_preserved() -> None:
    source = b"""<table summary='Document Format Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td>1</td><td>EX-99</td><td>not linked</td><td>EX-99</td><td>12</td></tr>
    </table>"""

    page = _parse(source)

    assert isinstance(page, ParsedIndexPage)
    assert len(page.entries) == 1
    assert page.entries[0].filename is None
    assert page.entries[0].href is None
    assert page.entries[0].archive_url is None


def test_premodern_directory_href_page_inventories_no_documents() -> None:
    page = _parse(
        fixture_path("index_pages/premodern_directory_href_index.html").read_bytes()
    )

    assert isinstance(page, ParsedIndexPage)
    assert len(page.entries) == 2
    for entry in page.entries:
        assert entry.filename is None
        assert entry.archive_url is None
        assert entry.href == "/Archives/edgar/data/123456/"
    assert [entry.sequence for entry in page.entries] == [1, 2]
    assert [entry.document_type for entry in page.entries] == ["10-K405", "EX-21"]
    assert page.bundle_url == (
        "https://www.sec.gov/Archives/edgar/data/123456/"
        "000012345626000016/0000123456-26-000016.txt"
    )
    assert page.bundle_size == 600713
    assert [item.code for item in page.diagnostics.items] == [
        "unsafe_href",
        "unsafe_href",
    ]


def test_non_accession_link_is_preserved_but_not_promoted() -> None:
    source = b"""<table summary='Data Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td>1</td><td>Data</td><td><a href='https://example.test/file.xml'>file.xml</a></td><td>XML</td><td>10</td></tr>
    </table>"""

    page = _parse(source)

    assert isinstance(page, ParsedIndexPage)
    assert page.entries[0].href == "https://example.test/file.xml"
    assert page.entries[0].archive_url is None
    assert [item.code for item in page.diagnostics.items] == ["unsafe_href"]


def test_empty_and_other_accession_hrefs_are_not_promoted() -> None:
    source = b"""<table summary='Data Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td>1</td><td>Blank</td><td><a href=''>blank</a></td><td>XML</td><td>10</td></tr>
    <tr><td>2</td><td>Other accession</td><td><a href='/Archives/edgar/data/123456/000012345626000099/other.xml'>other.xml</a></td><td>XML</td><td>10</td></tr>
    </table>"""

    page = _parse(source)

    assert isinstance(page, ParsedIndexPage)
    assert [entry.archive_url for entry in page.entries] == [None, None]
    assert [item.code for item in page.diagnostics.items] == [
        "unsafe_href",
        "unsafe_href",
    ]


def test_archive_href_may_use_a_cik_different_from_the_index() -> None:
    accession = AccessionNumber("0000902664-25-004119")
    source_url = (
        "https://www.sec.gov/Archives/edgar/data/1337634/"
        "000090266425004119/0000902664-25-004119-index.html"
    )
    source = b"""<table summary='Data Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td>1</td><td>Ownership</td><td><a href='/Archives/edgar/data/1307496/000090266425004119/ownership.xml'>ownership.xml</a></td><td>4</td><td>10436</td></tr>
    </table>"""

    page = parse_html_index(IndexPageInput(accession, source_url, source))

    assert isinstance(page, ParsedIndexPage)
    assert page.entries[0].archive_url == (
        "https://www.sec.gov/Archives/edgar/data/1307496/"
        "000090266425004119/ownership.xml"
    )
    assert page.diagnostics.items == ()


def test_archive_href_policy_rejects_traversal_and_empty_delimiters() -> None:
    hrefs = [
        "/Archives/edgar/data/123456/000012345626000016/../report.htm",
        "/ix?doc=/Archives/edgar/data/123456/000012345626000016/../report.htm",
        "https://attacker.example/ix?doc=/Archives/edgar/data/123456/"
        "000012345626000016/report.htm",
    ]
    source = (
        """<table summary='Data Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    """
        + "".join(
            f"<tr><td>{index}</td><td>File</td><td><a href='{href}'>report.htm</a></td>"
            "<td>XML</td><td>10</td></tr>"
            for index, href in enumerate(hrefs, start=1)
        )
        + "</table>"
    )

    page = _parse(source.encode())

    assert isinstance(page, ParsedIndexPage)
    assert [entry.archive_url for entry in page.entries] == [None] * len(hrefs)
    assert sum(item.code == "unsafe_href" for item in page.diagnostics.items) == len(
        hrefs
    )


def test_bundle_row_is_not_a_child_entry_and_needs_no_sequence() -> None:
    source = b"""<table summary='Document Format Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td></td><td>Complete submission text file</td><td><a href='/Archives/edgar/data/123456/000012345626000016/0000123456-26-000016.txt'>0000123456-26-000016.txt</a></td><td></td><td>100</td></tr>
    </table>"""

    page = _parse(source)

    assert isinstance(page, ParsedIndexPage)
    assert page.entries == ()
    assert page.bundle_size == 100
    assert page.diagnostics.items == ()


@pytest.mark.parametrize(
    "bundle_href",
    [
        "/Archives/edgar/data/7084/0000007084-96-000014.txt",
        "/Archives/edgar/data/7084/000000708496000014/0000007084-96-000014.txt",
    ],
)
def test_historical_bundle_aliases_emit_canonical_bundle_url(
    bundle_href: str,
) -> None:
    accession = AccessionNumber("0000007084-96-000014")
    source_url = (
        "https://www.sec.gov/Archives/edgar/data/7084/000000708496000014/"
        "0000007084-96-000014-index.html"
    )
    source = f"""<table summary='Document Format Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td>1</td><td>1996 DEFINITIVE PROXY</td><td><a href='/Archives/edgar/data/7084/'></a></td><td>DEF 14A</td><td>128521</td></tr>
    <tr><td></td><td>Complete submission text file</td><td><a href='{bundle_href}'>0000007084-96-000014.txt</a></td><td></td><td>129826</td></tr>
    </table>"""

    page = parse_html_index(IndexPageInput(accession, source_url, source.encode()))

    assert isinstance(page, ParsedIndexPage)
    assert len(page.entries) == 1
    assert page.entries[0].sequence == 1
    assert page.entries[0].document_type == "DEF 14A"
    assert page.entries[0].description == "1996 DEFINITIVE PROXY"
    assert page.entries[0].document_label is None
    assert page.entries[0].filename is None
    assert page.entries[0].href == "/Archives/edgar/data/7084/"
    assert page.entries[0].archive_url is None
    assert page.entries[0].byte_size == 128521
    assert page.bundle_url == (
        "https://www.sec.gov/Archives/edgar/data/7084/"
        "000000708496000014/0000007084-96-000014.txt"
    )
    assert page.bundle_size == 129826
    assert [item.code for item in page.diagnostics.items] == ["unsafe_href"]
    assert page.diagnostics.items[0].row_key == ("document_format", 0)


@pytest.mark.parametrize(
    ("label", "href"),
    [
        (
            "0000123456-26-000099.txt",
            "/Archives/edgar/data/123456/0000123456-26-000016.txt",
        ),
        (
            "0000123456-26-000016.txt",
            "/Archives/edgar/data/999999/0000123456-26-000099.txt",
        ),
        (
            "0000123456-26-000016.txt",
            "/Archives/edgar/data/123456/../0000123456-26-000016.txt",
        ),
        (
            "0000123456-26-000016.txt",
            "https://attacker.example/Archives/edgar/data/123456/0000123456-26-000016.txt",
        ),
        (
            "0000123456-26-000016.txt",
            "/Archives/edgar/data/123456/0000123456-26-000016.txt?download=1",
        ),
    ],
)
def test_root_level_bundle_requires_exact_identity_and_safe_href(
    label: str, href: str
) -> None:
    source = f"""<table summary='Document Format Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td></td><td>Complete submission text file</td><td><a href='{href}'>{label}</a></td><td></td><td>100</td></tr>
    </table>"""

    page = _parse(source.encode())

    assert isinstance(page, ParsedIndexPage)
    assert page.bundle_url is None
    assert page.bundle_size == 100
    assert [item.code for item in page.diagnostics.items] == ["unsafe_href"]


def test_root_level_bundle_alias_uses_its_archive_cik() -> None:
    accession = AccessionNumber("0000123456-26-000016")
    source_url = (
        "https://www.sec.gov/Archives/edgar/data/123456/000012345626000016/"
        "0000123456-26-000016-index.html"
    )
    source = b"""<table summary='Document Format Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td></td><td>Complete submission text file</td><td><a href='/Archives/edgar/data/999999/0000123456-26-000016.txt'>0000123456-26-000016.txt</a></td><td></td><td>100</td></tr>
    </table>"""

    page = parse_html_index(IndexPageInput(accession, source_url, source))

    assert isinstance(page, ParsedIndexPage)
    assert page.bundle_url == (
        "https://www.sec.gov/Archives/edgar/data/999999/"
        "000012345626000016/0000123456-26-000016.txt"
    )
    assert page.diagnostics.items == ()


def test_tables_use_header_labels_instead_of_column_positions() -> None:
    source = b"""<table summary='Data Files'>
    <tr><th>Type</th><th>Document</th><th>Size</th><th>Seq</th><th>Description</th></tr>
    <tr><td>EX-99</td><td><a href='/Archives/edgar/data/123456/000012345626000016/a.xml'>a.xml</a></td><td>1,234</td><td>4</td><td>Data</td></tr>
    </table>"""

    page = _parse(source)

    assert isinstance(page, ParsedIndexPage)
    assert page.entries[0].sequence == 4
    assert page.entries[0].byte_size == 1234
    assert page.entries[0].document_type == "EX-99"
    assert page.entries[0].description == "Data"


def test_duplicate_sequence_and_filename_are_retained_and_diagnosed() -> None:
    source = b"""<table summary='Document Format Files'>
    <tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
    <tr><td>2</td><td>One</td><td><a href='/Archives/edgar/data/123456/000012345626000016/a.htm'>a.htm</a></td><td>EX-1</td><td>10</td></tr>
    <tr><td>2</td><td>Two</td><td><a href='/Archives/edgar/data/123456/000012345626000016/a.htm'>a.htm</a></td><td>EX-2</td><td>20</td></tr>
    <tr><td>1</td><td>Three</td><td><a href='/Archives/edgar/data/123456/000012345626000016/b.htm'>b.htm</a></td><td>EX-3</td><td>30</td></tr>
    </table>"""

    page = _parse(source)

    assert isinstance(page, ParsedIndexPage)
    assert len(page.entries) == 3
    codes = [item.code for item in page.diagnostics.items]
    assert "duplicate_sequence" in codes
    assert "duplicate_filename" in codes
    assert "out_of_order_sequence" in codes


def test_unknown_page_and_unsupported_encoding_are_typed() -> None:
    unrecognized = _parse(b"<html><body>no filing tables</body></html>")
    unsupported = _parse(b"<html>\xff</html>")

    assert isinstance(unrecognized, UnrecognizedIndexPage)
    assert isinstance(unsupported, IndexParseFailure)
    assert unsupported.diagnostic.code == "unsupported_encoding"


def test_diagnostics_are_bounded() -> None:
    rows = b"".join(b"<tr><td>x</td></tr>" for _ in range(40))
    source = (
        b"<table summary='Data Files'><tr><th>Seq</th><th>Description</th>"
        b"<th>Document</th><th>Type</th><th>Size</th></tr>" + rows + b"</table>"
    )

    page = _parse(source)

    assert isinstance(page, ParsedIndexPage)
    assert len(page.diagnostics.items) == 32
    assert page.diagnostics.suppressed_count > 0


def test_diagnostic_codes_and_union_remain_explicit() -> None:
    hints = typing.get_type_hints(ParserDiagnostic)
    codes = typing.get_args(hints["code"])
    assert set(codes) == {
        "unknown_table",
        "missing_column",
        "missing_sequence",
        "invalid_sequence",
        "duplicate_sequence",
        "out_of_order_sequence",
        "duplicate_filename",
        "invalid_size",
        "unsafe_href",
        "malformed_html",
        "malformed_json",
        "malformed_xml",
        "malformed_package",
        "unsupported_encoding",
    }
    assert set(typing.get_args(IndexParseOutcome)) == {
        ParsedIndexPage,
        UnrecognizedIndexPage,
        IndexParseFailure,
    }
    assert PARSER_FINGERPRINT == "index-page-v4"


def test_parser_imports_only_lower_layers_and_pipeline_siblings() -> None:
    import edgar_sec.engine.index_pages.parser as module

    tree = ast.parse(module.__loader__.get_source(module.__name__))
    allowed = ("edgar_sec.domain", "edgar_sec.engine", "edgar_sec.foundation")
    imports = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        and node.module
        and node.module.startswith("edgar_sec.")
    }
    assert all(
        any(path == root or path.startswith(root + ".") for root in allowed)
        for path in imports
    )

"""Tests for earnings extraction over inline exhibit payloads."""

from edgar_sec.engine.forms.earnings.extraction import (
    ExhibitPayload,
    extract_earnings_payloads,
)
from edgar_sec.engine.forms.earnings.selection import select_exhibit_candidates


def test_no_ex99_exhibit_is_honest_absence() -> None:
    """A filing with no EX-99 filename carries the absence reason."""
    candidates = select_exhibit_candidates((("primary.htm", "8-K"),))
    result = extract_earnings_payloads(
        accession="0000000000-00-000001", form="8-K", payloads=()
    )
    assert candidates == ()
    assert result.exhibit is None
    assert result.absence_reason == "no_ex99_exhibit"


def test_image_only_exhibit_is_refused_not_ocred() -> None:
    """An image-only candidate set is inventoried and refused."""
    candidates = select_exhibit_candidates((("ex99-1img001.jpg", "GRAPHIC"),))
    payloads = tuple(ExhibitPayload(candidate=c, raw=None) for c in candidates)
    result = extract_earnings_payloads(
        accession="0000000000-00-000001", form="8-K", payloads=payloads
    )
    assert result.tables == ()
    assert result.image_exhibits == ("ex99-1img001.jpg",)
    assert [s.kind for s in result.review_signals] == ["image_exhibit_refused"]


def test_numbered_candidate_declaring_foreign_exhibit_is_flagged() -> None:
    """An EX-99.2 candidate whose body declares another exhibit is flagged."""
    candidates = select_exhibit_candidates((("ex99-2.htm", "EX-99.2"),))
    body = b"<html><body><p>EXHIBIT 10.1</p><p>Material contract.</p></body></html>"
    payloads = tuple(ExhibitPayload(candidate=c, raw=body) for c in candidates)
    result = extract_earnings_payloads(
        accession="0000000000-00-000001", form="8-K", payloads=payloads
    )
    assert [s.kind for s in result.review_signals] == ["possible_role_mismatch"]


def test_numbered_candidate_declaring_itself_is_not_flagged() -> None:
    """An EX-99.2 candidate whose body declares 99.2 raises no role mismatch."""
    candidates = select_exhibit_candidates((("ex99-2.htm", "EX-99.2"),))
    body = (
        b"<html><body><p>EXHIBIT 99.2</p><p>FOR IMMEDIATE RELEASE</p>"
        b"<p>Company announced results today.</p></body></html>"
    )
    payloads = tuple(ExhibitPayload(candidate=c, raw=body) for c in candidates)
    result = extract_earnings_payloads(
        accession="0000000000-00-000001", form="8-K", payloads=payloads
    )
    assert [s.kind for s in result.review_signals] == ["no_statement_tables"]


def test_unacquired_payload_is_a_review_signal() -> None:
    """A selected exhibit whose payload is missing is accounted, not dropped."""
    candidates = select_exhibit_candidates((("ex99-1.htm", "EX-99.1"),))
    payloads = tuple(ExhibitPayload(candidate=c, raw=None) for c in candidates)
    result = extract_earnings_payloads(
        accession="0000000000-00-000001", form="8-K", payloads=payloads
    )
    assert [s.kind for s in result.review_signals] == ["payload_not_acquired"]


def test_curly_apostrophe_balance_sheet_specimen_earns_its_role() -> None:
    """A balance sheet whose equity label carries U+2019 still earns the role."""
    html = (
        "<html><body><table>"
        "<tr><td>Total assets</td><td>100</td></tr>"
        "<tr><td>Total liabilities</td><td>40</td></tr>"
        "<tr><td>Total stockholders\u2019 equity</td><td>60</td></tr>"
        "</table></body></html>"
    ).encode()
    candidates = select_exhibit_candidates((("ex99-1.htm", "EX-99.1"),))
    payloads = tuple(ExhibitPayload(candidate=c, raw=html) for c in candidates)
    result = extract_earnings_payloads(
        accession="0000000000-00-000001", form="8-K", payloads=payloads
    )
    assert any("balance_sheet" in table.roles for table in result.tables)

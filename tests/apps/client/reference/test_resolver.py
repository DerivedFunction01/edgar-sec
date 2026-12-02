"""Tests for entity-profile resolution and submissions enrichment."""

from __future__ import annotations

from edgar_sec.apps.client.reference.resolver import resolve_entity_profile
from edgar_sec.domain.sec_urls import submissions_url
from tests.support.http import FakeSession, build_test_http


def _submissions_payload() -> dict:
    return {
        "cik": "0000320193",
        "name": "Apple Inc.",
        "tickers": ["AAPL"],
        "exchanges": ["Nasdaq"],
        "sic": "3571",
        "sicDescription": "Electronic Computers",
        "stateOfIncorporation": "CA",
        "fiscalYearEnd": "0924",
        "addresses": {
            "mailing": {
                "street1": "One Apple Park Way",
                "city": "Cupertino",
                "stateOrCountry": "CA",
                "zipCode": "95014",
            },
            "business": {},
        },
    }


def test_submissions_data_populates_a_synthetic_catalog_profile(tmp_path) -> None:
    session = FakeSession()
    session.register(submissions_url(320193), _submissions_payload())
    client = build_test_http(session)

    profile = resolve_entity_profile(320193, tmp_path, sec_client=client)

    assert session.calls == [submissions_url(320193)]
    assert profile.name == "Apple Inc."
    assert [listing.ticker for listing in profile.listings] == ["AAPL"]
    assert profile.listings[0].exchange == "Nasdaq"
    assert profile.sic_code == "3571"
    assert profile.sic_description == "Electronic Computers"
    assert profile.state_of_incorporation == "CA"
    assert profile.fiscal_year_end == "0924"
    assert profile.mailing_address is not None
    assert profile.mailing_address.city == "Cupertino"


def test_ticker_resolution_enriches_the_resolved_cik(tmp_path, monkeypatch) -> None:
    session = FakeSession()
    session.register(submissions_url(320193), _submissions_payload())
    client = build_test_http(session)
    monkeypatch.setattr(
        "edgar_sec.apps.client.reference.resolver._resolve_ticker_to_cik",
        lambda ticker, pattern, root: 320193,
    )

    profile = resolve_entity_profile("AAPL", tmp_path, sec_client=client)

    assert profile.name == "Apple Inc."
    assert [listing.ticker for listing in profile.listings] == ["AAPL"]


def test_unreachable_submissions_leaves_the_synthetic_profile(tmp_path) -> None:
    session = FakeSession()
    client = build_test_http(session)

    profile = resolve_entity_profile(320193, tmp_path, sec_client=client)

    assert profile.name == "CIK 0000320193"
    assert profile.listings == ()

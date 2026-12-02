"""Entity metadata resolution and cohort warming for client applications."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from edgar_sec.domain.identity import Cik
from edgar_sec.domain.sec_urls import submissions_url
from edgar_sec.domain.submissions.models import Address, EntityProfile, Listing
from edgar_sec.infra.storage.duckdb import connect
from edgar_sec.pipelines.filing_catalog.paths import (
    SNAPSHOT_FILE,
    resolve_filing_catalog_paths,
)


def resolve_entity_profile(
    identifier: str | int | Cik,
    artifacts_root: Path | None = None,
    *,
    sec_client: Any | None = None,
) -> EntityProfile:
    """Resolve an entity profile by CIK or ticker, warming cohorts if needed.

    A synthetic or core-field-missing catalog profile is enriched from
    the SEC submissions document fetched through the client's cache.
    """
    catalog_paths = resolve_filing_catalog_paths(artifacts_root)
    profile_pattern = str(catalog_paths.snapshots_root / "**" / SNAPSHOT_FILE)

    norm_str = str(identifier).strip()
    is_cik_numeric = isinstance(identifier, (int, Cik)) or (
        isinstance(identifier, str) and norm_str.isdigit()
    )

    if not is_cik_numeric:
        cik_val = _resolve_ticker_to_cik(
            norm_str.upper(), profile_pattern, artifacts_root
        )
        if cik_val is not None:
            norm_str = str(cik_val)
            is_cik_numeric = True

    if is_cik_numeric:
        cik_int = int(norm_str)
        profile = _query_profile_by_cik(cik_int, profile_pattern)
        return _enrich_profile(profile, artifacts_root, sec_client)

    return EntityProfile(cik=Cik.from_raw(1), name=norm_str)


def _synthetic_name(cik_int: int) -> str:
    return f"CIK {cik_int:010d}"


def _profile_needs_enrichment(profile: EntityProfile) -> bool:
    cik_int = int(getattr(profile.cik, "value", profile.cik))
    return (
        not profile.name
        or profile.name == _synthetic_name(cik_int)
        or not profile.listings
        or not profile.sic_code
        or not profile.state_of_incorporation
        or not profile.fiscal_year_end
    )


def _fetch_submissions(
    cik_int: int,
    artifacts_root: Path | None,
    sec_client: Any | None,
) -> dict[str, Any] | None:
    """The CIK's submissions document through the response-cached SEC client."""
    client = sec_client
    if client is None:
        try:
            from edgar_sec.foundation.runtime.paths import resolve_paths
            from edgar_sec.infra.sec_http.client import SecHttpClient

            root = (
                artifacts_root
                if artifacts_root is not None
                else resolve_paths().artifacts_root
            )
            client = SecHttpClient(cache_dir=root / "cache")
        except Exception:
            return None
    try:
        payload = client.get_json(submissions_url(cik_int))
    except Exception:
        return None
    return payload if isinstance(payload, dict) else None


def _payload_address(raw: Any) -> Address | None:
    if not isinstance(raw, dict) or not raw:
        return None
    return Address(
        street1=raw.get("street1"),
        street2=raw.get("street2"),
        city=raw.get("city"),
        state_or_country=raw.get("stateOrCountry"),
        zip_code=raw.get("zipCode"),
    )


def _enrich_profile(
    profile: EntityProfile,
    artifacts_root: Path | None,
    sec_client: Any | None,
) -> EntityProfile:
    """Fill a synthetic or partial catalog profile from submissions data."""
    if not _profile_needs_enrichment(profile):
        return profile
    cik_int = int(getattr(profile.cik, "value", profile.cik))
    payload = _fetch_submissions(cik_int, artifacts_root, sec_client)
    if payload is None:
        return profile

    updates: dict[str, Any] = {}
    if not profile.name or profile.name == _synthetic_name(cik_int):
        if payload.get("name"):
            updates["name"] = str(payload["name"])
    if not profile.listings:
        tickers = payload.get("tickers") or ()
        exchanges = payload.get("exchanges") or ()
        listings = tuple(
            Listing(
                ticker=str(ticker),
                exchange=str(exchanges[index]) if index < len(exchanges) else "",
            )
            for index, ticker in enumerate(tickers)
            if ticker
        )
        if listings:
            updates["listings"] = listings
    if not profile.sic_code and payload.get("sic") not in (None, ""):
        updates["sic_code"] = str(payload["sic"])
    if not profile.sic_description and payload.get("sicDescription"):
        updates["sic_description"] = str(payload["sicDescription"])
    if not profile.state_of_incorporation and payload.get("stateOfIncorporation"):
        updates["state_of_incorporation"] = str(payload["stateOfIncorporation"])
    if not profile.fiscal_year_end and payload.get("fiscalYearEnd"):
        updates["fiscal_year_end"] = str(payload["fiscalYearEnd"])
    addresses = payload.get("addresses")
    if isinstance(addresses, dict):
        if profile.mailing_address is None:
            mailing = _payload_address(addresses.get("mailing"))
            if mailing is not None:
                updates["mailing_address"] = mailing
        if profile.business_address is None:
            business = _payload_address(addresses.get("business"))
            if business is not None:
                updates["business_address"] = business
    return replace(profile, **updates) if updates else profile


def _resolve_ticker_to_cik(
    ticker: str,
    profile_pattern: str,
    artifacts_root: Path | None,
) -> int | None:
    """Lookup CIK from ticker in catalog company profiles or cohort registry."""
    with connect() as con:
        try:
            row = con.execute(
                "SELECT cik FROM read_parquet(?) "
                "WHERE list_contains(list_transform(listings, lambda x: upper(x.ticker)), ?) "
                "LIMIT 1",
                [profile_pattern, ticker],
            ).fetchone()
            if row:
                return int(row[0])
        except Exception:
            pass

    try:
        from edgar_sec.engine.xbrl.taxonomy.domain import load_domain_taxonomy

        tax = load_domain_taxonomy()
        ind = tax.find_industry(ticker)
        if ind is not None:
            return int(ind.cik)
    except Exception:
        pass

    return _warm_and_resolve_cohort_ticker(ticker, artifacts_root)


def _warm_and_resolve_cohort_ticker(
    ticker: str,
    artifacts_root: Path | None,
) -> int | None:
    """Resolve ticker against official tickers cohort, warming if missing."""
    from edgar_sec.foundation.runtime.paths import resolve_paths
    from edgar_sec.infra.storage.cohort.catalog import CohortCatalog
    from edgar_sec.infra.storage.cohort.errors import CohortIdentifierError
    from edgar_sec.infra.storage.cohort.paths import CohortPaths
    from edgar_sec.pipelines.cohort.sources import refresh_official_source

    root = (
        artifacts_root if artifacts_root is not None else resolve_paths().artifacts_root
    )
    paths = CohortPaths(root)
    if artifacts_root is None and not paths.catalog_file.is_file():
        return None
    catalog = CohortCatalog(paths)
    try:
        record = catalog.resolve_cohort_identifier("tickers")
    except CohortIdentifierError:
        try:
            record = refresh_official_source(
                "company_tickers", paths=paths, catalog=catalog
            )
        except Exception:
            return None

    dataset_path = paths.cohort_dataset_file(record.cohort_id)
    if not dataset_path.is_file():
        return None

    with connect() as con:
        row = con.execute(
            "SELECT cik_value FROM read_parquet(?) WHERE upper(raw_name) = ? LIMIT 1",
            [str(dataset_path), ticker],
        ).fetchone()
        return int(row[0]) if row else None


def _query_profile_by_cik(cik_int: int, profile_pattern: str) -> EntityProfile:
    """Query company profile row from parquet snapshot."""
    query = (
        "SELECT cik, identity, classification, addresses, listings, incorporation, reporting "
        "FROM read_parquet(?) "
        "WHERE try_cast(cik AS BIGINT) = ? "
        "LIMIT 1"
    )
    with connect() as con:
        try:
            row = con.execute(query, [profile_pattern, cik_int]).fetchone()
        except Exception:
            row = None

    if not row:
        return EntityProfile(cik=Cik(cik_int), name=f"CIK {cik_int:010d}")

    _, identity, classification, addresses, listings, incorporation, reporting = row
    name = (identity or {}).get("name") or f"CIK {cik_int:010d}"
    sic_code = (classification or {}).get("sic_code")
    sic_desc = (classification or {}).get("sic_description")
    state_inc = (incorporation or {}).get("state")
    fiscal_end = (reporting or {}).get("fiscal_year_end")

    parsed_listings = tuple(
        Listing(ticker=item["ticker"], exchange=item.get("exchange") or "")
        for item in (listings or ())
        if isinstance(item, dict) and "ticker" in item
    )

    mailing = None
    if addresses and addresses.get("mailing"):
        m = addresses["mailing"]
        mailing = Address(
            street1=m.get("street1"),
            city=m.get("city"),
            state_or_country=m.get("state_or_country"),
            zip_code=m.get("zip_code"),
        )

    business = None
    if addresses and addresses.get("business"):
        b = addresses["business"]
        business = Address(
            street1=b.get("street1"),
            city=b.get("city"),
            state_or_country=b.get("state_or_country"),
            zip_code=b.get("zip_code"),
        )

    return EntityProfile(
        cik=Cik(cik_int),
        name=name,
        sic_code=sic_code,
        sic_description=sic_desc,
        state_of_incorporation=state_inc,
        fiscal_year_end=fiscal_end,
        listings=parsed_listings,
        mailing_address=mailing,
        business_address=business,
    )


__all__ = ["resolve_entity_profile"]

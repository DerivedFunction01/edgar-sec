"""Build per-vintage taxonomy archive slices from the official releases.

Each release's core element schema is downloaded into a source cache,
parsed with the repo's schema parser, and written as one parquet slice
per (taxonomy, version); ``ensure_slice`` builds one vintage on demand.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import fcntl
import re
import urllib.request

import pyarrow as pa
import pyarrow.parquet as pq

from edgar_sec.engine.xbrl.parsing.linkbase_parser import parse_schema_declarations
from edgar_sec.engine.xbrl.taxonomy.item_types import is_item_type
from edgar_sec.foundation.runtime.env import get_env

_TARGET_NAMESPACE = re.compile(rb"""targetNamespace=["']([^"']+)["']""")

_FASB = "https://xbrl.fasb.org"
_SEC = "https://xbrl.sec.gov"
_IFRS_DATES = (
    "2014-03-05",
    "2015-03-11",
    "2016-03-31",
    "2017-03-09",
    "2018-03-16",
    "2019-03-27",
    "2020-03-16",
    "2021-03-24",
    "2022-03-24",
    "2023-03-23",
    "2024-03-27",
    "2025-03-27",
)

UrlOpen = Callable[..., object]

_SCHEMA = pa.schema(
    [
        ("taxonomy", pa.string()),
        ("version", pa.string()),
        ("namespace_uri", pa.string()),
        ("concept_qname", pa.string()),
        ("name", pa.string()),
        ("item_type", pa.string()),
        ("period_type", pa.string()),
        ("balance", pa.string()),
        ("substitution_group", pa.string()),
    ]
)


def releases() -> tuple[tuple[str, str, str], ...]:
    """(Taxonomy, version, core-schema URL) for every published release."""
    inventory: list[tuple[str, str, str]] = [
        (
            "us-gaap",
            "2009",
            "http://taxonomies.xbrl.us/us-gaap/2009/elts/us-gaap-2009-01-31.xsd",
        )
    ]
    for year in range(2011, 2027):
        suffix = f"-{year}-01-31" if year <= 2021 else f"-{year}"
        inventory.append(
            ("us-gaap", str(year), f"{_FASB}/us-gaap/{year}/elts/us-gaap{suffix}.xsd")
        )
    for year in range(2018, 2027):
        suffix = f"-{year}-01-31" if year <= 2021 else f"-{year}"
        inventory.append(("srt", str(year), f"{_FASB}/srt/{year}/elts/srt{suffix}.xsd"))
    for version in ("2011", "2012", "2013", "2014", "2018", "2019", "2020"):
        inventory.append(
            ("dei", version, f"{_SEC}/dei/{version}/dei-{version}-01-31.xsd")
        )
    for version in ("2021", "2021q4", "2022", "2022q4", "2023", "2024", "2025", "2026"):
        inventory.append(("dei", version, f"{_SEC}/dei/{version}/dei-{version}.xsd"))
    for version in ("2022", "2022q4", "2023", "2024", "2025", "2026"):
        inventory.append(("ecd", version, f"{_SEC}/ecd/{version}/ecd-{version}.xsd"))
    for year in (2024, 2025, 2026):
        inventory.append(("cyd", str(year), f"{_SEC}/cyd/{year}/cyd-{year}.xsd"))
    for version in ("2024", "2024q2", "2025", "2025q4", "2026"):
        inventory.append(("ffd", version, f"{_SEC}/ffd/{version}/ffd-{version}.xsd"))
    for year in range(2023, 2027):
        inventory.append(("rxp", str(year), f"{_SEC}/rxp/{year}/rxp-{year}.xsd"))
    for year in range(2022, 2027):
        inventory.append(("cef", str(year), f"{_SEC}/cef/{year}/cef-{year}.xsd"))
    for version in ("2023", "2024", "2024q3", "2025", "2026", "2026q3"):
        inventory.append(("fnd", version, f"{_SEC}/fnd/{version}/fnd-{version}.xsd"))
    for year in (2011, 2012, 2013):
        inventory.append(
            ("invest", str(year), f"{_SEC}/invest/{year}/invest-{year}-01-31.xsd")
        )
    for version in ("2023", "2024", "2024q3", "2025", "2026"):
        inventory.append(("oef", version, f"{_SEC}/oef/{version}/oef-{version}.xsd"))
    for year in range(2024, 2027):
        inventory.append(
            (
                "us-gaap-ebp",
                str(year),
                f"{_FASB}/us-gaap/{year}/ebp/elts/us-gaap-ebp-{year}.xsd",
            )
        )
    for date in _IFRS_DATES:
        inventory.append(
            (
                "ifrs",
                date,
                "https://xbrl.ifrs.org/taxonomy/"
                f"{date}/full_ifrs/full_ifrs-cor_{date}.xsd",
            )
        )
    return tuple(inventory)


def release_url(taxonomy: str, version: str) -> str | None:
    """The official core-schema URL for one release, or None when unpublished."""
    for release_taxonomy, release_version, url in releases():
        if (release_taxonomy, release_version) == (taxonomy, version):
            return url
    return None


@dataclass(frozen=True, slots=True)
class SliceBuildOutcome:
    """One slice's build disposition: built, present, unknown, or failed."""

    status: str
    taxonomy: str
    version: str
    url: str | None = None
    path: Path | None = None
    error: str | None = None

    @property
    def failure_message(self) -> str | None:
        """The failed fetch named for the operator surface, or None."""
        if self.status != "failed":
            return None
        return (
            f"taxonomy archive fetch failed for {self.taxonomy} {self.version} "
            f"from {self.url}: {self.error}"
        )


def _fetch(url: str, cache_path: Path, urlopen: UrlOpen | None) -> bytes:
    """Read a release schema from the source cache, downloading if missing."""
    if cache_path.is_file():
        return cache_path.read_bytes()
    request = urllib.request.Request(
        url,
        headers={"User-Agent": get_env("SEC_USER_AGENT") or "edgar-sec-archive/1.0"},
    )
    opener = urlopen if urlopen is not None else urllib.request.urlopen
    with opener(request) as response:
        payload = response.read()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_bytes(payload)
    return payload


def _namespace_of(xsd: bytes) -> str:
    """The schema's targetNamespace, read from its root element."""
    match = _TARGET_NAMESPACE.search(xsd[:262144])
    return match.group(1).decode("utf-8") if match else ""


def build_slice(
    taxonomy: str,
    version: str,
    prefix: str,
    *,
    cache_dir: Path,
    out_dir: Path,
    urlopen: UrlOpen | None = None,
) -> int:
    """Build one (taxonomy, version) slice; returns its archived row count."""
    url = release_url(taxonomy, version)
    if url is None:
        raise ValueError(f"no published release for {taxonomy} {version}")
    payload = _fetch(url, cache_dir / "xsd" / taxonomy / f"{version}.xsd", urlopen)
    namespace = _namespace_of(payload)
    rows = [
        {
            "taxonomy": taxonomy,
            "version": version,
            "namespace_uri": namespace,
            "concept_qname": declaration.concept_qname,
            "name": declaration.name,
            "item_type": declaration.item_type,
            "period_type": declaration.period_type,
            "balance": declaration.balance,
            "substitution_group": declaration.substitution_group,
        }
        for declaration in parse_schema_declarations(payload, target_prefix=prefix)
        if is_item_type(declaration.item_type)
    ]
    rows.sort(key=lambda row: row["concept_qname"])
    slice_path = out_dir / taxonomy / f"{version}.parquet"
    slice_path.parent.mkdir(parents=True, exist_ok=True)
    staging = slice_path.with_suffix(".parquet.tmp")
    pq.write_table(pa.Table.from_pylist(rows, schema=_SCHEMA), staging)
    staging.replace(slice_path)
    return len(rows)


def ensure_slice(
    taxonomy: str,
    version: str,
    prefix: str,
    *,
    out_dir: Path,
    source_cache_dir: Path,
    urlopen: UrlOpen | None = None,
) -> SliceBuildOutcome:
    """Build one slice into ``out_dir`` on first need, under the archive lock.

    A present slice and an unpublished release fetch nothing; a fetch
    failure is a failed outcome naming the fetch, never an exception.
    """
    url = release_url(taxonomy, version)
    if url is None:
        return SliceBuildOutcome("unknown", taxonomy, version)
    slice_path = out_dir / taxonomy / f"{version}.parquet"
    if slice_path.is_file():
        return SliceBuildOutcome("present", taxonomy, version, url, slice_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / ".taxonomy-archive.lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if slice_path.is_file():
            return SliceBuildOutcome("present", taxonomy, version, url, slice_path)
        try:
            build_slice(
                taxonomy,
                version,
                prefix,
                cache_dir=source_cache_dir,
                out_dir=out_dir,
                urlopen=urlopen,
            )
        except Exception as exc:  # noqa: BLE001 - named as a failed outcome
            error = f"{type(exc).__name__}: {exc}"
            return SliceBuildOutcome(
                "failed", taxonomy, version, url, slice_path, error
            )
    return SliceBuildOutcome("built", taxonomy, version, url, slice_path)


def build(cache_dir: Path, out_dir: Path, *, urlopen: UrlOpen | None = None) -> int:
    """Derive every archive slice; returns the total archived row count."""
    from edgar_sec.engine.xbrl.taxonomy.archive import TAXONOMY_PREFIXES

    total = 0
    for taxonomy, version, url in releases():
        rows = build_slice(
            taxonomy,
            version,
            TAXONOMY_PREFIXES[taxonomy],
            cache_dir=cache_dir,
            out_dir=out_dir,
            urlopen=urlopen,
        )
        total += rows
        print(f"{taxonomy} {version}: {rows} rows, src={url}")
    return total


__all__ = [
    "SliceBuildOutcome",
    "build",
    "build_slice",
    "ensure_slice",
    "release_url",
    "releases",
]

#!/usr/bin/env python3
"""Fetch fixed SEC specimens and compare their shape signatures to a baseline.

Exit 0: every specimen fetched and matched. Exit 2: a shape changed.
Exit 3: a fetch failed, or a response exceeded the per-response byte
cap and was aborted as OVERSIZE (both reported as fetch failures,
never as changes). Standard library only, so a cron run needs no
package venv.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from html.parser import HTMLParser
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASELINE_PATH = HERE / "api_watch_baseline.json"
# The exposure list is census data and lives with the census, at the
# specimen watch's workspace home outside this repo; the tracked tree
# carries no caller strings. API_SURFACE_CENSUS_FILE overrides the
# home for a run.
_census_env = os.environ.get("API_SURFACE_CENSUS_FILE")
CENSUS_PATH = (
    Path(_census_env)
    if _census_env
    else HERE.parent.parent
    / "goals"
    / "edgar-api-specimen-watch"
    / "api-surface-inventory.md"
)
DEFAULT_USER_AGENT = "Sample Company Name AdminContact@sample.com"
FETCH_DELAY_S = 0.5
TIMEOUT_S = 30
# Hard per-response cap, priced in the plan: specimens are small
# single-entity responses. The largest legitimate specimen measured at
# baseline time is 893 KB (the structured disclosure RSS); the cap sits
# just above it. A response over the cap aborts mid-read and reports
# OVERSIZE; it is never downloaded through.
MAX_RESPONSE_BYTES = 1_048_576


class OversizeError(Exception):
    """A specimen response exceeded the per-response byte cap."""

APPLE_CIK = "0000320193"
APPLE_ACCESSION = "0000320193-23-000106"
APPLE_ACCESSION_NODASH = APPLE_ACCESSION.replace("-", "")
ARCHIVE_DIR = (
    f"https://www.sec.gov/Archives/edgar/data/320193/{APPLE_ACCESSION_NODASH}"
)

# One entry per watched row of the API surface census. The caller
# strings a change report names are read from the census at run time
# (see load_census_callers); they are not carried here.
SPECIMENS: list[dict] = [
    {
        "id": "submissions",
        "kind": "json",
        "url": f"https://data.sec.gov/submissions/CIK{APPLE_CIK}.json",
    },
    {
        "id": "submissions_historical_shard",
        "kind": "json",
        "url": f"https://data.sec.gov/submissions/CIK{APPLE_CIK}-submissions-001.json",
    },
    {
        "id": "archive_index_json_directory",
        "kind": "json",
        "url": f"{ARCHIVE_DIR}/index.json",
    },
    {
        "id": "archive_filing_index_json",
        "kind": "json",
        "url": f"{ARCHIVE_DIR}/{APPLE_ACCESSION}-index.json",
    },
    {
        "id": "efts_search_index",
        "kind": "json",
        "url": (
            "https://efts.sec.gov/LATEST/search-index"
            "?q=%22derivative%22&forms=10-K&ciks=0000320193"
            "&dateRange=custom&startdt=2023-01-01&enddt=2023-12-31&from=0"
        ),
    },
    {
        "id": "xbrl_companyconcept",
        "kind": "json",
        "url": (
            "https://data.sec.gov/api/xbrl/companyconcept"
            f"/CIK{APPLE_CIK}/us-gaap/Assets.json"
        ),
    },
    {
        "id": "xbrl_frames",
        "kind": "json",
        "url": "https://data.sec.gov/api/xbrl/frames/us-gaap/Assets/USD/CY2023Q4I.json",
    },
    {
        "id": "company_tickers",
        "kind": "json",
        "url": "https://www.sec.gov/files/company_tickers.json",
    },
    {
        "id": "company_tickers_exchange",
        "kind": "json",
        "url": "https://www.sec.gov/files/company_tickers_exchange.json",
    },
    {
        "id": "archive_index_html",
        "kind": "html",
        "url": f"{ARCHIVE_DIR}/{APPLE_ACCESSION}-index.html",
    },
    {
        "id": "filing_summary_xml",
        "kind": "xml",
        "url": f"{ARCHIVE_DIR}/FilingSummary.xml",
    },
    {
        "id": "browse_edgar_current_atom",
        "kind": "xml",
        "url": (
            "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent"
            "&type=10-K&CIK=0000320193&count=10&output=atom"
        ),
    },
    {
        "id": "structured_feed_rss",
        "kind": "xml",
        "url": "https://www.sec.gov/Archives/edgar/usgaap.rss.xml",
    },
]


def _type_name(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def json_signature(value: object, path: str = "$", out: set[str] | None = None) -> set[str]:
    """Collect ``path:type`` entries for a parsed JSON value.

    Array elements merge by union, so element count and values never
    move the signature; only key paths and value types do.
    """
    if out is None:
        out = set()
    out.add(f"{path}:{_type_name(value)}")
    if isinstance(value, dict):
        if len(value) > 20:
            # A large dict is a data map, not a schema: its keys are
            # content (ticker rows, XBRL tags), so they collapse to one
            # wildcard path and content growth cannot move the signature.
            for item in value.values():
                json_signature(item, f"{path}.*", out)
        else:
            for key in sorted(value):
                json_signature(value[key], f"{path}.{key}", out)
    elif isinstance(value, list):
        for item in value:
            json_signature(item, f"{path}[]", out)
    return out


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def xml_signature(root: ET.Element, path: str = "", out: set[str] | None = None) -> set[str]:
    """Collect element paths and attribute names for a parsed XML tree."""
    if out is None:
        out = set()
    here = f"{path}/{_local_tag(root.tag)}"
    out.add(f"{here}:element")
    for attr in sorted(root.attrib):
        out.add(f"{here}/@{_local_tag(attr)}:attribute")
    for child in root:
        xml_signature(child, here, out)
    return out


_VOID_TAGS = {"br", "hr", "img", "input", "link", "meta"}


class _HtmlSignatureParser(HTMLParser):
    """Collect tag paths, attribute names, and table header texts.

    The header texts are the schema the index page parser reads
    (Description, Document, Type, Size); row values are content and
    never enter the signature.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.entries: set[str] = set()
        self._th_text: list[str] | None = None

    def _record(self, tag: str, attrs: list) -> str:
        path = "/" + "/".join([*self.stack, tag])
        self.entries.add(f"{path}:element")
        for name, _value in attrs:
            self.entries.add(f"{path}/@{name}:attribute")
        return path

    def handle_starttag(self, tag: str, attrs: list) -> None:
        self._record(tag, attrs)
        if tag == "th":
            self._th_text = []
        if tag not in _VOID_TAGS:
            self.stack.append(tag)

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self._record(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == "th" and self._th_text is not None:
            text = " ".join("".join(self._th_text).split()).casefold()
            if text:
                self.entries.add(f"th-text:{text}:header")
            self._th_text = None
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.stack.pop()
            if self.stack:
                self.stack.pop()

    def handle_data(self, data: str) -> None:
        if self._th_text is not None:
            self._th_text.append(data)


def html_signature(body: bytes) -> set[str]:
    parser = _HtmlSignatureParser()
    parser.feed(body.decode("utf-8", errors="replace"))
    return parser.entries


def signature_for(kind: str, body: bytes) -> list[str]:
    """Return the sorted canonical signature for one fetched body."""
    if kind == "json":
        return sorted(json_signature(json.loads(body.decode("utf-8"))))
    if kind == "xml":
        return sorted(xml_signature(ET.fromstring(body)))
    if kind == "html":
        return sorted(html_signature(body))
    raise ValueError(f"unknown specimen kind: {kind!r}")


def signature_hash(signature: list[str]) -> str:
    return hashlib.sha256("\n".join(signature).encode("utf-8")).hexdigest()


def diff_signatures(old: list[str], new: list[str]) -> dict[str, list[str]]:
    """Split a signature change into added, removed, and retyped paths."""
    def by_path(entries: list[str]) -> dict[str, set[str]]:
        result: dict[str, set[str]] = {}
        for entry in entries:
            path, _, kind = entry.rpartition(":")
            result.setdefault(path, set()).add(kind)
        return result

    old_map, new_map = by_path(old), by_path(new)
    return {
        "added": sorted(p for p in new_map if p not in old_map),
        "removed": sorted(p for p in old_map if p not in new_map),
        "retyped": sorted(
            f"{p}: {sorted(old_map[p])} -> {sorted(new_map[p])}"
            for p in old_map.keys() & new_map.keys()
            if old_map[p] != new_map[p]
        ),
    }


def read_capped(stream) -> bytes:
    """Read a response body, aborting the moment it exceeds the cap."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = stream.read(65536)
        if not chunk:
            return b"".join(chunks)
        total += len(chunk)
        if total > MAX_RESPONSE_BYTES:
            raise OversizeError(
                f"response exceeded the {MAX_RESPONSE_BYTES} byte specimen cap"
            )
        chunks.append(chunk)


def _census_entry_callers(cell: str) -> list[str]:
    """Render one census Callers cell as exposure-list strings.

    Entries are separated by "; ". Each names a repo and one or more
    backticked modules; a bare ``name.py`` span continues the previous
    module's directory, a backticked span that is not a file name is a
    function qualifier on the entry's last module, and a trailing
    parenthetical with no backticks rides on the last module.
    """
    callers: list[str] = []
    for entry in cell.split("; "):
        entry = entry.strip()
        if not entry:
            continue
        repo, _, rest = entry.partition(" ")
        rendered: list[str] = []
        for span in re.findall(r"`([^`]+)`", rest):
            if "/" in span:
                rendered.append(f"{repo} {span}")
            elif span.endswith(".py") and rendered:
                directory = rendered[-1].rsplit("/", 1)[0]
                rendered.append(f"{directory}/{span}")
            elif rendered:
                rendered[-1] = f"{rendered[-1]} {span}"
        tail = rest.rsplit("`", 1)[-1].strip()
        if rendered and tail.startswith("(") and "`" not in tail:
            rendered[-1] = f"{rendered[-1]} {tail}"
        callers.extend(rendered)
    return callers


def parse_census_callers(text: str) -> dict[str, list[str]]:
    """Map specimen URL to caller strings from the census tables."""
    by_url: dict[str, list[str]] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 5 or not cells[0].isdigit():
            continue
        url_match = re.search(r"`([^`]+)`", cells[2])
        if url_match is None:
            continue
        by_url[url_match.group(1)] = _census_entry_callers(cells[3])
    return by_url


def load_census_callers() -> dict[str, list[str]] | None:
    """The census's caller strings by specimen URL, or None unprovisioned.

    None when the census file is absent or a watched specimen has no
    census row; the caller reports the distinct failure. There is no
    embedded fallback: the exposure list lives with the census alone.
    """
    if not CENSUS_PATH.is_file():
        return None
    by_url = parse_census_callers(CENSUS_PATH.read_text(encoding="utf-8"))
    if any(specimen["url"] not in by_url for specimen in SPECIMENS):
        return None
    return by_url


def fetch(url: str, user_agent: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": user_agent, "Accept-Encoding": "identity"},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
        return read_capped(response)


def run(
    *,
    user_agent: str,
    write_baseline: bool = False,
    save_payloads: Path | None = None,
) -> int:
    census_callers = load_census_callers()
    if census_callers is None:
        print(
            f"CENSUS MISSING: {CENSUS_PATH} (the exposure list lives "
            "with the census; the watch is unprovisioned without it)"
        )
        return 3

    baseline: dict = {}
    if BASELINE_PATH.exists():
        baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8")).get(
            "specimens", {}
        )
    elif not write_baseline:
        print(f"BASELINE MISSING: {BASELINE_PATH} (run with --write-baseline)")
        return 3

    changed = False
    failed = False
    fresh: dict[str, dict] = {}
    for index, specimen in enumerate(SPECIMENS):
        if index:
            time.sleep(FETCH_DELAY_S)
        try:
            body = fetch(specimen["url"], user_agent)
            signature = signature_for(specimen["kind"], body)
        except OversizeError as error:
            failed = True
            print(f"OVERSIZE {specimen['id']} {specimen['url']} ({error}; fetch aborted)")
            continue
        except Exception as error:  # fetch or parse failure, never a change
            failed = True
            print(
                f"FETCH-FAILED {specimen['id']} {specimen['url']} "
                f"({type(error).__name__}: {error})"
            )
            continue
        if save_payloads is not None:
            save_payloads.mkdir(parents=True, exist_ok=True)
            suffix = {"json": ".json", "xml": ".xml", "html": ".html"}[specimen["kind"]]
            (save_payloads / f"{specimen['id']}{suffix}").write_bytes(body)
        fresh[specimen["id"]] = {
            "url": specimen["url"],
            "kind": specimen["kind"],
            "sha256": signature_hash(signature),
            "signature": signature,
        }
        if write_baseline:
            print(f"BASELINED {specimen['id']} ({len(signature)} signature entries)")
            continue
        prior = baseline.get(specimen["id"])
        if prior is None:
            changed = True
            print(f"CHANGED {specimen['id']} {specimen['url']} (no baseline entry)")
            print(f"  exposed callers: {'; '.join(census_callers[specimen['url']])}")
        elif prior["signature"] == signature:
            print(f"OK {specimen['id']}")
        else:
            changed = True
            diff = diff_signatures(prior["signature"], signature)
            print(f"CHANGED {specimen['id']} {specimen['url']}")
            for label in ("added", "removed", "retyped"):
                for item in diff[label]:
                    print(f"  {label}: {item}")
            print(f"  exposed callers: {'; '.join(census_callers[specimen['url']])}")

    if write_baseline:
        if failed:
            print("Baseline not written: at least one specimen failed to fetch.")
            return 3
        payload = {"version": 1, "specimens": fresh}
        BASELINE_PATH.write_text(
            json.dumps(payload, indent=1, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(f"Baseline written: {BASELINE_PATH} ({len(fresh)} specimens)")
        return 0
    if changed:
        return 2
    if failed:
        return 3
    print(f"All {len(SPECIMENS)} specimens matched the baseline.")
    return 0


def self_test() -> int:
    """Prove the signature rules on fictional payloads. No network."""
    base = {"directory": {"item": [{"name": "a.htm", "size": "10"}], "name": "x"}}
    churned = {
        "directory": {
            "item": [{"name": "b.htm", "size": "99"}, {"name": "c.htm", "size": "1"}],
            "name": "y",
        }
    }
    renamed = {"filingInfo": {"filingDocs": [{"name": "a.htm"}]}}
    retyped = {"directory": {"item": [{"name": "a.htm", "size": 10}], "name": "x"}}
    sig = lambda v: sorted(json_signature(v))  # noqa: E731
    assert sig(base) == sig(churned), "value churn moved the signature"
    diff = diff_signatures(sig(base), sig(renamed))
    assert diff["added"] and diff["removed"], f"rename not detected: {diff}"
    diff = diff_signatures(sig(base), sig(retyped))
    assert diff["retyped"], f"retype not detected: {diff}"
    import io

    try:
        read_capped(io.BytesIO(b"x" * (MAX_RESPONSE_BYTES + 1)))
        raise AssertionError("oversize response was not aborted")
    except OversizeError:
        pass
    assert read_capped(io.BytesIO(b"{}")) == b"{}"
    page_a = b"<html><body><table><tr><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr><tr><td>10-K</td><td>a.htm</td><td>10-K</td><td>9</td></tr></table></body></html>"
    page_b = b"<html><body><table><tr><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr><tr><td>10-Q</td><td>b.htm</td><td>10-Q</td><td>3</td></tr></table></body></html>"
    page_c = b"<html><body><table><tr><th>Description</th><th>Document</th><th>Kind</th><th>Size</th></tr><tr><td>10-K</td><td>a.htm</td><td>10-K</td><td>9</td></tr></table></body></html>"
    assert sorted(html_signature(page_a)) == sorted(html_signature(page_b))
    assert diff_signatures(
        sorted(html_signature(page_a)), sorted(html_signature(page_c))
    )["removed"], "index header rename not detected"
    big_a = {str(i): {"cik_str": i} for i in range(30)}
    big_b = {str(i): {"cik_str": i} for i in range(45)}
    assert sig(big_a) == sig(big_b), "data-map growth moved the signature"
    census = (
        "| 1 | `GET https://example.test/a` | `https://example.test/a` | "
        "repo-a `pkg/one.py`; repo-b `pkg/two.py` (`run_it`, a note) | breaks |\n"
        "| 2 | `GET https://example.test/b` | `https://example.test/b` | "
        "repo-a `pkg/three.py` and `four.py`; repo-a `pkg/five/` (a qualifier) | breaks |\n"
    )
    parsed = parse_census_callers(census)
    assert parsed["https://example.test/a"] == [
        "repo-a pkg/one.py",
        "repo-b pkg/two.py run_it",
    ], parsed
    assert parsed["https://example.test/b"] == [
        "repo-a pkg/three.py",
        "repo-a pkg/four.py",
        "repo-a pkg/five/ (a qualifier)",
    ], parsed
    xml_a = ET.fromstring('<FilingSummary><Reports><Report HtmlFileName="R1.htm"/></Reports></FilingSummary>')
    xml_b = ET.fromstring('<FilingSummary><Reports><Report HtmlFileName="R9.htm"/></Reports></FilingSummary>')
    assert sorted(xml_signature(xml_a)) == sorted(xml_signature(xml_b))
    print("self-test passed: churn stable, rename and retype detected, XML stable")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-agent", default=os.environ.get("SEC_USER_AGENT", DEFAULT_USER_AGENT))
    parser.add_argument("--write-baseline", action="store_true")
    parser.add_argument("--save-payloads", type=Path, default=None)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.user_agent or "@" not in args.user_agent:
        print("A declared user agent with a contact is required (SEC_USER_AGENT).")
        return 3
    return run(
        user_agent=args.user_agent,
        write_baseline=args.write_baseline,
        save_payloads=args.save_payloads,
    )


if __name__ == "__main__":
    sys.exit(main())

"""Read/tool rows over state: feed events, EFTS, and local text search.

Rows contribute through ``register(registry)`` and ``GATHERERS``; operator
imports stay inside functions so this module loads standalone.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, is_dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from edgar_sec.apps.client.operator.operator_kit import (
    artifacts_root as _artifacts_root,
    error_result,
    gather_options as _generic,
    help_field as _f,
    json_native,
    key_value_result,
    make_build_specs,
    make_module_getattr,
    make_register,
)
from edgar_sec.foundation.runtime.render import Grid, KeyValueRow

__all__ = [
    "GATHERERS",
    "SPECS",
    "EftsCaptureOptions",
    "EftsSearchOptions",
    "FeedCaptureOptions",
    "FeedEventsOptions",
    "FeedSeedOptions",
    "absent_result",
    "build_specs",
    "coverage_dict",
    "empty_accounting",
    "error_result",
    "json_native",
    "key_value_result",
    "record_external_run",
    "register",
]


_FEED_HELP = "Filter for the feed-events read; an unstored ledger renders as honest absence, never an empty grid."
_LIMIT_HELP = "Maximum rows shown; total versus shown is declared. Refused below 1."
_INTO_HELP = "Names the target set; the seed makes it the current set."
_EFTS_HELP = "EFTS query field, read exactly as the endpoint reads it; a query needs text, forms, or ciks, and dates are a pair or neither."


@dataclass(frozen=True, slots=True)
class FeedEventsOptions:
    """Options for reading feed-ledger events."""

    forms: tuple[str, ...] = _f((), _FEED_HELP)
    sources: tuple[str, ...] = _f((), "Ledger sources to filter by; see forms.")
    filed_from: str | None = _f(None, "Earliest filing date (ISO); empty is open.")
    filed_to: str | None = _f(None, "Latest filing date (ISO); empty is open.")
    limit: int | None = _f(
        None, "Caps events at the ledger query; empty uses the facade default."
    )


@dataclass(frozen=True, slots=True)
class FeedSeedOptions(FeedEventsOptions):
    """Options for seeding a set from feed-ledger events."""

    into: str = _f("main", _INTO_HELP)


@dataclass(frozen=True, slots=True)
class FeedCaptureOptions:
    """Options for capturing feed events into the stored ledger."""

    feeds: tuple[str, ...] = _f(
        (), "Feeds to capture; empty captures every structured feed source."
    )
    start: str | None = _f(
        None,
        "Backfill start month (YYYY-MM); must pair with end. A window "
        "routes the capture to the monthly-archive backfill composition.",
    )
    end: str | None = _f(None, "Backfill end month (YYYY-MM); pairs with start.")
    branch: str = _f("main", "Ledger branch the capture publishes to.")


@dataclass(frozen=True, slots=True)
class EftsSearchOptions:
    """Options for a live EFTS search; nothing is persisted."""

    text: str = _f("", _EFTS_HELP)
    forms: tuple[str, ...] = _f((), "Forms filter; see text for the query rules.")
    ciks: tuple[str, ...] = _f((), "CIK filter; see text for the query rules.")
    tickers: tuple[str, ...] = _f((), "Tickers, resolved to CIKs by the facade.")
    items: tuple[str, ...] = _f((), "Form item filter (e.g. 2.02).")
    startdt: str | None = _f(None, "Start date; must pair with enddt.")
    enddt: str | None = _f(None, "End date; must pair with startdt.")
    max_hits: int | None = _f(None, "Retrieval cap; empty is one page.")
    exhaustive: bool = _f(False, "Date-sliced retrieval past the ceiling.")
    limit: int = _f(20, _LIMIT_HELP)


@dataclass(frozen=True, slots=True)
class EftsCaptureOptions:
    """Options for an EFTS capture: an EftsQuery shape plus a confirm flag."""

    text: str = _f("", _EFTS_HELP)
    forms: tuple[str, ...] = _f((), "Forms filter; see text for the query rules.")
    ciks: tuple[str, ...] = _f((), "CIK filter; see text for the query rules.")
    items: tuple[str, ...] = _f((), "Form item filter (e.g. 2.02).")
    startdt: str | None = _f(None, "Start date; must pair with enddt.")
    enddt: str | None = _f(None, "End date; must pair with startdt.")
    sec_syntax: str | None = _f(None, "Labelled SEC syntax; not with text.")
    exhaustive: bool = _f(False, "Date-sliced capture past the ceiling.")
    confirm: bool = _f(
        False,
        "The confirmed act: capture writes the facade's only persistence "
        "artefact for a search. Refusal: without confirm set, the row refuses "
        "and writes nothing.",
    )


def absent_result(kind: str, title: str, message: str, data=None):
    """An honest-absence result: prose line plus ``present`` false."""
    return error_result(
        kind, "absent", title, message, {**(data or {}), "present": False}
    )


def record_external_run(
    session: Any,
    *,
    operation: str,
    options_data: dict,
    selection: dict,
    started: datetime,
    cache_before: Any,
    engine: str,
    result_info: dict,
    accounting: dict,
    error_code: str | None = None,
    error: str | None = None,
) -> tuple[str, Path]:
    """Write one run record for an external row through the shared machinery."""
    from edgar_sec.apps.client.operator import operator_run_records as records

    record_id = f"op-{started.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}"
    base = {
        "record_id": record_id,
        "operation": operation,
        "started_at": started.isoformat(),
        "options": json_native(options_data),
        "selection": json_native(selection),
        "mode": session.read_context.mode,
        "snapshot": session.read_context.snapshot,
    }
    path = records.finish_record(
        session,
        base,
        engine=engine,
        cache=records.cache_line(cache_before, records.cache_stats(session)),
        table_counts={},
        member_accounting=accounting,
        result=json_native(result_info),
        error_code=error_code,
        error=error,
    )
    return record_id, path


def empty_accounting(source: str) -> dict:
    """A member accounting with no successes, for a facade call that raised."""
    return {
        "source": source,
        "success_count": 0,
        "successes": [],
        "error_count": 0,
        "errors": [],
        "other_count": 0,
    }


def _feed_events(session: Any, options: FeedEventsOptions):
    return session.facade.feed_events(
        forms=tuple(options.forms),
        sources=tuple(options.sources),
        filed_from=options.filed_from,
        filed_to=options.filed_to,
        limit=options.limit,
    )


def _event_rows(result: Any) -> list[dict[str, Any]]:
    return [
        {
            "accession": str(event.accession),
            "cik": str(event.cik),
            "form": str(event.form),
            "company": str(event.company_name),
            "filing_date": str(event.filing_date),
            "sources": [str(s) for s in event.sources],
            "link": str(event.link),
        }
        for event in result.events
    ]


def _execute_feed_events(options: FeedEventsOptions, session: Any):
    from edgar_sec.apps.client.operator.operator_execution import OpResult

    title = "Feed events"
    if options.limit is not None and options.limit < 1:
        return error_result("grid", "invalid_options", title, "limit below 1")
    result = _feed_events(session, options)
    if not result.ledger_present:
        return absent_result(
            "grid",
            title,
            "no feed ledger is stored; feed events are absent",
            {"ledger_present": False, "snapshot_id": None, "events": []},
        )
    rows = _event_rows(result)
    grid = Grid(
        headers=("accession", "cik", "form", "company", "filed", "sources"),
        rows=tuple(
            (
                r["accession"],
                r["cik"],
                r["form"],
                r["company"],
                r["filing_date"],
                ", ".join(r["sources"]),
            )
            for r in rows
        ),
    )
    data = {
        "present": True,
        "ledger_present": True,
        "snapshot_id": result.snapshot_id,
        "events": rows,
        "limit": options.limit,
    }
    return OpResult(
        kind="grid",
        title=title,
        components=(grid,),
        data=data,
        total=len(rows),
        shown=len(rows),
        hints=("feed_seed",),
    )


def _execute_feed_seed(options: FeedSeedOptions, session: Any):
    from edgar_sec.apps.client.operator.operator_provenance import store_working_set

    title = "Seed set from feed events"
    if options.limit is not None and options.limit < 1:
        return error_result("key_value", "invalid_options", title, "limit below 1")
    result = _feed_events(session, options)
    if not result.ledger_present:
        return absent_result(
            "key_value",
            title,
            "no feed ledger is stored; nothing was seeded",
            {"ledger_present": False, "set": options.into, "count": 0},
        )
    accessions = list(dict.fromkeys(str(e.accession) for e in result.events))
    working = store_working_set(session, options.into, accessions)
    data = {
        "set": options.into,
        "count": len(working),
        "source": "feed_events",
        "snapshot_id": result.snapshot_id,
    }
    rows = (
        ("set", options.into),
        ("count", str(len(working))),
        ("source", "feed_events"),
    )
    return key_value_result(
        f"Seeded set {options.into}", data, rows, hints=("vars", "peek")
    )


def _publish_info(result: Any) -> dict[str, Any]:
    """The PublishResult fields a capture reports, exactly as carried."""
    return {
        "snapshot_id": result.snapshot_id,
        "published": bool(result.published),
        "new_rows": int(result.new_rows),
        "total_rows": int(result.total_rows),
        "per_source_new": dict(result.per_source_new),
    }


def _execute_feed_capture(options: FeedCaptureOptions, session: Any):
    from edgar_sec.apps.client.operator import operator_run_records as records
    from edgar_sec.domain.feeds.models import STRUCTURED_FEED_SOURCES
    from edgar_sec.domain.sec_urls import structured_archive_url
    from edgar_sec.engine.feeds.client import dedupe_events
    from edgar_sec.pipelines.feeds.commands.client import build_feed_client
    from edgar_sec.pipelines.feeds.ledger import publish_events
    from edgar_sec.pipelines.feeds.options import (
        feeds_options,
        iter_months,
        parse_month,
    )

    title = "Capture feed events"
    if (options.start is None) != (options.end is None):
        return error_result(
            "key_value",
            "invalid_options",
            title,
            "start and end months must be given together or neither",
        )
    root = _artifacts_root(session)
    feeds = tuple(options.feeds) or STRUCTURED_FEED_SOURCES
    branch = options.branch.strip() or "main"
    started = datetime.now(UTC)
    cache_before = records.cache_stats(session)
    selection = {
        "kind": "feed_capture",
        "feeds": list(feeds),
        "start": options.start,
        "end": options.end,
        "branch": branch,
    }
    try:
        composed = feeds_options(
            artifacts_root=root,
            feeds=feeds,
            start=parse_month(options.start) if options.start is not None else None,
            end=parse_month(options.end) if options.end is not None else None,
            branch=branch,
        )
        paths = composed.feeds_paths()
        client = build_feed_client()
        if composed.start is None:
            events = []
            for feed in composed.feeds:
                events.extend(client.live_feed_events(feed))
            result = publish_events(
                paths,
                dedupe_events(events),
                command="run",
                fetched_at=started,
                branch=composed.branch,
            )
            info = _publish_info(result)
        else:
            months = iter_months(composed.start, composed.end)
            http = getattr(client, "_http", None)
            today = started.date()
            in_progress = (today.year, today.month)
            info = {
                "snapshot_id": None,
                "published": False,
                "new_rows": 0,
                "total_rows": 0,
                "per_source_new": {},
            }
            for year, month in months:
                uncached = (year, month) == in_progress and http is not None
                if uncached:
                    http.clear_cache(
                        url=structured_archive_url(year, month), vacuum=False
                    )
                try:
                    month_events = client.archive_month_events(year, month)
                finally:
                    if uncached:
                        http.clear_cache(
                            url=structured_archive_url(year, month), vacuum=False
                        )
                month_info = _publish_info(
                    publish_events(
                        paths,
                        month_events,
                        command=f"backfill:{year:04d}-{month:02d}",
                        fetched_at=started,
                        branch=composed.branch,
                    )
                )
                info["published"] = info["published"] or month_info["published"]
                info["snapshot_id"] = month_info["snapshot_id"] or info["snapshot_id"]
                info["new_rows"] += month_info["new_rows"]
                info["total_rows"] = month_info["total_rows"]
                for source, count in month_info["per_source_new"].items():
                    info["per_source_new"][source] = (
                        info["per_source_new"].get(source, 0) + count
                    )
    except Exception as exc:  # noqa: BLE001 - a capture failure is a coded result
        record_id, _ = record_external_run(
            session,
            operation="feed_capture",
            options_data=asdict(options),
            selection=selection,
            started=started,
            cache_before=cache_before,
            engine="feeds",
            result_info={
                "snapshot_id": None,
                "published": False,
                "new_rows": 0,
                "total_rows": 0,
            },
            accounting=empty_accounting("capture raised before any result"),
            error_code="external_failure",
            error=str(exc),
        )
        return error_result(
            "key_value",
            "external_failure",
            title,
            str(exc),
            {"record_id": record_id},
        )
    record_id, path = record_external_run(
        session,
        operation="feed_capture",
        options_data=asdict(options),
        selection=selection,
        started=started,
        cache_before=cache_before,
        engine="feeds",
        result_info=info,
        accounting=records.member_accounting([], None),
    )
    data = {
        **info,
        "feeds": list(feeds),
        "start": options.start,
        "end": options.end,
        "branch": branch,
        "record_id": record_id,
        "record_path": str(path),
        "present": True,
    }
    rows = [
        ("snapshot", str(info["snapshot_id"] or "none")),
        ("published", str(info["published"])),
        ("new rows", str(info["new_rows"])),
        ("total rows", str(info["total_rows"])),
        ("record", record_id),
    ]
    rows.extend(
        (f"new rows {source}", str(count))
        for source, count in sorted(info["per_source_new"].items())
    )
    return key_value_result(title, data, tuple(rows), hints=("feed_events",))


def coverage_dict(coverage: Any) -> dict[str, Any]:
    """A coverage block as a JSON-native dict, fields exactly as carried."""
    if coverage is None:
        return {}
    if isinstance(coverage, dict):
        return json_native(coverage)
    if is_dataclass(coverage):
        return json_native(asdict(coverage))
    fields = (
        "total_value",
        "total_relation",
        "hits_returned",
        "truncated",
        "ceiling_reached",
        "items_cache_hazard",
    )
    return {name: getattr(coverage, name, None) for name in fields}


def _execute_efts_search(options: EftsSearchOptions, session: Any):
    from edgar_sec.apps.client.operator.operator_execution import OpResult

    title = "EFTS search"
    if options.limit < 1:
        return error_result("grid", "invalid_options", title, "limit below 1")
    if options.max_hits is not None and options.max_hits < 1:
        return error_result("grid", "invalid_options", title, "max_hits below 1")
    try:
        result = session.facade.full_text_search(
            text=options.text,
            forms=tuple(options.forms),
            ciks=tuple(options.ciks),
            tickers=tuple(options.tickers),
            items=tuple(options.items),
            startdt=options.startdt,
            enddt=options.enddt,
            max_hits=options.max_hits,
            exhaustive=options.exhaustive,
        )
    except ValueError as exc:
        return error_result("grid", "invalid_options", title, str(exc))
    coverage = coverage_dict(result.coverage)
    total = int(coverage.get("total_value") or 0)
    shown_hits = list(result.hits)[: options.limit]
    rows = [
        {
            "accession": str(hit.accession),
            "filename": str(hit.filename),
            "form": str(hit.form),
            "file_date": str(hit.file_date),
            "company": str(hit.display_names[0]) if hit.display_names else "",
            "score": hit.score,
        }
        for hit in shown_hits
    ]
    grid = Grid(
        headers=("accession", "file", "form", "filed", "company", "score"),
        rows=tuple(
            (
                r["accession"],
                r["filename"],
                r["form"],
                r["file_date"],
                r["company"],
                "" if r["score"] is None else str(r["score"]),
            )
            for r in rows
        ),
    )
    data = {"coverage": coverage, "hits": rows, "total_value": total}
    data["total_relation"] = coverage.get("total_relation")
    return OpResult(
        kind="grid",
        title=title,
        components=(grid,),
        data=data,
        total=total,
        shown=len(rows),
        hints=("efts_capture",),
    )


def _execute_efts_capture(options: EftsCaptureOptions, session: Any):
    from edgar_sec.apps.client.operator import operator_run_records as records
    from edgar_sec.apps.client.search.efts import EftsQuery

    title = "Capture EFTS search"
    if not options.confirm:
        return error_result(
            "key_value",
            "refused",
            title,
            "capture refused: confirm is not set; nothing was written",
            {"confirmed": False},
        )
    try:
        query = EftsQuery(
            text=options.text,
            forms=tuple(options.forms),
            ciks=tuple(options.ciks),
            items=tuple(options.items),
            startdt=options.startdt,
            enddt=options.enddt,
            sec_syntax=options.sec_syntax,
        )
    except ValueError as exc:
        return error_result("key_value", "invalid_options", title, str(exc))
    started = datetime.now(UTC)
    cache_before = records.cache_stats(session)
    selection = {"kind": "efts_query", "query": asdict(query)}
    try:
        capture = session.facade.capture_full_text_search(
            query, exhaustive=options.exhaustive
        )
    except Exception as exc:  # noqa: BLE001 - a facade failure is a coded result
        record_id, _ = record_external_run(
            session,
            operation="efts_capture",
            options_data=asdict(options),
            selection=selection,
            started=started,
            cache_before=cache_before,
            engine="efts",
            result_info={"directory": "", "query_hash": "", "hits_returned": 0},
            accounting=empty_accounting("facade call raised before any result"),
            error_code="external_failure",
            error=str(exc),
        )
        return error_result(
            "key_value",
            "external_failure",
            title,
            str(exc),
            {"record_id": record_id, "confirmed": True},
        )
    coverage = coverage_dict(capture.coverage)
    accessions = [str(i.accession) for i in capture.identities]
    accounting = records.member_accounting(accessions, None)
    info = {
        "directory": str(capture.directory),
        "query_hash": str(capture.query_hash),
        "hits_returned": int(coverage.get("hits_returned") or 0),
    }
    record_id, path = record_external_run(
        session,
        operation="efts_capture",
        options_data=asdict(options),
        selection=selection,
        started=started,
        cache_before=cache_before,
        engine="efts",
        result_info=info,
        accounting=accounting,
    )
    data = {
        "capture": {
            "directory": info["directory"],
            "query_hash": info["query_hash"],
            "executed_at": str(capture.executed_at),
            "coverage": coverage,
        },
        "record_id": record_id,
        "record_path": str(path),
        "confirmed": True,
    }
    rows = (
        ("directory", info["directory"]),
        ("query hash", info["query_hash"]),
        ("hits", str(info["hits_returned"])),
        ("record", record_id),
    )
    return key_value_result(title, data, rows, hints=("inspect_past_run",))


_SPEC_ROWS = (
    (
        "feed_events",
        "Feed events",
        FeedEventsOptions,
        _execute_feed_events,
        "reads_state",
        "grid",
    ),
    (
        "feed_seed",
        "Seed set from feed events",
        FeedSeedOptions,
        _execute_feed_seed,
        "mutates_selection",
        "key_value",
    ),
    (
        "feed_capture",
        "Capture feed events",
        FeedCaptureOptions,
        _execute_feed_capture,
        "external",
        "key_value",
    ),
    (
        "efts_search",
        "EFTS full-text search",
        EftsSearchOptions,
        _execute_efts_search,
        "reads_state",
        "grid",
    ),
    (
        "efts_capture",
        "Capture an EFTS search",
        EftsCaptureOptions,
        _execute_efts_capture,
        "external",
        "key_value",
    ),
)


build_specs = make_build_specs(_SPEC_ROWS)


register = make_register(build_specs)


__getattr__ = make_module_getattr(build_specs, __name__)


def _gather_efts_search(session: Any) -> EftsSearchOptions:
    return _generic(session, EftsSearchOptions)


def _gather_efts_capture(session: Any) -> EftsCaptureOptions:
    return _generic(session, EftsCaptureOptions)


GATHERERS: dict[str, Callable[[Any], Any]] = {
    "feed_events": lambda session: _generic(session, FeedEventsOptions),
    "feed_seed": lambda session: _generic(session, FeedSeedOptions),
    "feed_capture": lambda session: _generic(session, FeedCaptureOptions),
    "efts_search": _gather_efts_search,
    "efts_capture": _gather_efts_capture,
}

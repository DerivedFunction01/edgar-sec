"""Local text search rows: searching, seeding from, and building the local index.

Rows contribute through ``register(registry)`` and ``GATHERERS``; operator
imports stay inside functions so this module loads standalone.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from edgar_sec.apps.client.operator.operator_kit import (
    artifacts_root as _artifacts_root,
    error_result,
    gather_options as _generic,
    help_field as _f,
    key_value_result,
    make_build_specs,
    make_module_getattr,
    make_register,
)
from edgar_sec.apps.client.operator.operator_tools import (
    _INTO_HELP,
    absent_result,
    coverage_dict,
    empty_accounting,
    record_external_run,
)
from edgar_sec.foundation.runtime.render import Grid, ProseRow

__all__ = [
    "GATHERERS",
    "SPECS",
    "LocalSearchBuildOptions",
    "LocalSearchOptions",
    "LocalSearchSeedOptions",
    "build_specs",
    "register",
]


@dataclass(frozen=True, slots=True)
class LocalSearchOptions:
    """Options for searching acquired holdings through the local index."""

    query: str = _f("", "Search text; an empty query is refused.")
    mode: str = _f("bm25", "Engine mode the index serves (bm25 by default).")
    accessions: tuple[str, ...] = _f((), "Scope to these accessions.")
    ciks: tuple[int, ...] = _f((), "Scope to these CIKs.")
    forms: tuple[str, ...] = _f((), "Scope to these forms.")
    date_from: str | None = _f(None, "Earliest filing date; empty is open.")
    date_to: str | None = _f(None, "Latest filing date; empty is open.")
    attachment_scope: str = _f("all_documents", "Attachment scope the index searches.")
    limit: int = _f(50, "Maximum hits the index returns. Refused below 1.")


@dataclass(frozen=True, slots=True)
class LocalSearchBuildOptions:
    """Options for building the local text index over stored documents."""

    index_root: Path = _f(
        Path(""),
        "Index root override; empty uses the artifacts root's text_search "
        "index. The build sources are the session's document cache and "
        "acquisition snapshot.",
    )


@dataclass(frozen=True, slots=True)
class LocalSearchSeedOptions(LocalSearchOptions):
    """Options for seeding or intersecting a set from local-search hits."""

    into: str = _f("main", _INTO_HELP)
    action: str = _f(
        "seed",
        "Either seed (the hits become the named set) or intersect (the "
        "named/current set is narrowed to the hits). Any other value refuses.",
    )


def _search(session: Any, options: LocalSearchOptions):
    return session.facade.search_documents(
        options.query,
        mode=options.mode,
        accessions=tuple(options.accessions),
        ciks=tuple(options.ciks),
        forms=tuple(options.forms),
        date_from=options.date_from,
        date_to=options.date_to,
        attachment_scope=options.attachment_scope,
        limit=options.limit,
    )


def _hit_rows(result: Any) -> list[dict[str, Any]]:
    return [
        {
            "accession": str(hit.accession),
            "filename": str(hit.filename),
            "section": hit.section_name,
            "score": hit.score,
            "excerpt": str(hit.excerpt),
        }
        for hit in result.hits
    ]


def _index_absent(result: Any) -> bool:
    """The never-built signal: the search coverage reports no index present."""
    coverage = getattr(result, "coverage", None)
    if isinstance(coverage, dict):
        return coverage.get("index_present") is False
    return getattr(coverage, "index_present", True) is False


def _execute_local_search(options: LocalSearchOptions, session: Any):
    from edgar_sec.apps.client.operator.operator_execution import OpResult

    title = "Local text search"
    if not options.query.strip():
        return error_result("grid", "invalid_options", title, "a query is required")
    if options.limit < 1:
        return error_result("grid", "invalid_options", title, "limit below 1")
    result = _search(session, options)
    if _index_absent(result):
        absent = absent_result(
            "grid",
            title,
            "no local text index is stored; run local_search_build to build it",
            {
                "index_present": False,
                "query": options.query,
                "mode": options.mode,
                "coverage": coverage_dict(result.coverage),
                "not_in_corpus": [str(t) for t in result.not_in_corpus],
                "hits": [],
            },
        )
        return replace(absent, hints=("local_search_build",))
    coverage = coverage_dict(result.coverage)
    rows = _hit_rows(result)
    not_in_corpus = [str(t) for t in result.not_in_corpus]
    components: list[Any] = [
        ProseRow(f"{key}: {value}") for key, value in coverage.items()
    ]
    if rows:
        components.append(
            Grid(
                headers=("accession", "file", "section", "score"),
                rows=tuple(
                    (
                        r["accession"],
                        r["filename"],
                        str(r["section"] or ""),
                        "" if r["score"] is None else str(r["score"]),
                    )
                    for r in rows
                ),
            )
        )
    data = {
        "query": options.query,
        "mode": options.mode,
        "coverage": coverage,
        "not_in_corpus": not_in_corpus,
        "no_match": not rows and not not_in_corpus,
        "hits": rows,
    }
    return OpResult(
        kind="grid",
        title=title,
        components=tuple(components),
        data=data,
        total=len(rows),
        shown=len(rows),
        hints=("local_search_seed", "local_search_build"),
    )


def _execute_local_search_seed(options: LocalSearchSeedOptions, session: Any):
    from edgar_sec.apps.client.operator.operator_selection import (
        filter_result_to_accessions,
        store_working_set,
    )

    title = "Seed set from local search"
    if not options.query.strip():
        return error_result(
            "key_value", "invalid_options", title, "a query is required"
        )
    if options.limit < 1:
        return error_result("key_value", "invalid_options", title, "limit below 1")
    if options.action not in ("seed", "intersect"):
        return error_result(
            "key_value",
            "invalid_options",
            title,
            f"unknown action: {options.action}",
        )
    result = _search(session, options)
    hits = list(dict.fromkeys(str(h.accession) for h in result.hits))
    if options.action == "seed":
        working = store_working_set(session, options.into, hits)
        data = {"set": options.into, "count": len(working), "action": "seed"}
        data["source"] = "local_search"
        data["not_in_corpus"] = [str(t) for t in result.not_in_corpus]
        rows = (
            ("set", options.into),
            ("count", str(len(working))),
            ("action", "seed"),
        )
        return key_value_result(title, data, rows, hints=("vars", "peek"))
    base_name = options.into or session.current_set_name
    base = session.sets.get(base_name) if base_name else None
    if base is None:
        return error_result(
            "key_value",
            "not_found",
            title,
            f"set not found: {base_name or '(none)'}",
        )
    survivors = frozenset(base.accessions & frozenset(hits))
    retained = None
    if base.result is not None:
        retained = filter_result_to_accessions(base.result, survivors)
    working = store_working_set(session, base_name, survivors, result=retained)
    data = {"set": base_name, "count": len(working), "action": "intersect"}
    data["source"] = "local_search"
    data["base_count"] = len(base)
    rows = (("set", base_name), ("count", str(len(working))), ("action", "intersect"))
    return key_value_result(title, data, rows, hints=("vars", "peek"))


def _execute_local_search_build(options: LocalSearchBuildOptions, session: Any):
    from edgar_sec.apps.client.operator import operator_run_records as records
    from edgar_sec.infra.storage.text_index import default_index_root
    from edgar_sec.pipelines.text_search.builder import build_index
    from edgar_sec.pipelines.text_search.options import BuildOptions

    title = "Build local text index"
    root = _artifacts_root(session)
    raw_root = str(options.index_root)
    override = Path(raw_root) if raw_root not in ("", ".") else None
    index_root = override if override is not None else default_index_root(root)
    cache_db = root / "cache" / "documents.sqlite"
    snapshot_catalog = root / "document_acquisition" / "snapshots" / "catalog.sqlite"
    if not cache_db.is_file() and not snapshot_catalog.is_file():
        return absent_result(
            "key_value",
            title,
            "no documents are stored to index: no document cache and no "
            "acquisition snapshot is present",
            {"index_root": str(index_root), "document_count": 0, "term_count": 0},
        )
    started = datetime.now(UTC)
    cache_before = records.cache_stats(session)
    selection = {"kind": "local_search_build", "index_root": str(index_root)}
    try:
        built = build_index(BuildOptions(artifacts_root=root, index_root=override))
    except Exception as exc:  # noqa: BLE001 - a build failure is a coded result
        record_id, _ = record_external_run(
            session,
            operation="local_search_build",
            options_data=asdict(options),
            selection=selection,
            started=started,
            cache_before=cache_before,
            engine="text_search",
            result_info={"index_root": str(index_root), "document_count": 0},
            accounting=empty_accounting("build raised before any result"),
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
    if built.document_count == 0:
        return absent_result(
            "key_value",
            title,
            "the stored sources hold no documents to index",
            {
                "index_root": str(built.index_root),
                "document_count": 0,
                "term_count": 0,
            },
        )
    info = {
        "index_root": str(built.index_root),
        "source_snapshot_id": built.source_snapshot_id,
        "payload_count": built.payload_count,
        "new_payload_count": built.new_payload_count,
        "reused_payload_count": built.reused_payload_count,
        "document_count": built.document_count,
        "accession_count": built.accession_count,
        "chunk_count": built.chunk_count,
        "posting_count": built.posting_count,
        "term_count": built.term_count,
    }
    record_id, path = record_external_run(
        session,
        operation="local_search_build",
        options_data=asdict(options),
        selection=selection,
        started=started,
        cache_before=cache_before,
        engine="text_search",
        result_info=info,
        accounting=records.member_accounting([], None),
    )
    data = {**info, "record_id": record_id, "record_path": str(path)}
    rows = (
        ("index root", info["index_root"]),
        ("documents", str(info["document_count"])),
        ("terms", str(info["term_count"])),
        ("payloads", str(info["payload_count"])),
        ("new payloads", str(info["new_payload_count"])),
        ("reused payloads", str(info["reused_payload_count"])),
        ("record", record_id),
    )
    return key_value_result(
        title, data, rows, hints=("local_search", "inspect_past_run")
    )


_SPEC_ROWS = (
    (
        "local_search",
        "Local text search",
        LocalSearchOptions,
        _execute_local_search,
        "reads_state",
        "grid",
    ),
    (
        "local_search_seed",
        "Seed set from local search",
        LocalSearchSeedOptions,
        _execute_local_search_seed,
        "mutates_selection",
        "key_value",
    ),
    (
        "local_search_build",
        "Build local text index",
        LocalSearchBuildOptions,
        _execute_local_search_build,
        "external",
        "key_value",
    ),
)


build_specs = make_build_specs(_SPEC_ROWS)


register = make_register(build_specs)


__getattr__ = make_module_getattr(build_specs, __name__)


GATHERERS: dict[str, Callable[[Any], Any]] = {
    "local_search": lambda session: _generic(session, LocalSearchOptions),
    "local_search_seed": lambda session: _generic(session, LocalSearchSeedOptions),
    "local_search_build": lambda session: _generic(session, LocalSearchBuildOptions),
}

"""Store-state rows: bulk-archive reads, the cache lifecycle, snapshots.

Dataset stores arrive by source id alone; no dataset-specific code lives
here. Destructive cache rows exist only behind the typed confirm. Snapshot
rows read, tag, and create working-set snapshots from named sets.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from edgar_sec.apps.client.operator.operator_kit import (
    accession_text as _accession_text,
    gather_options as _generic,
    help_field as _f,
    make_module_getattr,
    make_register,
    snapshot_console,
)
from edgar_sec.apps.client.operator.operator_tools import (
    absent_result,
    error_result,
    json_native,
    key_value_result,
)
from edgar_sec.foundation.runtime.render import KeyValueRow

__all__ = [
    "GATHERERS",
    "SPECS",
    "BulkArchiveMemberOptions",
    "BulkArchiveOptions",
    "BulkFetchOptions",
    "CacheClearOptions",
    "CacheStateOptions",
    "CacheVacuumOptions",
    "SnapshotCreateOptions",
    "SnapshotTagOptions",
    "build_specs",
    "register",
]


_SOURCE_HELP = "Bulk-archive source id (e.g. a dataset store's id, carried as data). Empty lists the sources the store offers; a stored source renders its manifest."
_CONFIRM_CLEAR = "Typed confirm: must equal the operation id cache_clear exactly; any other value refuses and nothing is cleared."
_CONFIRM_VACUUM = "Typed confirm: must equal the operation id cache_vacuum exactly; any other value refuses and nothing is vacuumed."


@dataclass(frozen=True, slots=True)
class BulkArchiveOptions:
    """Options for listing bulk-archive sources or reading one manifest."""

    source_id: str = _f("", _SOURCE_HELP)
    sha256: str | None = _f(None, "Pins one stored archive digest; empty is newest.")
    limit: int = _f(50, "Maximum sources listed. Refused below 1.")


@dataclass(frozen=True, slots=True)
class BulkArchiveMemberOptions:
    """Options for reading one member of a stored bulk archive."""

    source_id: str = _f("", "Bulk-archive source id; required, carried as data.")
    member: str = _f("", "Member name inside the archive; required.")
    save_path: Path = _f(
        Path(""),
        "When set, the member's bytes are also written to this path and "
        "the result reports the path and size; empty reads without saving.",
    )


@dataclass(frozen=True, slots=True)
class BulkFetchOptions:
    """Options for fetching one dataset vintage into the bulk store."""

    set_id: str = _f(
        "",
        "Dataset set id; required, and must name an adopted set in the "
        "datasets registry (DATASET_SPECS). An unknown set is refused.",
    )
    vintage: str = _f("", "Dataset vintage label (e.g. 2010q4); required.")


@dataclass(frozen=True, slots=True)
class SnapshotTagOptions:
    """Options for tagging an existing snapshot in the snapshot store."""

    name: str = _f("", "Tag name to create or update; required.")
    snapshot_id: str = _f(
        "",
        "Snapshot id to tag; empty tags the main branch tip. The snapshot "
        "must already exist: acquisition snapshots are produced by "
        "pipeline/snapshot runs, and this surface reads and tags them and "
        "can create working-set snapshots with snapshot_create.",
    )
    message: str = _f("", "Tag message; empty records no message.")


@dataclass(frozen=True, slots=True)
class SnapshotCreateOptions:
    """Options for creating a working-set snapshot from a named set."""

    set_name: str = _f(
        "", "Name of the working set to snapshot; empty means the current set."
    )
    branch: str = _f(
        "main",
        "Branch whose tip parents the new snapshot and whose pointer "
        "moves to it; a branch with no tip yet starts at the new snapshot.",
    )


@dataclass(frozen=True, slots=True)
class CacheStateOptions:
    """Options for rendering cache statistics."""


@dataclass(frozen=True, slots=True)
class CacheClearOptions:
    """Options for clearing the caches, behind the typed confirm."""

    confirm: str = _f("", _CONFIRM_CLEAR)


@dataclass(frozen=True, slots=True)
class CacheVacuumOptions:
    """Options for vacuuming the response cache, behind the typed confirm."""

    confirm: str = _f("", _CONFIRM_VACUUM)


def _bulk_root(session: Any) -> Path | None:
    artifacts = getattr(session.facade, "artifacts_root", None)
    if not artifacts:
        try:
            from edgar_sec.foundation.runtime.paths import resolve_paths

            artifacts = resolve_paths().artifacts_root
        except Exception:  # noqa: BLE001 - no readable root reads as no store
            return None
    from edgar_sec.pipelines.metadata_sync.paths import resolve_metadata_paths

    return resolve_metadata_paths(artifacts).bulk_archives_root


def _bulk_sources(session: Any) -> list[str]:
    facade = session.facade
    for attribute in ("bulk_archive_sources", "bulk_sources", "archive_sources"):
        provider = getattr(facade, attribute, None)
        if callable(provider):
            return sorted(str(source) for source in provider())
    root = _bulk_root(session)
    if root is None or not root.is_dir():
        return []
    return sorted(
        child.name
        for child in root.iterdir()
        if child.is_dir() and child.name[:1] != "."
    )


def _manifest_dict(reference: Any) -> dict[str, Any]:
    manifest = getattr(reference, "manifest", None)
    if isinstance(manifest, dict):
        return json_native(manifest)
    fields = (
        "source_id",
        "source_url",
        "sha256",
        "byte_size",
        "member_count",
        "fetched_at",
        "sec_last_modified",
    )
    return {name: getattr(manifest, name, None) for name in fields}


def _execute_bulk_archive(options: BulkArchiveOptions, session: Any):
    from edgar_sec.apps.client.operator.operator_execution import OpResult

    title = "Bulk archive"
    if options.limit < 1:
        return error_result("key_value", "invalid_options", title, "limit below 1")
    if not options.source_id:
        sources = _bulk_sources(session)
        if not sources:
            return absent_result(
                "key_value",
                title,
                "no bulk-archive sources are stored",
                {"sources": []},
            )
        shown = sources[: options.limit]
        entries: list[dict[str, Any]] = []
        rows: list[KeyValueRow] = []
        for source_id in shown:
            entry: dict[str, Any] = {"source_id": source_id}
            reference = session.facade.bulk_archive(source_id)
            detail = "stored"
            if reference is not None:
                manifest = _manifest_dict(reference)
                entry["manifest"] = manifest
                detail = f"{manifest.get('member_count')} members"
            entries.append(entry)
            rows.append(KeyValueRow(source_id, detail))
        data = {"sources": entries, "present": True}
        return OpResult(
            kind="key_value",
            title=title,
            components=tuple(rows),
            data=data,
            total=len(sources),
            shown=len(shown),
            hints=("bulk_archive_member",),
        )
    reference = session.facade.bulk_archive(options.source_id, options.sha256)
    if reference is None:
        return absent_result(
            "key_value",
            title,
            f"no stored archive for source: {options.source_id}",
            {"source_id": options.source_id},
        )
    manifest = _manifest_dict(reference)
    data = {
        "source_id": options.source_id,
        "manifest": manifest,
        "path": str(getattr(reference, "path", "")),
        "present": True,
    }
    rows = (
        ("source", str(manifest.get("source_id") or options.source_id)),
        ("url", str(manifest.get("source_url") or "")),
        ("sha256", str(manifest.get("sha256") or "")),
        ("bytes", str(manifest.get("byte_size") or "")),
        ("members", str(manifest.get("member_count") or "")),
        ("fetched", str(manifest.get("fetched_at") or "")),
        ("sec modified", str(manifest.get("sec_last_modified") or "none")),
        ("path", data["path"]),
    )
    return key_value_result(title, data, rows, hints=("bulk_archive_member",))


def _execute_bulk_archive_member(options: BulkArchiveMemberOptions, session: Any):
    title = "Bulk archive member"
    if not options.source_id or not options.member:
        return error_result(
            "key_value",
            "invalid_options",
            title,
            "a source id and a member name are required",
        )
    try:
        payload = session.facade.bulk_archive_member(options.source_id, options.member)
    except ValueError as exc:
        return error_result("key_value", "not_found", title, str(exc))
    if payload is None:
        return absent_result(
            "key_value",
            title,
            f"no stored archive for source: {options.source_id}",
            {"source_id": options.source_id, "member": options.member},
        )
    data: dict[str, Any] = {
        "source_id": options.source_id,
        "member": options.member,
        "bytes": len(payload),
        "saved": False,
        "present": True,
    }
    rows = [
        ("source", options.source_id),
        ("member", options.member),
        ("bytes", str(len(payload))),
    ]
    if str(options.save_path) not in ("", "."):
        target = options.save_path
        if target.parent and str(target.parent) not in ("", "."):
            target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        data["saved"] = True
        data["save_path"] = str(target)
        data["size"] = len(payload)
        rows.append(("saved to", str(target)))
    return key_value_result(title, data, tuple(rows), hints=("bulk_archive",))


def _execute_bulk_fetch(options: BulkFetchOptions, session: Any):
    from dataclasses import asdict
    from datetime import UTC, datetime

    from edgar_sec.apps.client.operator import operator_run_records as records
    from edgar_sec.apps.client.operator.operator_tools import (
        empty_accounting,
        record_external_run,
    )
    from edgar_sec.infra.storage.bulk_archive import BulkArchiveStore
    from edgar_sec.pipelines.datasets import ingest
    from edgar_sec.pipelines.datasets.paths import resolve_datasets_paths
    from edgar_sec.pipelines.datasets.specs import spec_for

    title = "Fetch bulk dataset"
    set_id = options.set_id.strip()
    vintage = options.vintage.strip()
    if not set_id or not vintage:
        return error_result(
            "key_value",
            "invalid_options",
            title,
            "a set id and a vintage are required",
        )
    try:
        spec = spec_for(set_id)
    except ValueError as exc:
        return error_result(
            "key_value", "invalid_options", title, str(exc), {"set_id": set_id}
        )
    bulk_root = _bulk_root(session)
    if bulk_root is None:
        return error_result(
            "key_value",
            "external_failure",
            title,
            "no artifacts root is resolvable for the bulk store",
            {"set_id": set_id, "vintage": vintage},
        )
    paths = resolve_datasets_paths(bulk_root.parent)
    try:
        url = ingest.dataset_url(spec, vintage)
    except ValueError as exc:
        return error_result(
            "key_value", "invalid_options", title, str(exc), {"set_id": set_id}
        )
    store = BulkArchiveStore(paths.bulk_archives_root)
    for reference in store.list_archives(spec.source_id):
        if reference.manifest.source_url != url:
            continue
        manifest = _manifest_dict(reference)
        data = {
            "set_id": set_id,
            "vintage": vintage,
            "already_present": True,
            "source_url": url,
            "sha256": manifest.get("sha256"),
            "byte_size": manifest.get("byte_size"),
            "member_count": manifest.get("member_count"),
            "manifest": manifest,
            "present": True,
        }
        rows = (
            ("set", set_id),
            ("vintage", vintage),
            ("already present", "True"),
            ("sha256", str(manifest.get("sha256") or "")),
            ("bytes", str(manifest.get("byte_size") or "")),
            ("members", str(manifest.get("member_count") or "")),
            ("url", url),
        )
        return key_value_result(
            title, data, rows, hints=("bulk_archive", "bulk_archive_member")
        )
    started = datetime.now(UTC)
    cache_before = records.cache_stats(session)
    selection = {
        "kind": "bulk_fetch",
        "set_id": set_id,
        "vintage": vintage,
        "source_url": url,
    }
    try:
        http = ingest.build_http_client()
        imported = ingest.import_vintage(paths, spec, vintage, http=http)
    except (RuntimeError, ValueError) as exc:
        record_id, _ = record_external_run(
            session,
            operation="bulk_fetch",
            options_data=asdict(options),
            selection=selection,
            started=started,
            cache_before=cache_before,
            engine="datasets",
            result_info={
                "set_id": set_id,
                "vintage": vintage,
                "source_url": url,
                "already_present": False,
            },
            accounting=empty_accounting("ingest raised before any result"),
            error_code="external_failure",
            error=str(exc),
        )
        return error_result(
            "key_value",
            "external_failure",
            title,
            str(exc),
            {"record_id": record_id, "set_id": set_id, "vintage": vintage},
        )
    load = imported.load
    tables = [
        {
            "relation": table.relation,
            "member": table.member,
            "source_rows": table.source_rows,
            "loaded_rows": table.loaded_rows,
        }
        for table in load.tables
    ]
    stored = store.open(spec.source_id, imported.archive_sha)
    manifest = _manifest_dict(stored) if stored is not None else {}
    info = {
        "set_id": set_id,
        "vintage": vintage,
        "already_present": False,
        "archive_sha": imported.archive_sha,
        "source_url": imported.source_url,
        "tables": tables,
        "loaded_rows": sum(table.loaded_rows for table in load.tables),
        "member_count": manifest.get("member_count"),
        "byte_size": manifest.get("byte_size"),
    }
    record_id, path = record_external_run(
        session,
        operation="bulk_fetch",
        options_data=asdict(options),
        selection=selection,
        started=started,
        cache_before=cache_before,
        engine="datasets",
        result_info=info,
        accounting=records.member_accounting([], None),
    )
    data = {
        **info,
        "record_id": record_id,
        "record_path": str(path),
        "manifest": manifest,
        "present": True,
    }
    rows = (
        ("set", set_id),
        ("vintage", vintage),
        ("sha256", imported.archive_sha),
        ("url", imported.source_url),
        ("rows loaded", str(info["loaded_rows"])),
        ("members", str(manifest.get("member_count") or "")),
        ("bytes", str(manifest.get("byte_size") or "")),
        ("record", record_id),
    )
    return key_value_result(
        title, data, rows, hints=("bulk_archive", "bulk_archive_member")
    )


def _working_set_relation_rows(working: Any) -> list[dict[str, str]]:
    """Relation rows for a working set, enriched from its retained result."""
    by_accession: dict[str, dict[str, str]] = {}
    result = getattr(working, "result", None)
    if result is not None:
        try:
            filings = list(result)
        except Exception:  # noqa: BLE001 - an unreadable result reads accession-only
            filings = []
        for filing in filings:
            accession = _accession_text(filing)
            cik = getattr(filing, "primary_cik", None)
            if cik is None:
                cik = getattr(filing, "cik", "")
            by_accession[accession] = {
                "accession": accession,
                "cik": str(getattr(cik, "value", cik) or ""),
                "form": str(getattr(filing, "form", "") or ""),
                "primary_document": str(
                    getattr(filing, "primary_document_path", "")
                    or getattr(filing, "primary_document", "")
                    or ""
                ),
            }
    rows: list[dict[str, str]] = []
    for accession in sorted(working.accessions):
        rows.append(
            by_accession.get(
                accession,
                {
                    "accession": accession,
                    "cik": "",
                    "form": "",
                    "primary_document": "",
                },
            )
        )
    return rows


def _execute_snapshot_create(options: SnapshotCreateOptions, session: Any):
    title = "Create snapshot"
    name = options.set_name.strip() or str(session.current_set_name or "")
    working = session.sets.get(name) if name else None
    if working is None:
        return error_result(
            "key_value",
            "not_found",
            title,
            f"set not found: {name or '(none)'}",
            {"set": name or None},
        )
    if not working.accessions:
        return error_result(
            "key_value",
            "refused",
            title,
            f"set {name} is empty; nothing to snapshot",
            {"set": name, "count": 0},
        )
    branch = options.branch.strip() or "main"
    rows = _working_set_relation_rows(working)
    from edgar_sec.apps.client.operator.operator_provenance import seed_provenance

    provenance = seed_provenance(session, name)
    seed_fields = json_native(provenance.as_seed_fields()) if provenance else None
    try:
        snapshot_id = snapshot_console(session).create_working_set_snapshot(
            name, rows, branch=branch, seed_provenance=seed_fields
        )
    except Exception as exc:  # noqa: BLE001 - a console failure is a coded result
        return error_result("key_value", "external_failure", title, str(exc))
    data = {
        "snapshot": snapshot_id,
        "snapshot_id": snapshot_id,
        "set": name,
        "count": len(rows),
        "branch": branch,
        "present": True,
    }
    result_rows = (
        ("snapshot", snapshot_id),
        ("set", name),
        ("count", str(len(rows))),
        ("branch", branch),
    )
    return key_value_result(
        title, data, result_rows, hints=("snapshot_list", "snapshot_checkout")
    )


def _execute_snapshot_tag(options: SnapshotTagOptions, session: Any):
    title = "Tag snapshot"
    name = options.name.strip()
    if not name:
        return error_result(
            "key_value", "invalid_options", title, "a tag name is required"
        )
    console = snapshot_console(session)
    snapshot_id = options.snapshot_id.strip()
    if snapshot_id:
        known = {
            str(item.get("snapshot_id"))
            for item in console.list()
            if item.get("snapshot_id")
        }
        if snapshot_id not in known:
            return error_result(
                "key_value",
                "not_found",
                title,
                f"snapshot not found: {snapshot_id}",
                {"tag": name, "snapshot": snapshot_id},
            )
        target = snapshot_id
    else:
        target = console.current()
        if not target:
            return absent_result(
                "key_value",
                title,
                "no snapshot in the store to tag: snapshots are produced "
                "by pipeline/snapshot runs for acquisition, and this "
                "surface reads and tags them and can create working-set "
                "snapshots with snapshot_create",
                {"tag": name, "snapshot": None},
            )
        target = str(target)
    try:
        console.tag(name, target, message=options.message)
    except Exception as exc:  # noqa: BLE001 - a console failure is a coded result
        return error_result("key_value", "external_failure", title, str(exc))
    tag = console.get_tag(name) or {}
    data = {
        "tag": name,
        "snapshot": str(tag.get("snapshot_id") or target),
        "message": options.message,
        "present": True,
    }
    rows = (
        ("tag", name),
        ("snapshot", data["snapshot"]),
        ("message", options.message or "none"),
    )
    return key_value_result(title, data, rows, hints=("snapshot_tags",))


def _flatten_stats(stats: Any, prefix: str = "") -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if isinstance(stats, dict):
        for key in sorted(stats):
            rows.extend(_flatten_stats(stats[key], f"{prefix}{key}."))
    else:
        rows.append((prefix.rstrip("."), str(stats)))
    return rows


def _execute_cache_state(options: CacheStateOptions, session: Any):
    title = "Cache state"
    try:
        stats = session.facade.cache_stats()
    except Exception:  # noqa: BLE001 - a stats failure reads as honest absence
        stats = None
    if not isinstance(stats, dict):
        return absent_result(
            "key_value",
            title,
            "cache statistics are unavailable",
            {"stats": None},
        )
    rows = _flatten_stats(stats)
    data = {"stats": json_native(stats), "present": True}
    return key_value_result(title, data, rows, hints=("cache_clear", "cache_vacuum"))


def _execute_cache_clear(options: CacheClearOptions, session: Any):
    title = "Clear cache"
    if options.confirm != "cache_clear":
        return error_result(
            "key_value",
            "refused",
            title,
            "clear refused: confirm must equal cache_clear exactly",
            {"confirmed": False},
        )
    cleared = session.facade.clear_cache()
    data = {"cleared": json_native(dict(cleared)), "confirmed": True}
    rows = tuple((str(k), str(v)) for k, v in dict(cleared).items())
    return key_value_result(title, data, rows, hints=("cache_state",))


def _execute_cache_vacuum(options: CacheVacuumOptions, session: Any):
    title = "Vacuum cache"
    if options.confirm != "cache_vacuum":
        return error_result(
            "key_value",
            "refused",
            title,
            "vacuum refused: confirm must equal cache_vacuum exactly",
            {"confirmed": False},
        )
    session.facade.vacuum_cache()
    data = {"vacuumed": True, "confirmed": True}
    return key_value_result(title, data, (("vacuum", "done"),), hints=("cache_state",))


_SPEC_ROWS = (
    (
        "bulk_archive",
        "Bulk archive",
        BulkArchiveOptions,
        _execute_bulk_archive,
        "reads_state",
    ),
    (
        "bulk_archive_member",
        "Read a bulk-archive member",
        BulkArchiveMemberOptions,
        _execute_bulk_archive_member,
        "reads_state",
    ),
    (
        "bulk_fetch",
        "Fetch a bulk dataset vintage",
        BulkFetchOptions,
        _execute_bulk_fetch,
        "external",
    ),
    (
        "snapshot_tag",
        "Tag a snapshot",
        SnapshotTagOptions,
        _execute_snapshot_tag,
        "external",
    ),
    (
        "snapshot_create",
        "Create snapshot",
        SnapshotCreateOptions,
        _execute_snapshot_create,
        "external",
    ),
    (
        "cache_state",
        "Cache state",
        CacheStateOptions,
        _execute_cache_state,
        "reads_state",
    ),
    (
        "cache_clear",
        "Clear cache (typed confirm)",
        CacheClearOptions,
        _execute_cache_clear,
        "destructive",
    ),
    (
        "cache_vacuum",
        "Vacuum cache (typed confirm)",
        CacheVacuumOptions,
        _execute_cache_vacuum,
        "destructive",
    ),
)


def build_specs() -> tuple:
    """Build this module's registry rows; operator imports resolve at call time."""
    from edgar_sec.apps.client.operator.operator_execution import OperationSpec

    return tuple(
        OperationSpec(
            id=op_id,
            label=label,
            options_type=options_type,
            effect=effect,
            requires="none",
            result_kind="key_value",
            hints=("session_summary",),
            executor=executor,
        )
        for op_id, label, options_type, executor, effect in _SPEC_ROWS
    )


register = make_register(build_specs)


__getattr__ = make_module_getattr(build_specs, __name__)


GATHERERS: dict[str, Callable[[Any], Any]] = {
    "bulk_archive": lambda session: _generic(session, BulkArchiveOptions),
    "bulk_archive_member": lambda session: _generic(session, BulkArchiveMemberOptions),
    "bulk_fetch": lambda session: _generic(session, BulkFetchOptions),
    "snapshot_tag": lambda session: _generic(session, SnapshotTagOptions),
    "snapshot_create": lambda session: _generic(session, SnapshotCreateOptions),
    "cache_state": lambda session: _generic(session, CacheStateOptions),
    "cache_clear": lambda session: _generic(session, CacheClearOptions),
    "cache_vacuum": lambda session: _generic(session, CacheVacuumOptions),
}

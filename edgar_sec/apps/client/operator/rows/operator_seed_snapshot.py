"""Seed-from-snapshot rows for the client operator.

Seeds a named set from a snapshot query: over working-set rows when the
console resolves the snapshot, and through the facade read path otherwise.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from edgar_sec.apps.client.operator.operator_kit import (
    error_result as _error,
    help_field as _f,
    make_module_getattr,
    make_register,
    snapshot_console,
)
from edgar_sec.apps.client.operator.operator_provenance import store_working_set
from edgar_sec.apps.client.operator.operator_selection import (
    _INTO,
    _MSG_SNAP,
    _SNAP_HELP,
    _bad_limit,
    _gather_options,
    _key_value,
    _seeded,
    _spec,
)

__all__ = [
    "GATHERERS",
    "SPECS",
    "SeedSnapshotOptions",
    "build_specs",
    "register",
]


@dataclass(frozen=True, slots=True)
class SeedSnapshotOptions:
    """Options for seeding a set from a snapshot query."""

    into: str = _f("main", _INTO)
    forms: tuple[str, ...] = _f((), _SNAP_HELP)
    ciks: tuple[str, ...] = _f((), "Selects by CIK; see forms for the refusal rule.")
    dates: str | None = _f(None, "Facade date vocabulary; dates alone constrain.")
    limit: int | None = _f(None, "Caps filings; a limit alone is not a constraint.")


def _working_set_snapshot_rows(session: Any, selector: str) -> list | None:
    """Working-set rows for the checked-out snapshot, or None.

    None when the console cannot resolve the selector to a working-set
    node; acquisition snapshots keep the facade read path.
    """
    try:
        console = snapshot_console(session)
    except Exception:  # noqa: BLE001 - no console reads as no working-set node
        return None
    helper = getattr(console, "working_set_rows", None)
    if not callable(helper):
        return None
    try:
        return helper(selector)
    except Exception:  # noqa: BLE001 - an unreadable store keeps the facade path
        return None


def _cik_key(value: Any) -> str:
    text = str(value or "").strip()
    return text.zfill(10) if text.isdigit() else text


def _seed_from_working_set_rows(
    options: SeedSnapshotOptions, session: Any, snapshot: str, rows: list
):
    title = "Seed from snapshot query"
    if options.dates:
        return _error(
            "key_value",
            "refused",
            title,
            "seed refused: working-set snapshots carry no filing dates, "
            "so a dates filter cannot be applied",
        )
    if options.forms:
        wanted = {form.upper() for form in options.forms}
        rows = [row for row in rows if str(row.get("form") or "").upper() in wanted]
    if options.ciks:
        wanted_ciks = {_cik_key(cik) for cik in options.ciks}
        rows = [row for row in rows if _cik_key(row.get("cik")) in wanted_ciks]
    rows = sorted(rows, key=lambda row: str(row.get("accession") or ""))
    if options.limit is not None:
        rows = rows[: options.limit]
    accessions = [str(row["accession"]) for row in rows if row.get("accession")]
    working = store_working_set(session, options.into, accessions)
    data = {
        "set": options.into,
        "count": len(working),
        "source": "snapshot",
        "snapshot": snapshot,
    }
    result_rows = (
        ("set", options.into),
        ("count", str(len(working))),
        ("source", "snapshot"),
    )
    return _key_value(f"Seeded set {options.into}", data, result_rows)


def _execute_seed_snapshot(options: SeedSnapshotOptions, session: Any):
    title = "Seed from snapshot query"
    if not (options.forms or options.ciks or options.dates):
        return _error("key_value", "refused", title, _MSG_SNAP)
    if _bad_limit(options.limit):
        return _error("key_value", "invalid_options", title, "limit below 1")
    snapshot = session.read_context.snapshot
    working_rows = _working_set_snapshot_rows(session, snapshot)
    if working_rows is not None:
        return _seed_from_working_set_rows(options, session, snapshot, working_rows)
    result = session.facade.from_snapshot(
        snapshot,
        forms=tuple(options.forms),
        ciks=tuple(options.ciks),
        dates=options.dates,
        limit=options.limit,
    )
    return _seeded(session, options.into, result, "snapshot", {"snapshot": snapshot})


_READS = frozenset()
_GRID_KIND = frozenset()
_LABELS = {
    "seed_snapshot": "Seed from snapshot query",
}
_SPEC_ROWS = (("seed_snapshot", SeedSnapshotOptions, _execute_seed_snapshot),)


def build_specs() -> tuple:
    """Build this module's registry rows; operator imports resolve at call time."""
    return tuple(
        _spec(row, labels=_LABELS, reads=_READS, grid_kind=_GRID_KIND)
        for row in _SPEC_ROWS
    )


register = make_register(build_specs)


__getattr__ = make_module_getattr(build_specs, __name__)


GATHERERS: dict[str, Callable[[Any], Any]] = {
    row[0]: (lambda session, kind=row[1]: _gather_options(session, kind))
    for row in _SPEC_ROWS
}

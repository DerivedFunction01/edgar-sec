"""Seed provenance for operator working sets.

A query-seeded set carries the seed fields it was built from in a
session-side register; fetch re-drives that seed, and set algebra drops
provenance with its reason rather than guessing.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

__all__ = [
    "SeedProvenance",
    "make_working_set",
    "seed_provenance",
    "seed_provenance_drop_reason",
    "store_working_set",
]


@dataclass(frozen=True, slots=True)
class SeedProvenance:
    """The seed fields a query-seeded set was built from.

    Carried in a session-side register keyed by set name; an entry
    removed by set algebra leaves its reason in the drop register.
    """

    tickers: tuple[str, ...] = ()
    ciks: tuple[str, ...] = ()
    accessions: tuple[str, ...] = ()
    forms: tuple[str, ...] = ()
    dates: str | None = None
    limit: int | None = None

    def as_seed_fields(self) -> dict[str, Any]:
        """The provenance as a JSON-native seed-fields mapping."""
        return {
            "tickers": list(self.tickers),
            "ciks": list(self.ciks),
            "accessions": list(self.accessions),
            "forms": list(self.forms),
            "dates": self.dates,
            "limit": self.limit,
        }


def _provenance_register(session: Any) -> dict[str, SeedProvenance]:
    register_map = getattr(session, "seed_provenance", None)
    if register_map is None:
        register_map = {}
        session.seed_provenance = register_map
    return register_map


def _drop_register(session: Any) -> dict[str, str]:
    drops = getattr(session, "seed_provenance_dropped", None)
    if drops is None:
        drops = {}
        session.seed_provenance_dropped = drops
    return drops


def seed_provenance(session: Any, name: str) -> SeedProvenance | None:
    """The seed provenance recorded for set ``name``, or None."""
    return _provenance_register(session).get(name)


def seed_provenance_drop_reason(session: Any, name: str) -> str:
    """Why set ``name``'s seed provenance was dropped, or empty."""
    return _drop_register(session).get(name, "")


def _record_provenance(session: Any, name: str, provenance: SeedProvenance) -> None:
    _provenance_register(session)[name] = provenance
    _drop_register(session).pop(name, None)


def _drop_provenance(session: Any, name: str, reason: str) -> None:
    _provenance_register(session).pop(name, None)
    _drop_register(session)[name] = reason


def _forget_provenance(session: Any, name: str) -> None:
    _provenance_register(session).pop(name, None)
    _drop_register(session).pop(name, None)


def _carried_provenance(
    session: Any,
    op: str,
    sources: tuple[tuple[str, Any], ...],
    survivors: frozenset[str],
) -> tuple[SeedProvenance | None, str]:
    """Provenance after set algebra over ``sources``.

    Carries only when the survivors are exactly one provenanced
    source's contents; anything else drops it with the reason.
    """
    provenanced = [
        (name, seed_provenance(session, name), working)
        for name, working in sources
        if seed_provenance(session, name) is not None
    ]
    if not provenanced:
        return None, ""
    for _name, provenance, working in provenanced:
        if survivors == working.accessions:
            return provenance, ""
    if len(provenanced) > 1 and len({p for _, p, _ in provenanced}) > 1:
        names = " and ".join(name for name, _, _ in provenanced)
        reason = (
            f"{op} mixed seed provenance from sets {names}; "
            "provenance dropped rather than guessed"
        )
    else:
        reason = (
            f"{op} changed the contents of seeded set {provenanced[0][0]}; "
            "provenance dropped rather than guessed"
        )
    return None, reason


def make_working_set(accessions: Iterable[str] | None = None, *, result: Any = None):
    """Build a WorkingSet; a result alone takes its catalog accessions.

    Shared construction for later feed-event and local-search seeds.
    """
    from edgar_sec.apps.client.operator.operator_selection import result_accessions
    from edgar_sec.apps.client.operator.operator_session import WorkingSet

    if accessions is None:
        accessions = result_accessions(result) if result is not None else ()
    return WorkingSet(accessions=frozenset(accessions), result=result)


def store_working_set(
    session: Any,
    name: str,
    accessions: Iterable[str] | None = None,
    *,
    result: Any = None,
    seed: SeedProvenance | None = None,
    provenance_drop: str = "",
):
    """Store a set built by ``make_working_set`` and make it current.

    ``seed`` records provenance; without it, carried provenance is
    dropped with ``provenance_drop`` or a generic rebuild reason.
    """
    working = make_working_set(accessions, result=result)
    stored = session.add_set(name, working.accessions, result=working.result)
    if seed is not None:
        _record_provenance(session, name, seed)
    elif provenance_drop:
        _drop_provenance(session, name, provenance_drop)
    elif _provenance_register(session).pop(name, None) is not None:
        _drop_register(session)[name] = (
            f"set {name} was rebuilt without its seed; provenance dropped"
        )
    return stored

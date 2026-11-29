"""The derivatives series: the filing's tagged tables, assembled.

An overlay over compete_filing's results — entries carry the host
claims as computed; the overlay reads results and never writes them,
so hosted geometries are combined by construction.
"""

from __future__ import annotations

from dataclasses import dataclass

from edgar_sec.engine.tables.extraction.cascade.filing_competition import (
    compete_filing,
)
from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_scoring import (
    CompetitionResult,
)
from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_text import (
    GeometryText,
)
from edgar_sec.engine.tables.extraction.core.subjects.signature_profiles import (
    CONTAINMENT_EDGES,
    LADDER_EDGE_TERMS,
    SIGNATURE_TERMS,
    ContainmentEdge,
    LadderTerm,
    SignatureTerm,
)
from edgar_sec.engine.tables.extraction.seats.section_gate import ScopeRow
from edgar_sec.engine.tables.extraction.tags.derivatives_tags import (
    DerivativesTagging,
    tag_geometry,
)


@dataclass(frozen=True)
class DerivativesSeriesEntry:
    """One derivatives-tagged table in a filing's series."""

    table_index: int
    host_claims: tuple[str, ...]
    tagging: DerivativesTagging


def derivatives_series(
    geometries: list[GeometryText] | tuple[GeometryText, ...],
    results: list[CompetitionResult],
) -> tuple[DerivativesSeriesEntry, ...]:
    """Assemble the filing's derivatives series from its results.

    An entry per geometry the ASC 815 tag set tags; the entry's host
    claims are the competition's claims for that geometry, unchanged.
    """
    entries: list[DerivativesSeriesEntry] = []
    for geometry, result in zip(geometries, results, strict=True):
        host = result.claims[0] if result.claims else None
        tagging = tag_geometry(geometry, host)
        if tagging is None or not (
            tagging.tags or tagging.risk_classes or tagging.generic
        ):
            continue
        entries.append(
            DerivativesSeriesEntry(
                table_index=geometry.table_index,
                host_claims=tuple(result.claims),
                tagging=tagging,
            )
        )
    return tuple(entries)


def compete_filing_with_series(
    geometries: list[GeometryText] | tuple[GeometryText, ...],
    terms: tuple[SignatureTerm, ...] = SIGNATURE_TERMS,
    edges: tuple[ContainmentEdge, ...] = CONTAINMENT_EDGES,
    ladder_terms: tuple[LadderTerm, ...] = LADDER_EDGE_TERMS,
    scopes: tuple[ScopeRow, ...] = (),
) -> tuple[list[CompetitionResult], tuple[DerivativesSeriesEntry, ...]]:
    """Compete one filing and carry its derivatives series alongside.

    The results are compete_filing's, exactly; the series is the
    overlay's read of the same filing.
    """
    results = compete_filing(geometries, terms, edges, ladder_terms, scopes)
    return results, derivatives_series(geometries, results)

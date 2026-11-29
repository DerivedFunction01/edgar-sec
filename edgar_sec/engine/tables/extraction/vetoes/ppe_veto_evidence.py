"""PPE veto pass: set-level refusals over gate-final claims.
The composition build retires the dominance and host-claim
legs; the remaining legs read gate-final results and
geometry.
"""

from __future__ import annotations

from typing import NamedTuple

from edgar_sec.engine.tables.extraction.core.term_index import TermEntry, TermIndex
from edgar_sec.engine.tables.extraction.core.text.normalize import normalize_text
from edgar_sec.engine.tables.extraction.specs.families.ppe_specs import (
    PPE_EVIDENCE_SPECS,
)
from edgar_sec.engine.tables.extraction.vetoes.ppe_veto_specs import (
    ADMISSION_FORM_TEST_DETAILS,
    CLASS_TERMS,
    CORE_BAND_MAX,
    CORE_FLOOR_TERMS,
    DISCIPLINE_CLASS_MIN,
    DISCIPLINE_NUMERIC_MIN,
    DISCIPLINE_S3_NUMERIC_MIN,
    LEAD_BALANCE_MIN,
    LEG_CLASS_FLOOR,
    LEG_COEX_LEAD,
    LEG_CONTEXT_CARRIED,
    LEG_CORE_BAND,
    LEG_CORE_FLOOR,
    LEG_S3_CONCUR,
    LEG_LEAD_BALANCE,
    LEG_STATEMENT_FORM,
    LEG_WEAK_SIGNATURE,
    PPE_FAMILY,
    PROSE_CHANNELS,
    SIGNATURE_CHANNELS,
    STATEMENT_MIN_DATA_ROWS,
    STATEMENT_MIN_NUMERIC_CELLS,
    WEAK_CLASS_DIVERSITY_MAX,
    WEAK_SIG_MAX,
)


_VETO_INDEX: TermIndex | None = None


def _veto_index() -> TermIndex:
    """The veto pass's unified term index over its own lists.
    Every entry is a phrase entry (literal substring); the seat
    and veto class lists are separate kinds, divergences kept."""
    global _VETO_INDEX
    if _VETO_INDEX is None:
        spec = PPE_EVIDENCE_SPECS[PPE_FAMILY]
        entries: list[TermEntry] = []
        entries.extend(TermEntry(t, "core_floor") for t in CORE_FLOOR_TERMS)
        entries.extend(TermEntry(t, "veto_class") for t in CLASS_TERMS)
        entries.append(TermEntry(spec.contra_term, "contra"))
        entries.extend(TermEntry(t, "net_close") for t in spec.net_close_literals)
        entries.append(TermEntry(spec.col1_header_terms[0], "col1_first"))
        entries.append(TermEntry(spec.s3_marker_term, "s3_marker"))
        entries.extend(TermEntry(t, "s3_cost") for t in spec.s3_cost_terms)
        entries.extend(
            TermEntry(t, "head_lit")
            for t in ("balance sheet", "current assets", "cash")
        )
        entries.append(TermEntry("real estate", "real_estate"))
        _VETO_INDEX = TermIndex(entries)
    return _VETO_INDEX


class ClaimStage(NamedTuple):
    """One geometry's pre-gate claim stage: the families
    claiming at the own or context stage, with the scores
    as computed at the own stage."""

    claims: tuple
    scores: dict


def capture_claim_stages(own_results, mid_results):
    """Snapshot the pre-gate claim stage per geometry.

    Presence unions the own claims with the context-stage
    claims; totals stay at the own stage, as priced.
    """
    return tuple(
        ClaimStage(
            claims=tuple(dict.fromkeys((*own.claims, *mid.claims))),
            scores=own.scores,
        )
        for own, mid in zip(own_results, mid_results, strict=True)
    )


def _signature_sum(score) -> float:
    """A score's signature-channel mass (context excluded)."""
    if score is None:
        return 0.0
    return sum(score.by_channel.get(name, 0.0) for name in SIGNATURE_CHANNELS)


def passed_form_test_details(score) -> set:
    """A score's passed form-test evidence details."""
    return {
        entry.detail
        for entry in score.evidence
        if entry.channel == "form_test" and entry.detail.endswith(" passed")
    }


def _form_test_admission_seat(result) -> bool:
    """The claim is a form-test admission seat: group state
    admission, with both form tests passed in its evidence."""
    group = next((g for g in result.groups if g.family == PPE_FAMILY), None)
    if group is None or group.state != "admission":
        return False
    score = result.scores.get(PPE_FAMILY)
    if score is None:
        return False
    return set(ADMISSION_FORM_TEST_DETAILS) <= passed_form_test_details(score)


def _discipline_admission_seat(geometry, result) -> bool:
    """The claim is a discipline-form admission seat: group
    state admission, the discipline form firing."""
    group = next((g for g in result.groups if g.family == PPE_FAMILY), None)
    if group is None or group.state != "admission":
        return False
    return discipline_form_fires(geometry, result.scores.get(PPE_FAMILY))


def _lead_balance_fires(result) -> bool:
    """Zero form/stub mass, prose present, leads balanced."""
    score = result.scores.get(PPE_FAMILY)
    if score is None:
        return False
    channels = score.by_channel
    if channels.get("form_test", 0.0) != 0.0:
        return False
    if channels.get("stub", 0.0) != 0.0:
        return False
    prose = sum(channels.get(name, 0.0) for name in PROSE_CHANNELS)
    leadin = channels.get("leadin", 0.0)
    lead_title = channels.get("lead_title", 0.0)
    if prose <= 0.0 or leadin <= 0.0 or lead_title <= 0.0:
        return False
    return min(leadin, lead_title) / (leadin + lead_title) >= LEAD_BALANCE_MIN


def _context_carried_fires(geometries, results, index, result) -> bool:
    """Own signature empty and context-carried, with a
    signature-earned mate seated in a different section."""
    score = result.scores.get(PPE_FAMILY)
    if score is None:
        return False
    if _signature_sum(score) != 0.0:
        return False
    if score.by_channel.get("context", 0.0) <= 0.0:
        return False
    home = geometries[index].section_item
    for mate_index, mate in enumerate(results):
        if mate_index == index:
            continue
        if _signature_sum(mate.scores.get(PPE_FAMILY)) <= 0.0:
            continue
        if geometries[mate_index].section_item != home:
            return True
    return False


def _class_diversity(geometry) -> int:
    """Distinct PPE asset-class terms across the stubs."""
    text = " || ".join({normalize_text(stub) for stub in geometry.stubs})
    return len(_veto_index().scan(text).get("veto_class", ()))


def discipline_form_fires(geometry, score) -> bool:
    """The geometry carries the PPE discipline form and
    no balance-sheet head (enlarged-set pricing)."""
    if score is None or score.total <= 0.0:
        return False
    index = _veto_index()
    head = [normalize_text(s) for s in geometry.stubs if s.strip()][:8]
    head_lits: set[str] = set()
    for s in head:
        head_lits |= index.scan(s).get("head_lit", frozenset())
    if "balance sheet" in head_lits:
        return False
    if "current assets" in head_lits and "cash" in head_lits:
        return False
    stub_join = " || ".join({normalize_text(s) for s in geometry.stubs})
    head_join = " || ".join({normalize_text(s) for s in geometry.headers})
    grid = normalize_text(geometry.grid_text)
    stub_hits = index.scan(stub_join)
    head_hits = index.scan(head_join)
    grid_hits = index.scan(grid)
    contra = "contra" in stub_hits or "contra" in grid_hits
    classes = len(
        stub_hits.get("veto_class", frozenset())
        | head_hits.get("veto_class", frozenset())
    )
    numeric = (
        geometry.data_rows >= DISCIPLINE_NUMERIC_MIN
        and geometry.numeric_cells >= DISCIPLINE_NUMERIC_MIN
    )
    net = "net_close" in stub_hits or "net_close" in grid_hits
    col1 = ("col1_first" in head_hits or "col1_first" in stub_hits) and contra
    s3 = ("s3_marker" in grid_hits or "s3_cost" in grid_hits) and (
        "real_estate" in grid_hits
    )
    if classes >= DISCIPLINE_CLASS_MIN and (contra or net) and numeric:
        return True
    if col1 and numeric:
        return True
    return (
        s3
        and geometry.data_rows >= DISCIPLINE_S3_NUMERIC_MIN
        and geometry.numeric_cells >= DISCIPLINE_S3_NUMERIC_MIN
    )


def _weak_signature_fires(geometry, result) -> bool:
    """Weak-band signature mass over near-single-class stubs."""
    score = result.scores.get(PPE_FAMILY)
    if score is None:
        return False
    if _signature_sum(score) > WEAK_SIG_MAX:
        return False
    return _class_diversity(geometry) <= WEAK_CLASS_DIVERSITY_MAX


def _coex_lead_fires(result) -> bool:
    """A rival claims the geometry at gate and the PPE
    signature is lead-only (stub, caption, notehead empty)."""
    score = result.scores.get(PPE_FAMILY)
    if score is None:
        return False
    if not any(family != PPE_FAMILY for family in result.claims):
        return False
    channels = score.by_channel
    if channels.get("stub", 0.0) != 0.0:
        return False
    if channels.get("caption", 0.0) != 0.0:
        return False
    if channels.get("notehead", 0.0) != 0.0:
        return False
    return _signature_sum(score) > 0.0


def _statement_form_fires(geometry) -> bool:
    """Statement-length geometry: row and numeric mass."""
    return (
        geometry.data_rows >= STATEMENT_MIN_DATA_ROWS
        and geometry.numeric_cells >= STATEMENT_MIN_NUMERIC_CELLS
    )


def _core_floor_fires(geometry) -> bool:
    """No deep-core term in the table's own text: the claim
    carries no core evidence of its own. A geometry with no
    table text is not evaluable; the floor abstains."""
    text = normalize_text(
        " ".join([*geometry.stubs, *geometry.headers, geometry.grid_text])
    )
    if not text:
        return False
    return "core_floor" not in _veto_index().scan(text)


def _core_band_fires(geometry) -> bool:
    """At most two deep-core terms in the table's own
    text: core evidence present but thin. A geometry with
    no table text is not evaluable; the band abstains."""
    text = normalize_text(
        " ".join([*geometry.stubs, *geometry.headers, geometry.grid_text])
    )
    if not text:
        return False
    return sum(1 for term in CORE_FLOOR_TERMS if term in text) <= CORE_BAND_MAX


def _class_rows(geometry, spec) -> int:
    """Stub rows carrying a seat class or specific term:
    the seat's own class-row count, on the veto surface."""
    terms = (*spec.class_terms, *spec.specific_terms)
    return sum(1 for s in geometry.stubs if any(t in s.lower() for t in terms))


def _class_floor_fires(geometry) -> bool:
    """No class row in the table's stub column: the claim
    carries no class evidence of its own. A geometry with
    no table text is not evaluable; the floor abstains."""
    text = normalize_text(
        " ".join([*geometry.stubs, *geometry.headers, geometry.grid_text])
    )
    if not text:
        return False
    spec = PPE_EVIDENCE_SPECS[PPE_FAMILY]
    return _class_rows(geometry, spec) == 0


def _s3_concur_fires(geometry) -> bool:
    """A Schedule III form seated with under two class
    rows: the seat's concurrence is absent. Under two
    rows the core and column forms cannot fire first,
    so the seat leg's priority is mirrored exactly."""
    spec = PPE_EVIDENCE_SPECS[PPE_FAMILY]
    if _class_rows(geometry, spec) >= 2:
        return False
    all_text = " ".join(
        [*geometry.stubs, *geometry.headers, geometry.grid_text]
    ).lower()
    if spec.s3_marker_term not in all_text:
        return False
    if spec.contra_term not in all_text:
        return False
    if not any(term in all_text for term in spec.s3_cost_terms):
        return False
    if _class_rows(geometry, spec) == 1:
        header = " ".join(geometry.headers).lower()
        if all(term in header for term in spec.col1_header_terms):
            return False
    return True


def _fired_legs(geometries, results, stages, index):
    """Every priced leg firing on one PPE-claimed geometry."""
    geometry = geometries[index]
    result = results[index]
    legs = []
    if _lead_balance_fires(result):
        legs.append(LEG_LEAD_BALANCE)
    if _context_carried_fires(geometries, results, index, result):
        legs.append(LEG_CONTEXT_CARRIED)
    # The precision packet's legs skip an admission seat
    # whose form earned the claim: form-test pair or the
    # discipline form, not the veto, earned it.
    if not _form_test_admission_seat(result) and not _discipline_admission_seat(
        geometry, result
    ):
        if _weak_signature_fires(geometry, result):
            legs.append(LEG_WEAK_SIGNATURE)
        if _coex_lead_fires(result):
            legs.append(LEG_COEX_LEAD)
        if _statement_form_fires(geometry):
            legs.append(LEG_STATEMENT_FORM)
    # The core floor is a claim condition, not a packet
    # leg: it applies to admission seats too, whose form
    # legs carry core terms by construction.
    if _core_floor_fires(geometry):
        legs.append(LEG_CORE_FLOOR)
    if _core_band_fires(geometry):
        legs.append(LEG_CORE_BAND)
    # The class floor and the s3 concurrence are claim
    # conditions beside them: no class row at all, or a
    # Schedule III form seated without concurrence.
    if _class_floor_fires(geometry):
        legs.append(LEG_CLASS_FLOOR)
    if _s3_concur_fires(geometry):
        legs.append(LEG_S3_CONCUR)
    return tuple(legs)


def apply_ppe_vetoes(geometries, results, stages):
    """Final pass: remove PPE claims firing any priced leg.

    Firings read the input results and the captured claim
    stages only, so removals never change another firing.
    """
    from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_scoring import (
        ClaimEvidence,
        CompetitionResult,
        FamilyScore,
    )

    fired = {
        index: legs
        for index, result in enumerate(results)
        if PPE_FAMILY in result.claims
        and (legs := _fired_legs(geometries, results, stages, index))
    }
    if not fired:
        return list(results)
    out = []
    for index, result in enumerate(results):
        legs = fired.get(index)
        if legs is None:
            out.append(result)
            continue
        scores = dict(result.scores)
        score = scores.get(PPE_FAMILY)
        if score is not None:
            detail = "ppe veto: " + ", ".join(legs)
            scores[PPE_FAMILY] = FamilyScore(
                score.family,
                score.total,
                dict(score.by_channel),
                score.evidence + (ClaimEvidence("gate", detail, 0.0),),
            )
        out.append(
            CompetitionResult(
                claims=tuple(f for f in result.claims if f != PPE_FAMILY),
                contested=tuple(f for f in result.contested if f != PPE_FAMILY),
                scores=scores,
                foreign_explained=result.foreign_explained,
                groups=tuple(g for g in result.groups if g.family != PPE_FAMILY),
            )
        )
    return out

"""The ASC 815 tag set: firing forms over host geometries."""

from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_text import (
    GeometryText,
)
from edgar_sec.engine.tables.extraction.tags.derivatives_tags import (
    ALL_TAGS,
    tag_geometry,
)


def _geometry(stub: str, caption: str = "", leadin: str = "") -> GeometryText:
    return GeometryText(caption=caption, leadin=leadin, stubs=(stub,))


def test_tag_set_of_record_is_21_tags_over_five_axes():
    assert len(ALL_TAGS) == 21
    assert len(set(ALL_TAGS)) == 21


def test_no_signature_no_tagging():
    assert tag_geometry(_geometry("accounts receivable, net"), None) is None


def test_designation_stated_is_extracted():
    tagging = tag_geometry(
        _geometry(
            "derivative instruments designated as cash flow hedges",
            caption="derivative instruments",
        ),
        "balance_sheet",
    )
    assert tagging is not None
    assert tagging.designation == ("desig-cash-flow-hedge",)
    assert "effect-through-aoci-oci" in tagging.tags
    assert "bs-at-fair-value" in tagging.tags


def test_designation_not_stated_is_carried_as_absence():
    tagging = tag_geometry(
        _geometry("derivative assets at fair value", caption="derivatives"),
        None,
    )
    assert tagging is not None
    assert tagging.designation == ()
    assert "bs-derivative-asset" in tagging.tags


def test_hedging_without_type_is_not_stated():
    tagging = tag_geometry(
        _geometry("hedging derivative instruments, notional amount"),
        None,
    )
    assert tagging is not None
    assert tagging.designation == ("desig-hedging-type-not-stated",)
    assert "disclosure-notional-volume" in tagging.tags


def test_fx_fires_on_vocabulary_and_extracts_currency_values():
    tagging = tag_geometry(
        _geometry(
            "foreign currency forward contracts in japanese yen and euros",
            caption="derivative instruments",
        ),
        None,
    )
    assert tagging is not None
    assert tagging.fx_fired
    assert tagging.fx_currencies == ("EUR", "JPY")


def test_generic_name_fires_with_class_unassigned():
    tagging = tag_geometry(_geometry("swap agreement notional amounts"), None)
    assert tagging is not None
    assert tagging.generic
    assert tagging.risk_classes == ()


def test_risk_class_classifies_within_the_fired_set():
    tagging = tag_geometry(
        _geometry("interest rate swap agreements, notional amount"), None
    )
    assert tagging is not None
    assert tagging.risk_classes == ("IR",)
    assert "interest rate swap" in tagging.risk_underlyings
    assert not tagging.generic


def test_unenumerated_currency_descriptor_fires_fx():
    tagging = tag_geometry(
        _geometry(
            "norwegian krone options and danish krone forwards, notional",
            caption="derivative instruments",
        ),
        None,
    )
    assert tagging is not None
    assert tagging.fx_fired
    assert "norwegian krone" in tagging.fx_currencies
    assert "danish krone" in tagging.fx_currencies


def test_bare_unsafe_unit_never_fires():
    tagging = tag_geometry(
        _geometry("derivative contracts denominated in yen, notional"), None
    )
    assert tagging is not None
    assert tagging.fx_currencies == ()


def test_crypto_is_its_own_class_and_never_fx():
    tagging = tag_geometry(
        _geometry("bitcoin futures and digital currency options, notional"),
        None,
    )
    assert tagging is not None
    assert tagging.risk_classes == ("CRYPTO",)
    assert not tagging.fx_fired
    assert tagging.fx_currencies == ()


def test_candidate_name_never_hard_assigns():
    tagging = tag_geometry(
        _geometry("total return swaps, notional amount", caption="derivatives"),
        None,
    )
    assert tagging is not None
    assert tagging.risk_classes == ()
    assert set(tagging.candidate_classes) == {"EQ", "CR", "IR"}
    assert tagging.generic


def test_candidate_resolved_by_the_tables_own_content():
    tagging = tag_geometry(
        _geometry(
            "cross-currency swaps hedging foreign currency debt and "
            "interest rate exposure, notional amount",
            caption="derivative instruments",
        ),
        None,
    )
    assert tagging is not None
    assert tagging.risk_classes == ("IR", "FX")
    assert tagging.candidate_classes == ()


def test_note_prose_context_is_on_the_firing_surface():
    geometry = GeometryText(
        caption="other assets",
        stubs=("prepaid expenses",),
        leadin="the company uses interest rate swap agreements to hedge",
    )
    tagging = tag_geometry(geometry, None)
    assert tagging is not None
    assert tagging.risk_classes == ("IR",)


def test_fx_presence_alone_never_fires():
    tagging = tag_geometry(
        _geometry(
            "derivative exposure in euros, japanese yen and british pounds",
            caption="derivatives",
        ),
        None,
    )
    assert tagging is not None
    assert not tagging.fx_fired
    assert tagging.fx_currencies == ()

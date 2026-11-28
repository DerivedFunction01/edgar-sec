"""The ASC 815 derivatives tag set: an overlay over host tables.

Tags fire on a geometry's stub/caption/lead text under the DSIG
content gate; the host family's claim is the family input. FX is a
value-class inside the set, per the form of record.
"""

from __future__ import annotations

from dataclasses import dataclass

from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_text import (
    GeometryText,
)
from edgar_sec.engine.tables.extraction.core.text.normalize import normalize_text

DESIGNATION_TAGS = (
    "desig-cash-flow-hedge",
    "desig-fair-value-hedge",
    "desig-net-investment-hedge",
    "desig-undesignated",
    "desig-hedging-type-not-stated",
)
BALANCE_SHEET_TAGS = (
    "bs-derivative-asset",
    "bs-derivative-liability",
    "bs-at-fair-value",
    "bs-offsetting-net-presentation",
    "bs-offsetting-gross-not-offset-disclosure",
)
EFFECT_TAGS = (
    "effect-through-earnings",
    "effect-through-aoci-oci",
    "effect-aoci-reclassification-to-earnings",
    "effect-cta-net-investment",
)
DISCLOSURE_TAGS = (
    "disclosure-notional-volume",
    "disclosure-fair-value-by-balance-sheet-location",
    "disclosure-gain-loss-by-location",
    "disclosure-objective-strategy-by-underlying-risk",
    "disclosure-credit-risk-contingent-features",
    "disclosure-seller-of-credit-protection",
)
BOUNDARY_TAGS = ("boundary-embedded-derivative-bifurcation",)
TAG_AXES = {
    "designation": DESIGNATION_TAGS,
    "balance_sheet": BALANCE_SHEET_TAGS,
    "effect": EFFECT_TAGS,
    "disclosure": DISCLOSURE_TAGS,
    "boundary": BOUNDARY_TAGS,
}
ALL_TAGS = tuple(tag for axis in TAG_AXES.values() for tag in axis)

# FX value-class (form of record): fires on FX-class instrument
# vocabulary; currencies present are extracted as the tag's values.
FX_VOCAB = (
    "foreign exchange forward",
    "foreign currency forward",
    "fx forward",
    "foreign exchange contract",
    "foreign currency contract",
    "foreign exchange swap",
    "foreign currency swap",
    "currency swap",
    "cross-currency swap",
    "cross currency swap",
    "non-deliverable forward",
    "nondeliverable forward",
    "foreign exchange futures",
    "foreign currency futures",
    "foreign exchange option",
    "foreign currency option",
    "currency forward",
    "currency option",
    "currency futures",
    "currency contract",
)
CURRENCIES = {
    "EUR": ("euro", "euros", "eur"),
    "GBP": ("british pound", "pounds sterling", "pound sterling", "gbp"),
    "JPY": ("japanese yen", "yen", "jpy"),
    "CHF": ("swiss franc", "chf"),
    "CAD": ("canadian dollar", "cad"),
    "AUD": ("australian dollar", "aud"),
    "CNY": ("chinese yuan", "yuan", "renminbi", "cny"),
    "MXN": ("mexican peso", "mxn"),
    "BRL": ("brazilian real", "brl"),
    "INR": ("indian rupee", "inr"),
    "KRW": ("korean won", "krw"),
    "SEK": ("swedish krona", "sek"),
    "NOK": ("norwegian krone", "nok"),
    "DKK": ("danish krone", "dkk"),
    "PLN": ("polish zloty", "pln"),
    "ZAR": ("south african rand", "zar"),
    "USD": ("u.s. dollar", "us dollar", "usd"),
}


# Instrument vocabulary of record, sourced from the acct-cik
# derivative regex system and reconciled against the priced set
# (divergences named in the plan bundle). Class vocabularies fire
# stage two, within the derivatives-fired set (scope binding).
CLASS_VOCAB = {
    "IR": (
        "interest rate swap",
        "interest rate cap",
        "interest rate floor",
        "interest rate collar",
        "interest rate swaption",
        "interest rate forward",
        "interest rate option",
        "interest rate lock",
        "interest rate contract",
        "interest rate agreement",
        "interest rate protection agreement",
        "treasury lock",
    ),
    "CP": (
        "commodity swap",
        "commodity forward",
        "commodity futures",
        "commodity option",
        "commodity contract",
    ),
    "CR": (
        "credit default swap",
        "credit swap",
        "credit derivative",
        "total return swap",
    ),
    "EQ": (
        "equity swap",
        "equity forward",
        "equity option",
        "equity contract",
        "equity derivative",
    ),
    "OTHER": (
        "weather derivative",
        "weather swap",
        "inflation swap",
        "inflation derivative",
        "emission derivative",
        "longevity swap",
        "catastrophe swap",
    ),
}
GENERIC_VOCAB = (
    "swap agreement",
    "swap contract",
    "swap arrangement",
    "derivative contract",
    "derivative instrument",
    "derivative agreement",
    "derivative arrangement",
    "hedging instrument",
    "interest exchange contract",
)
RISK_CLASS_ORDER = ("IR", "FX", "CP", "CR", "EQ", "OTHER")


@dataclass(frozen=True)
class DerivativesTagging:
    """One geometry's tag assignment under the ASC 815 set."""

    tags: tuple[str, ...]
    designation: tuple[str, ...]
    fx_fired: bool
    fx_currencies: tuple[str, ...]
    risk_classes: tuple[str, ...]
    risk_underlyings: tuple[str, ...]
    generic: bool


def _has_signature(text: str) -> bool:
    """Stage one: the derivatives tag's firing vocabulary."""
    if (
        "derivative" in text
        or "interest rate swap" in text
        or "notional amount" in text
        or "forward contract" in text
        or "futures contract" in text
    ):
        return True
    if any(v in text for v in GENERIC_VOCAB):
        return True
    return any(
        phrase in text
        for phrases in CLASS_VOCAB.values()
        for phrase in phrases
    )


def tag_text(text: str) -> str:
    """The tagger's window: stub, caption, and lead text, normalized."""
    return normalize_text(text)


def tag_geometry(
    geometry: GeometryText, host_family: str | None
) -> DerivativesTagging | None:
    """Assign the ASC 815 tags over one host geometry, or None.

    The firing surface is the table's text plus its note-prose
    context; the host family's claim is the family input.
    """
    text = tag_text(
        " ".join(
            (
                geometry.stub_text,
                geometry.caption,
                geometry.leadin,
                geometry.lead,
                geometry.notehead,
                geometry.prose_after,
            )
        )
    )
    if not _has_signature(text):
        return None
    fam = host_family or "none"
    tags: list[str] = []
    cf = (
        "cash flow hedge" in text
        or "cash-flow hedge" in text
        or "cash flow hedging" in text
    )
    fv_h = "fair value hedge" in text or "fair value hedging" in text
    ni = "net investment hedge" in text or "net investment hedging" in text
    und = any(
        p in text
        for p in (
            "not designated",
            "non-designated",
            "non designated",
            "undesignated",
            "do not designate",
            "does not designate",
            "not qualify for hedge",
            "not designated as hedging",
        )
    )
    if cf:
        tags.append("desig-cash-flow-hedge")
    if fv_h:
        tags.append("desig-fair-value-hedge")
    if ni:
        tags.append("desig-net-investment-hedge")
    if und:
        tags.append("desig-undesignated")
    if not (cf or fv_h or ni or und) and "hedg" in text:
        tags.append("desig-hedging-type-not-stated")
    if "derivative asset" in text:
        tags.append("bs-derivative-asset")
    if "derivative liabilit" in text:
        tags.append("bs-derivative-liability")
    if (
        fam in ("balance_sheet", "fair_value")
        or "derivative asset" in text
        or "derivative liabilit" in text
        or ("at fair value" in text and "derivative" in text)
    ):
        tags.append("bs-at-fair-value")
    if any(p in text for p in ("master netting", "netting arrangement", "offsetting")):
        tags.append("bs-offsetting-net-presentation")
    if "not offset" in text or "gross amounts" in text:
        tags.append("bs-offsetting-gross-not-offset-disclosure")
    instr = (
        "derivative" in text
        or "interest rate swap" in text
        or "futures contract" in text
        or "forward contract" in text
    )
    if fam == "income_statement" or (("gain" in text or "loss" in text) and instr):
        tags.append("effect-through-earnings")
    if (
        fam in ("aoci", "aoci_rollforward", "comprehensive_income")
        or cf
        or ("other comprehensive" in text and ("hedg" in text or "derivative" in text))
        or ("accumulated other comprehensive" in text and "hedg" in text)
    ):
        tags.append("effect-through-aoci-oci")
    if "reclassif" in text and (
        "aoci" in text
        or "comprehensive" in text
        or "hedg" in text
        or "derivative" in text
        or "accumulated other" in text
    ):
        tags.append("effect-aoci-reclassification-to-earnings")
    if (
        ni
        or "foreign currency hedge" in text
        or "hedge of a net investment" in text
        or "hedges of net investment" in text
    ):
        tags.append("effect-cta-net-investment")
    if "notional" in text:
        tags.append("disclosure-notional-volume")
    if "derivative asset" in text or "derivative liabilit" in text:
        tags.append("disclosure-fair-value-by-balance-sheet-location")
    if ("gain" in text or "loss" in text) and (
        "derivative" in text or "hedg" in text or instr
    ):
        tags.append("disclosure-gain-loss-by-location")
    if any(
        p in text
        for p in (
            "interest rate risk",
            "foreign currency risk",
            "foreign exchange risk",
            "commodity price risk",
            "credit risk",
            "price risk",
            "risk management",
        )
    ) and ("derivative" in text or "hedg" in text or "swap" in text):
        tags.append("disclosure-objective-strategy-by-underlying-risk")
    if (
        "contingent feature" in text
        or "credit-risk-related contingent" in text
        or "credit risk-related contingent" in text
        or ("net liability position" in text and "derivative" in text)
        or ("downgrade" in text and "derivative" in text)
    ):
        tags.append("disclosure-credit-risk-contingent-features")
    if (
        "credit default swap" in text
        or "protection written" in text
        or "sold protection" in text
    ):
        tags.append("disclosure-seller-of-credit-protection")
    if "embedded derivative" in text or "bifurcat" in text:
        tags.append("boundary-embedded-derivative-bifurcation")
    fx_fired = any(v in text for v in FX_VOCAB)
    fx_currencies = tuple(
        code
        for code, names in CURRENCIES.items()
        if any(name in text for name in names)
    )
    # Stage two (scope binding): risk classes classify within the
    # fired set only. A table fired by class-free instrument names
    # with no class vocabulary is generic: the class stays
    # unassigned, never forced into one.
    underlyings: list[str] = []
    classes: list[str] = []
    for code in RISK_CLASS_ORDER:
        phrases = FX_VOCAB if code == "FX" else CLASS_VOCAB[code]
        hits = [p for p in phrases if p in text]
        if hits:
            classes.append(code)
            underlyings.extend(hits)
    instrument_fired = bool(classes) or any(v in text for v in GENERIC_VOCAB)
    return DerivativesTagging(
        tags=tuple(tags),
        designation=tuple(t for t in tags if t.startswith("desig-")),
        fx_fired=fx_fired,
        fx_currencies=fx_currencies if fx_fired else (),
        risk_classes=tuple(classes),
        risk_underlyings=tuple(underlyings),
        generic=instrument_fired and not classes,
    )

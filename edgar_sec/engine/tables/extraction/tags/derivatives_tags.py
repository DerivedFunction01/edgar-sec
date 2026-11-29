"""The ASC 815 derivatives tag set: an overlay over host tables.

Tags fire on a geometry's stub/caption/lead text under the DSIG
content gate; the host family's claim is the family input. FX is a
value-class inside the set, per the form of record.
"""

from __future__ import annotations

import re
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
# Value splits of the objective-strategy tag, in its priced
# phrase-triggered form: the class phrases the tag's own firing set
# distinguishes. "price risk" fires the tag unsplit (its split
# phrases priced at zero); "other risks" likewise priced at zero
# and not carried. STRATEGY is the risk-management value.
STRATEGY_SPLITS = {
    "IR": ("interest rate risk",),
    "FX": ("foreign currency risk", "foreign exchange risk"),
    "CP": ("commodity price risk",),
    "CR": ("credit risk",),
    "STRATEGY": ("risk management",),
}
# The IR anchor-gate candidate form, priced on both programmes'
# populations: anchors earn as gates on the carrier ("interest
# rate" with a swap in window), never as a union.
ANCHOR_GATE_ANCHORS = ("designated", "notional", "fair value")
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
    # acct-cik fx_regex strict exchange compounds; bare "exchange"
    # stays fenced out of FX — the interest case belongs to IR.
    "currency exchange agreement",
    "foreign currency exchange swap",
)
FX_CONTENT_SIGNALS = ("foreign currency", "foreign exchange", "exchange rate")
# The currency descriptor slot is open (owner rule): a descriptor
# or ISO pair in the derivative-base construction fires FX even for
# an unenumerated currency; bare unsafe units never fire alone.
UNSAFE_BARE_UNITS = ("dollar", "dollars", "pound", "pounds", "yen", "won", "real")
UNIT_WORDS = UNSAFE_BARE_UNITS + (
    "franc",
    "francs",
    "kroner",
    "krona",
    "krone",
    "zloty",
    "rupee",
    "rupees",
    "peso",
    "pesos",
    "ringgit",
    "dinar",
    "dinars",
    "rial",
    "rials",
    "shekel",
    "shekels",
    "euro",
    "euros",
    "ruble",
    "rubles",
)
_DESCRIPTOR_STOPS = frozenset(
    ("the", "a", "an", "in", "of", "on", "and", "or", "to", "per", "its", "with")
)
_INSTRUMENT_BASES = (
    "swap",
    "forward",
    "futures",
    "option",
    "contract",
    "collar",
    "swaption",
)
# fx_regex fences its currency compounds away from the crypto-side
# descriptors: "digital currency option" is crypto, never FX.
_FX_FENCE = ("digital", "virtual", "crypto", "single")


def _fx_phrase_counts(phrase: str, text: str) -> bool:
    """Whether an FX phrase fires, with the crypto fence applied to
    the bare "currency <base>" compounds."""
    start = 0
    while True:
        idx = text.find(phrase, start)
        if idx < 0:
            return False
        if phrase.startswith("currency "):
            before = text[:idx].rstrip().rsplit(" ", 1)[-1]
            if before in _FX_FENCE:
                start = idx + 1
                continue
        return True


def _fx_vocab_hit(text: str) -> bool:
    return any(_fx_phrase_counts(p, text) for p in FX_VOCAB)


_PAIR_RE = re.compile(r"\b([a-z]{3})/([a-z]{3})\b")
_DESCRIPTOR_RE = re.compile(rf"\b([a-z]+)\s+({'|'.join(UNIT_WORDS)})\b")


def _fx_descriptor_values(text: str) -> tuple[str, ...]:
    """Currency values beyond the enumerated set: ISO pairs and
    adjective + unit descriptors, in text order."""
    values: list[str] = []
    for m in _PAIR_RE.finditer(text):
        for code in (m.group(1).upper(), m.group(2).upper()):
            if code not in values:
                values.append(code)
    for m in _DESCRIPTOR_RE.finditer(text):
        adjective, unit = m.group(1), m.group(2)
        if adjective in _DESCRIPTOR_STOPS or adjective in UNIT_WORDS:
            continue
        phrase = f"{adjective} {unit}"
        if phrase not in values:
            values.append(phrase)
    return tuple(values)


CURRENCIES = {
    "EUR": ("euro", "euros", "eur"),
    "GBP": ("british pound", "pounds sterling", "pound sterling", "gbp"),
    "JPY": ("japanese yen", "jpy"),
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


# Instrument vocabulary of record (acct-cik, reconciled in the
# plan bundle). Tied names assign their class; candidate names
# never hard-assign — the table's own content decides.
TIED_VOCAB = {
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
        # acct-cik ir_regex: "interest(?:[ -]rate)?[- ]exchange" is an
        # IR term in its own right; the suffixed forms (contract,
        # agreement) fire through the base form as substring.
        "interest exchange",
        "interest rate exchange",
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
    # Crypto is its own class (acct-cik crypto_regex): core prefix +
    # derivative base compounds and the explicit instruments. Rare.
    # Disjoint from FX by construction in the source — a "digital
    # currency" phrase is crypto-side, never an FX descriptor.
    "CRYPTO": (
        "bitcoin futures",
        "bitcoin future",
        "bitcoin option",
        "bitcoin options",
        "bitcoin swap",
        "bitcoin contract",
        "ethereum futures",
        "ether futures",
        "crypto derivative",
        "crypto derivatives",
        "cryptocurrency derivative",
        "crypto option",
        "crypto options",
        "crypto futures",
        "crypto future",
        "crypto swap",
        "crypto contract",
        "crypto forward",
        "digital asset derivative",
        "digital asset futures",
        "stablecoin derivative",
    ),
}
CANDIDATE_VOCAB = {
    "cross-currency swap": ("FX", "IR"),
    "cross currency swap": ("FX", "IR"),
    "cross-currency basis swap": ("FX", "IR"),
    "cross currency basis swap": ("FX", "IR"),
    "total return swap": ("EQ", "CR", "IR"),
    "power reverse dual currency": ("FX", "IR"),
    "prdc note": ("FX", "IR"),
    "prdc swap": ("FX", "IR"),
    "target accrual redemption": ("FX", "IR"),
    "range accrual": ("FX", "IR"),
    "cdx swap": ("CR", "IR"),
    "cds index": ("CR", "IR"),
    "credit default swap index": ("CR", "IR"),
    "credit default swap tranche": ("CR", "IR"),
    "convertible note": ("EQ", "CR", "IR"),
    "structured note": ("EQ", "CR", "IR"),
    "hybrid note": ("EQ", "CR", "IR"),
    "hybrid instrument": ("EQ", "CR", "IR"),
}
QUANTO = "quanto"
# Crypto strict form: a core term in the derivative-base
# construction fires the class, beyond the explicit instruments.
CRYPTO_CORES = (
    "crypto",
    "cryptocurrency",
    "bitcoin",
    "ethereum",
    "digital asset",
    "digital assets",
    "virtual currency",
    "digital currency",
    "stablecoin",
    "stablecoins",
)
CONTENT_SIGNALS = {
    "IR": (
        "interest rate",
        "treasury",
        "libor",
        "sofr",
        "euribor",
        "yield curve",
    ),
    "CP": (
        "commodity",
        "crude oil",
        "natural gas",
        "electricity",
        "gold",
        "silver",
        "corn",
        "wheat",
    ),
    "CR": ("credit", "reference entity", "reference obligation", "default"),
    "EQ": (
        "equity",
        "common stock",
        "share price",
        "stock price",
        "s&p",
        "nasdaq",
        "russell",
    ),
    "OTHER": (),
    "CRYPTO": (),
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
)
RISK_CLASS_ORDER = ("IR", "FX", "CP", "CR", "EQ", "OTHER", "CRYPTO")


@dataclass(frozen=True)
class DerivativesTagging:
    """One geometry's tag assignment under the ASC 815 set."""

    tags: tuple[str, ...]
    designation: tuple[str, ...]
    fx_fired: bool
    fx_currencies: tuple[str, ...]
    risk_classes: tuple[str, ...]
    risk_underlyings: tuple[str, ...]
    candidate_classes: tuple[str, ...]
    generic: bool
    strategy_values: tuple[str, ...]
    ir_anchor_gate: int | None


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
    if any(p in text for p in CANDIDATE_VOCAB) or QUANTO in text:
        return True
    if any(c in text for c in CRYPTO_CORES) and any(
        b in text for b in _INSTRUMENT_BASES + ("hedge",)
    ):
        return True
    return any(phrase in text for phrases in TIED_VOCAB.values() for phrase in phrases)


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
    fx_fired = _fx_vocab_hit(text)
    enumerated = tuple(
        code
        for code, names in CURRENCIES.items()
        if any(name in text for name in names)
    )
    _enumerated_names = {n for names in CURRENCIES.values() for n in names}
    raw_descriptors = _fx_descriptor_values(text)
    descriptors = tuple(v for v in raw_descriptors if v not in _enumerated_names)
    if not fx_fired and raw_descriptors and any(b in text for b in _INSTRUMENT_BASES):
        fx_fired = True
    fx_currencies = tuple(dict.fromkeys(enumerated + descriptors)) if fx_fired else ()
    # Stage two (scope binding + design rule): risk classes classify
    # within the fired set only. Tied names assign their class;
    # candidate names are decided by the underlyings the table's own
    # content names, and stay unassigned where content is silent.
    underlyings: list[str] = []
    classes: list[str] = []
    for code in RISK_CLASS_ORDER:
        phrases = FX_VOCAB if code == "FX" else TIED_VOCAB[code]
        if code == "FX":
            hits = [p for p in phrases if _fx_phrase_counts(p, text)]
        else:
            hits = [p for p in phrases if p in text]
        if code == "FX" and fx_fired and not hits:
            hits = list(descriptors)
        if code == "CRYPTO" and not hits:
            cores = [c for c in CRYPTO_CORES if c in text]
            if cores and any(b in text for b in _INSTRUMENT_BASES + ("hedge",)):
                hits = cores
        if hits:
            classes.append(code)
            underlyings.extend(hits)
    candidates: list[str] = []
    for phrase, codes in CANDIDATE_VOCAB.items():
        if phrase in text:
            underlyings.append(phrase)
            for code in codes:
                if code not in candidates:
                    candidates.append(code)
    quanto = QUANTO in text
    if quanto:
        underlyings.append(QUANTO)
        for code in RISK_CLASS_ORDER:
            if code not in candidates:
                candidates.append(code)
    content: set[str] = set()
    for code, signals in CONTENT_SIGNALS.items():
        if any(s in text for s in signals):
            content.add(code)
    if fx_currencies or any(s in text for s in FX_CONTENT_SIGNALS):
        content.add("FX")
    resolved = [c for c in candidates if c in content and c not in classes]
    classes.extend(resolved)
    if quanto and resolved and "FX" not in classes:
        classes.append("FX")
    unresolved = tuple(
        c for c in RISK_CLASS_ORDER if c in candidates and c not in classes
    )
    classes = [c for c in RISK_CLASS_ORDER if c in classes]
    instrument_fired = (
        bool(classes) or bool(candidates) or any(v in text for v in GENERIC_VOCAB)
    )
    strategy_values: tuple[str, ...] = ()
    if "disclosure-objective-strategy-by-underlying-risk" in tags:
        strategy_values = tuple(
            code
            for code, phrases in STRATEGY_SPLITS.items()
            if any(p in text for p in phrases)
        )
    ir_anchor_gate: int | None = None
    if "interest rate" in text and "swap" in text:
        ir_anchor_gate = sum(1 for a in ANCHOR_GATE_ANCHORS if a in text)
    return DerivativesTagging(
        tags=tuple(tags),
        designation=tuple(t for t in tags if t.startswith("desig-")),
        fx_fired=fx_fired,
        fx_currencies=fx_currencies if fx_fired else (),
        risk_classes=tuple(classes),
        risk_underlyings=tuple(underlyings),
        candidate_classes=unresolved,
        generic=instrument_fired and not classes,
        strategy_values=strategy_values,
        ir_anchor_gate=ir_anchor_gate,
    )

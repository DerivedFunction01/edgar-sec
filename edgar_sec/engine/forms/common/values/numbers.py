"""Financial magnitude and unit-scale parsing with anti-coincidence guardrails.
Spaced-thousands healing is one behaviour shared by the extract and normalize
paths: it removes spaces/commas only, preserves the printed digits exactly,
and applies only on a schema-shape fullmatch. Partial consumption is refused."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from functools import lru_cache, partial
import re

from edgar_sec.domain.forms.common.missing_values import COMMON_NUMERIC_NULL_POLICY
from edgar_sec.domain.world.currencies import SINGLE_CHARACTER_SYMBOL_CLASS
from edgar_sec.engine.tables.numeric_cells import CURRENCY_TOKEN_RE
from edgar_sec.foundation.regex.builder import build_alternation

NUMERIC_TOKEN_RE = re.compile(
    rf"^\s*\(?\s*(?:{CURRENCY_TOKEN_RE.pattern})?\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:{CURRENCY_TOKEN_RE.pattern})?\s*\)?\b"
)
_PUNCT_STRIP_RE = re.compile(rf"[,\s]|(?:{CURRENCY_TOKEN_RE.pattern})")
_PREFIXES = ("up to", "approx.", "approx")
_SCALE_MULTIPLIERS: dict[str, int] = {
    "k": 1_000,
    "thousand": 1_000,
    "thousands": 1_000,
    "m": 1_000_000,
    "mm": 1_000_000,
    "million": 1_000_000,
    "millions": 1_000_000,
    "b": 1_000_000_000,
    "billion": 1_000_000_000,
    "billions": 1_000_000_000,
}

_SCALE_ALT = build_alternation(tuple(_SCALE_MULTIPLIERS.keys()))

# The scaled-numeric grammar admits the substrate's homed
# single-character currency symbol class (domain.world); it does
# not derive a class of its own.
_SCALED_NUMERIC_RE = re.compile(
    rf"^\s*([{SINGLE_CHARACTER_SYMBOL_CLASS}]?)\s*([\d,]+(?:\.\d+)?)\s*({_SCALE_ALT})?\s*$",
    re.IGNORECASE,
)
_SCHEMA_DECIMAL_RE = re.compile(
    r"^[+-]?(?:(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$"
)
_SCHEMA_INTEGER_RE = re.compile(r"^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)$")
_SCHEMA_NUMERIC_TOKEN_RE = re.compile(r"(?<![\w.])([+-]?[0-9][0-9,]*(?:\.[0-9]+)?)")
_SPACED_THOUSANDS_SEPARATOR_RE = re.compile(r"(?<=\d),\s+(?=\d{3}(?:\D|$))")
_DIGIT_SPACE_RE = re.compile(r"(?<=\d)\s+(?=\d)")
_DIGITS_ONLY_RE = re.compile(r"[^0-9]")
_SCHEMA_UNIT_SUFFIX_ALT = build_alternation(
    (
        "shares of common stock",
        "shares of common",
        "class a ordinary shares",
        "class b ordinary shares",
        "class c ordinary shares",
        "class a common stock",
        "class b common stock",
        "class c common stock",
        "class a shares",
        "class b shares",
        "class c shares",
        "ordinary shares",
        "ordinary share",
        "common shares",
        "common stock",
        "shares",
        "share",
        "shs",
        "sh",
        "units",
        "unit",
    )
)
_SCHEMA_UNIT_SUFFIX_RE = re.compile(rf"(?i)\s*(?:{_SCHEMA_UNIT_SUFFIX_ALT})\.?$")


def strip_unit_suffix(text: str) -> str:
    """Strip common share and unit suffixes from text."""
    return _SCHEMA_UNIT_SUFFIX_RE.sub("", text).strip()


_SCHEMA_CURRENCY_RE = re.compile(CURRENCY_TOKEN_RE.pattern)
_PERCENT_TAIL_ALT = build_alternation(
    (
        r"[\d,\s\-]+",
        r"refer\s+to.*",
        r"\([^)]*\)",
        r"\[[^\]]*\]",
        r"see\s+.*",
    ),
    auto_escape=False,
    compact=False,
)
SCHEMA_PERCENT_RE = re.compile(
    rf"(?i)(?:%|\s+percent)(?:\s*(?:{_PERCENT_TAIL_ALT}))?\s*$"
)
_SCHEMA_TRAILING_MARKS_RE = re.compile(r"[*†‡.;+\-]+\s*$")
_SCHEMA_LEADING_MARKS_RE = re.compile(r"^(?:\[[*†‡\s]+\]|[*†‡\s]+)\s*")
_SCHEMA_SUB_BULLET_RE = re.compile(
    r"^(?:\[[*†‡\s]+\]|[*†‡\s]+)*(?:\([A-Za-z0-9]+\)|\[[A-Za-z0-9]+\])\s*"
)
_SCHEMA_LEADING_PUNCT_RE = re.compile(r"^[\s;:,\u2013]+|^\s*-(?!\d)")
_SCHEMA_ENTITY_PREFIX_RE = re.compile(r"^[^\d\n]{2,80}\s*[:\-–]\s*(?=[+-]?\d)")
_EUROPEAN_COMMA_DECIMAL_RE = re.compile(r"\d+,\d{1,2}$")
_ZERO_DASHES_ALT = build_alternation(
    ("-0-", r"-+", r"[—–]"), auto_escape=False, compact=False
)
_SCHEMA_ZERO_DASHES_RE = re.compile(rf"^(?:{_ZERO_DASHES_ALT})$")
_SCHEMA_FOOTNOTE_LABEL_ALT = build_alternation(
    (r"ITEM\s+\d+[A-Z]?", r"\d+", r"[A-Z]"),
    auto_escape=False,
    compact=False,
)
_SCHEMA_FOOTNOTE_REF_ALT = build_alternation(
    (
        rf"\(\s*(?:{_SCHEMA_FOOTNOTE_LABEL_ALT})\s*\)",
        r"\[\s*(?:\d+|[A-Z])\s*\]",
        r"/\s*\d+\s*/",
    ),
    auto_escape=False,
    compact=False,
)
_SCHEMA_FOOTNOTES_RE = re.compile(rf"(?i)(?:\s*(?:{_SCHEMA_FOOTNOTE_REF_ALT}))+\s*$")
_SEE_TARGETS_ALT = build_alternation(
    (
        "items",
        "item",
        "footnotes",
        "footnote",
        "notes",
        "note",
        "exhibit",
        "instructions",
        "instruction",
        "remarks",
        "remark",
        "attached",
        "responses",
        "response",
        "rows",
        "row",
        "lines",
        "line",
        "boxes",
        "box",
        "cover",
        "table",
    ),
    auto_escape=True,
    compact=True,
)
_INCLUDES_TARGETS_ALT = build_alternation(
    ("shares", "options", "warrants"),
    auto_escape=True,
    compact=True,
)
_SCHEMA_DISCLAIMER_ALT = build_alternation(
    (
        r"beneficial\s+ownership\s+disclaimed",
        r"disclaimed\s+pursuant\s+to",
        r"disclaims\s+beneficial\s+ownership",
        r"pursuant\s+to\s+rule\s+13d-[34]",
        rf"see\s+(?:{_SEE_TARGETS_ALT})\b",
        r"refer\s+to\b",
        rf"includes?\s+(?:{_INCLUDES_TARGETS_ALT}|\d+)",
        rf"including\s+(?:{_INCLUDES_TARGETS_ALT}|\d+)",
        r"based\s+on\b",
    ),
    auto_escape=False,
    compact=True,
)
_SCHEMA_DISCLAIMER_RE = re.compile(
    rf"(?i)\s*(?:[([*†‡]+\s*)?(?:{_SCHEMA_DISCLAIMER_ALT}).*$"
)
_SCHEMA_APPROX_ALT = build_alternation(
    (
        r"approx(?:imately|\.)?",
        r"about",
        r"c\.",
        r"represented(?:\s+by)?",
    ),
    auto_escape=False,
    compact=True,
)
_SCHEMA_APPROX_RE = re.compile(rf"(?is)^\s*(?:{_SCHEMA_APPROX_ALT})\s*")
SCHEMA_LEADING_PERCENT_RE = re.compile(
    r"(?is)^\s*([+-]?[0-9][0-9,]*(?:\.[0-9]+)?)\s*%(?:(?:[*†‡.,;]|\s*\(.*?\))*(?:\s+.*)?)$"
)
_CLOSING_PERCENT_ALT = build_alternation(
    (
        r"less\s+than\s+\d+(?:\.\d+)?%",
        r"less\s+than\s+\d+(?:\.\d+)?\s+percent",
        r"<\s*\d+(?:\.\d+)?%",
        r"<\s*\d+(?:\.\d+)?\s*percent",
        r"less\s+than\s+\d+(?:\.\d+)?",
    ),
    auto_escape=False,
    compact=True,
)
SCHEMA_CLOSING_PERCENT_RE = re.compile(
    rf"(?i)^\s*(?:{_CLOSING_PERCENT_ALT})(?:\b|(?<=%))"
)
_PERCENT_OF_CLASS_PREFIX_ALT = build_alternation(
    (
        r"percentage(?:\s+of\s+class)?\s*[:.-]?",
        r"representing(?:\s+approximately)?",
        r"approximate\s+percentage",
        r"percent\s+of\s+class\s*[:.-]?",
    ),
    auto_escape=False,
)
_PERCENT_OF_CLASS_SIGN_ALT = build_alternation(
    ("%", r"percent\b"),
    auto_escape=False,
)
PERCENT_OF_CLASS_RE = re.compile(
    rf"(?i)(?:(?:{_PERCENT_OF_CLASS_PREFIX_ALT})\s*|^|\b)([0-9]+(?:\.[0-9]+)?)\s*(?:{_PERCENT_OF_CLASS_SIGN_ALT})"
)
_SCHEMA_LEADING_NUMERIC_RE = re.compile(
    r"(?s)^\s*([+-]?[0-9][0-9,]*(?:\.[0-9]+)?)(?:\s+.*)?$"
)
_UNRESOLVED_QUALIFIER_ALT = build_alternation(
    (
        r"and\s+more",
        r"or\s+more",
        r"and\s+additional",
        r"or\s+additional",
        r"and\s+others",
        r"plus\s+additional",
        r"none\s+of\b",
    ),
    auto_escape=False,
    compact=True,
)
_UNRESOLVED_QUALIFIER_RE = re.compile(rf"(?i)\b(?:{_UNRESOLVED_QUALIFIER_ALT})\b")
_NARRATIVE_NUMERIC_ALT = build_alternation(
    (
        rf"see\s+(?:the\s+)?responses?(?:\(s\))?\s+to\b",
        rf"see\s+(?:{_SEE_TARGETS_ALT})\b",
        r"responses?(?:\(s\))?\s+to\s+(?:items?|rows?)\b",
        r"set\s+forth\s+(?:in|on)\s+rows?\b",
        r"incorporated\s+(?:herein\s+)?by\s+reference\b",
        r"required\s+by\s+(?:this\s+)?items?\b",
        r"rows?\s+(?:\(\d+\)|\d+)\s+of\b",
        r"calculated\s+(?:assuming|based)\b",
    ),
    auto_escape=False,
    compact=False,
)
_RE_NARRATIVE_NUMERIC_REF = re.compile(rf"(?i)\b(?:{_NARRATIVE_NUMERIC_ALT})")
_ROW_PREFIX_ALT = build_alternation(
    (
        r"\(?\s*(?:item\s+)?\d{1,2}\s*[.):\]]",
        r"\[\s*(?:item\s+)?\d{1,2}\s*\]",
        r"(?:item\s+)?\d{1,2}\s+",
        r"[\[(_\]\s\-\)]+",
    ),
    auto_escape=False,
    compact=False,
)
_SCHEMA_ROW_PREFIX_RE = re.compile(rf"(?i)^\s*(?:{_ROW_PREFIX_ALT})\s*")
_SCHEMA_NUMBER_IN_TEXT_RE = re.compile(r"(?<!\S)([+-]?[0-9][0-9,]*(?:\.[0-9]+)?)(?!\S)")
_SCHEMA_PERCENT_IN_TEXT_RE = re.compile(
    r"(?<!\S)([+-]?[0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:%|percent\b)"
)
_GLUED_COMMA_FOOTNOTE_RE = re.compile(
    r"^([+-]?\d{1,3}(?:,\d{3})+)(\d{1,2}(?:,\d+|\(\d+\)|\[\d+\])?)\s*$"
)


_HYPHENATED_ALPHA_RE = re.compile(r"[a-z0-9]-[a-z0-9]", re.IGNORECASE)
_ALPHA_RE = re.compile(r"[a-zA-Z]")
_SUB_BOX_LABEL_RE = re.compile(
    r"\(?[123]?\s*\([a-z]\)|^([123][a-z]|[a-z]\))\b", re.IGNORECASE
)
_DISALLOWED_CONTEXT_TERMS = (
    "rule",
    "form",
    "suite",
    "apt",
    "schedule",
    "cusip",
    "box",
)


def parse_scaled_number(token: str) -> int | float | None:
    """Parse financial numeric value with unit scale multipliers and guardrails."""
    clean = token.strip()
    if not clean:
        return None
    if _HYPHENATED_ALPHA_RE.search(clean) or _SUB_BOX_LABEL_RE.search(clean):
        return None
    lower = clean.lower()
    if any(k in lower for k in _DISALLOWED_CONTEXT_TERMS):
        return None

    match = _SCALED_NUMERIC_RE.match(clean)
    if not match:
        return None

    currency_sym, num_str, suffix = match.groups()
    normalized_num = num_str.replace(",", "")
    try:
        val = float(normalized_num)
    except ValueError:
        return None

    if suffix:
        s_lower = suffix.lower()
        if len(s_lower) == 1 and not currency_sym and "." not in normalized_num:
            return None
        mult = _SCALE_MULTIPLIERS.get(s_lower)
        if mult:
            val = val * mult

    if val.is_integer():
        return int(val)
    return val


@lru_cache(maxsize=2048)
def clean_numeric(text: str | None) -> float | int | None:
    """Extract and parse a numeric amount from a formatted cell string.
    The token must fully consume the text's digit run: leftover digits
    refuse the value instead of fabricating a partial one."""
    if text is None or COMMON_NUMERIC_NULL_POLICY.is_missing(text):
        return None
    cleaned = text.strip()
    lower = cleaned.lower()
    for prefix in _PREFIXES:
        if lower.startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
            lower = cleaned.lower()
            break

    match = NUMERIC_TOKEN_RE.search(cleaned)
    if not match:
        return None
    remainder = f"{cleaned[: match.start()]}{cleaned[match.end() :]}"
    if any(ch.isdigit() for ch in remainder):
        return None

    raw_val = _PUNCT_STRIP_RE.sub("", match.group(1))
    is_negative = cleaned.startswith("(") and cleaned.endswith(")")
    try:
        if "." in raw_val:
            num = float(raw_val)
        else:
            num = int(raw_val)
        return -num if is_negative else num
    except ValueError:
        return None


def format_scaled_number_string(token: str) -> str | None:
    """Parse and format numeric token to canonical integer or decimal string."""
    val = parse_scaled_number(token)
    if val is None:
        return None
    if isinstance(val, int) or val.is_integer():
        return str(int(val))
    return f"{val:.2f}"


def normalize_schema_decimal(text: str | None) -> str | None:
    if not text:
        return None
    value = text.strip()
    if not _SCHEMA_DECIMAL_RE.fullmatch(value):
        return None
    if value.startswith("."):
        value = f"0{value}"
    elif value.startswith("-."):
        value = f"-0{value[1:]}"
    elif value.startswith("+."):
        value = f"+0{value[1:]}"
    try:
        number = Decimal(value.replace(",", ""))
    except InvalidOperation:
        return None
    if number.is_zero():
        return "0"
    return format(number, "f")


def normalize_schema_integer(text: str | None) -> str | None:
    if not text:
        return None
    value = text.strip()
    if not _SCHEMA_INTEGER_RE.fullmatch(value):
        return None
    return str(int(value.replace(",", "")))


def _strip_schema_policy(
    text: str,
    *,
    strip_currency: bool,
    strip_units: bool,
    strip_percent: bool,
    strip_footnotes: bool,
) -> str:
    value = text.strip()
    while value.endswith(")") and value.count(")") > value.count("("):
        value = value[:-1].rstrip()
    value = _SCHEMA_LEADING_PUNCT_RE.sub("", value).strip()
    value = _SCHEMA_LEADING_MARKS_RE.sub("", value).strip()
    value = _SCHEMA_SUB_BULLET_RE.sub("", value).strip()
    value = _SCHEMA_TRAILING_MARKS_RE.sub("", value).strip()
    value = _SCHEMA_APPROX_RE.sub("", value).strip()
    if strip_footnotes:
        if m_foot := _GLUED_COMMA_FOOTNOTE_RE.match(value):
            value = m_foot.group(1)
        value = _SCHEMA_DISCLAIMER_RE.sub("", value).strip()
        value = _SCHEMA_FOOTNOTES_RE.sub("", value).strip()
    if strip_units:
        value = _SCHEMA_UNIT_SUFFIX_RE.sub("", value).strip()
    if strip_percent:
        if SCHEMA_CLOSING_PERCENT_RE.search(value):
            return "0"
        value = SCHEMA_PERCENT_RE.sub("", value).strip()
        if _EUROPEAN_COMMA_DECIMAL_RE.search(value):
            value = value.replace(",", ".")
    if strip_currency:
        value = _SCHEMA_CURRENCY_RE.sub("", value).strip()
    value = _SCHEMA_TRAILING_MARKS_RE.sub("", value).strip()
    while value.endswith(")") and value.count(")") > value.count("("):
        value = value[:-1].rstrip()
    if value.endswith(")") and "(" not in value:
        value = value.rstrip(")").strip()
    if m_foot := _GLUED_COMMA_FOOTNOTE_RE.match(value):
        value = m_foot.group(1)
    return value


_ZERO_TOKEN_ALT = build_alternation(
    ("none", "nil", r"ben[ef]+icially\s+0"), auto_escape=False, compact=False
)
_ZERO_MARKER_RE = re.compile(
    rf"(?i)^(?:[)\]]\s*)*(?:{_ZERO_TOKEN_ALT})(?:\s+beneficial(?:ly|l\s*y)?(?:\s+owned)?)?\.?(?:\s+\d{{1,2}})?(?:\s*[)\]:])*$"
)


def is_zero_marker(value: str) -> bool:
    """Only a bare none/nil marker means zero, never prose that starts with it."""
    collapsed = " ".join(value.split())
    return bool(
        _SCHEMA_ZERO_DASHES_RE.fullmatch(collapsed) or _ZERO_MARKER_RE.match(collapsed)
    )


def _heal_spaced_thousands(value: str) -> str | None:
    """Heal spaced-thousands corruption digit-preservingly, or return None.
    One stray space may split the token, the head must not already be a
    complete schema number, and the printed digits are kept exactly."""
    comma_space = _SPACED_THOUSANDS_SEPARATOR_RE.search(value)
    digit_space = _DIGIT_SPACE_RE.search(value)
    if (1 if comma_space else 0) + len(_DIGIT_SPACE_RE.findall(value)) != 1:
        return None
    if comma_space is not None:
        head = value[: comma_space.start() + 1]
    elif digit_space is not None:
        head = value[: digit_space.start()]
        tail = value[digit_space.end() :]
        final_group = head.rsplit(",", 1)[-1]
        if (
            "." in head
            or "," not in head
            or len(final_group) not in (1, 2)
            or not tail.isdigit()
            or len(final_group) + len(tail) != 3
        ):
            return None
    else:
        return None
    if _SCHEMA_DECIMAL_RE.fullmatch(head):
        return None
    healed = _SPACED_THOUSANDS_SEPARATOR_RE.sub(",", value)
    healed = _DIGIT_SPACE_RE.sub("", healed)
    compact = healed.replace(",", "")
    if not _SCHEMA_DECIMAL_RE.fullmatch(compact):
        return None
    if _DIGITS_ONLY_RE.sub("", compact) != _DIGITS_ONLY_RE.sub("", value):
        return None
    return compact


def normalize_schema_number(
    text: str | None,
    *,
    integer: bool,
    strip_currency: bool = False,
    strip_units: bool = False,
    strip_percent: bool = False,
    strip_footnotes: bool = False,
    extract_leading_number: bool = False,
    allow_accounting_negative: bool = False,
    allow_negative: bool = False,
    allow_integral_decimal: bool = False,
) -> str | None:
    """Normalize one schema number under the strip policies.
    Spaced-thousands corruption heals digit-preservingly under the
    shared _heal_spaced_thousands guard before shape validation."""
    if not text:
        return None
    if is_zero_marker(text.strip()):
        return "0"
    value = _strip_schema_policy(
        text,
        strip_currency=strip_currency,
        strip_units=strip_units,
        strip_percent=strip_percent,
        strip_footnotes=strip_footnotes,
    )

    negative = value.startswith("(") and value.endswith(")")
    if negative:
        if not allow_accounting_negative:
            return None
        value = value[1:-1].strip()
    if is_zero_marker(value):
        return "0"
    if healed := _heal_spaced_thousands(value):
        value = healed

    if integer and allow_integral_decimal:
        decimal = normalize_schema_decimal(value)
        if decimal is not None:
            try:
                number = Decimal(decimal)
            except InvalidOperation:
                return None
            normalized = (
                str(int(number)) if number == number.to_integral_value() else None
            )
        else:
            normalized = normalize_schema_integer(value)
    else:
        normalized = (
            normalize_schema_integer(value)
            if integer
            else normalize_schema_decimal(value)
        )
    if normalized is None and extract_leading_number:
        if _UNRESOLVED_QUALIFIER_RE.search(value):
            return None
        v_stripped = _SCHEMA_ENTITY_PREFIX_RE.sub("", value).strip()
        if v_stripped != value:
            v_val = _strip_schema_policy(
                v_stripped,
                strip_currency=strip_currency,
                strip_units=strip_units,
                strip_percent=strip_percent,
                strip_footnotes=strip_footnotes,
            )
            normalized = (
                normalize_schema_integer(v_val)
                if integer
                else normalize_schema_decimal(v_val)
            )
            if normalized is None:
                value = v_val
        if normalized is None and strip_percent:
            m_pct = SCHEMA_LEADING_PERCENT_RE.match(
                value
            ) or _SCHEMA_PERCENT_IN_TEXT_RE.search(text)
            if m_pct:
                token = m_pct.group(1).rstrip(",")
                normalized = (
                    normalize_schema_integer(token)
                    if integer
                    else normalize_schema_decimal(token)
                )
        if normalized is None:
            m = _SCHEMA_LEADING_NUMERIC_RE.match(value)
            if m:
                token = m.group(1).rstrip(",")
                normalized = (
                    normalize_schema_integer(token)
                    if integer
                    else normalize_schema_decimal(token)
                )
        if normalized is None:
            clean_val = _SCHEMA_ROW_PREFIX_RE.sub("", value).strip()
            if is_zero_marker(clean_val):
                normalized = "0"
            elif strip_percent and (
                m_pct_in := _SCHEMA_PERCENT_IN_TEXT_RE.search(clean_val)
            ):
                token = m_pct_in.group(1).rstrip(",")
                normalized = (
                    normalize_schema_integer(token)
                    if integer
                    else normalize_schema_decimal(token)
                )
            elif m_tok := _SCHEMA_NUMBER_IN_TEXT_RE.search(clean_val):
                token = m_tok.group(1).rstrip(",")
                normalized = (
                    normalize_schema_integer(token)
                    if integer
                    else normalize_schema_decimal(token)
                )
    if normalized is not None and strip_percent and not integer and "." in normalized:
        try:
            if Decimal(normalized) > 100:
                return None
        except InvalidOperation:
            pass
    if normalized is None:
        return None
    if negative and normalized != "0":
        normalized = f"-{normalized}"
    if not allow_negative and normalized.startswith("-"):
        return None
    return normalized


def normalize_schema_integral_decimal(
    text: str | None,
    *,
    strip_currency: bool = False,
    strip_units: bool = False,
    strip_percent: bool = False,
    strip_footnotes: bool = False,
    allow_accounting_negative: bool = False,
    allow_negative: bool = False,
) -> str | None:
    """Normalize a schema decimal that may be written as an integral decimal.
    Spaced-thousands healing applies as in normalize_schema_number."""
    if not text:
        return None
    if is_zero_marker(text.strip()):
        return "0"
    value = _strip_schema_policy(
        text,
        strip_currency=strip_currency,
        strip_units=strip_units,
        strip_percent=strip_percent,
        strip_footnotes=strip_footnotes,
    )
    negative = value.startswith("(") and value.endswith(")")
    if negative:
        if not allow_accounting_negative:
            return None
        value = value[1:-1].strip()
    if is_zero_marker(value):
        return "0"
    if healed := _heal_spaced_thousands(value):
        value = healed
    decimal = normalize_schema_decimal(value)
    if decimal is None:
        return None
    number = Decimal(decimal)
    normalized = str(int(number)) if number == number.to_integral_value() else decimal
    if negative and normalized != "0":
        normalized = f"-{normalized}"
    if not allow_negative and normalized.startswith("-"):
        return None
    return normalized


def normalize_schema_integer_value(text: str | None, **policy: bool) -> int | None:
    normalized = normalize_schema_number(text, integer=True, **policy)
    return int(normalized) if normalized is not None else None


normalize_integer_stripping_units = partial(
    normalize_schema_integer_value, strip_units=True
)
normalize_decimal_stripping_currency = partial(
    normalize_schema_number,
    integer=False,
    strip_currency=True,
    allow_accounting_negative=True,
    allow_negative=True,
)


_SPACED_TOKEN_SPAN_RE = re.compile(r"[+-]?[0-9][0-9,]*(?:\.[0-9]+)?(?: [0-9]+)?")


def extract_schema_number(text: str) -> str | None:
    """Extract the first schema number from text, healing spaced thousands.
    A token split by a stray space heals under the same digit-preserving
    guard the normalize path applies; an unhealable token stays refused."""
    if is_narrative_numeric_reference(text):
        return None
    normalized_text = _SPACED_THOUSANDS_SEPARATOR_RE.sub(",", text)
    match = _SCHEMA_NUMERIC_TOKEN_RE.search(normalized_text)
    if match is None:
        return None
    number = match.group(1)
    stripped = text.strip()
    negative = (
        stripped.startswith("(")
        and stripped.endswith(")")
        and not bool(_ALPHA_RE.search(stripped[1:-1]))
    )
    if negative:
        number = f"-{number.lstrip('+-')}"
    result = normalize_schema_number(number, integer=False, allow_negative=negative)
    if result is not None:
        return result
    span = _SPACED_TOKEN_SPAN_RE.match(normalized_text, match.start(1))
    if span is None:
        return None
    healed = _heal_spaced_thousands(span.group(0))
    if healed is None:
        return None
    if negative:
        healed = f"-{healed.lstrip('+-')}"
    return normalize_schema_number(healed, integer=False, allow_negative=negative)


def extract_schema_number_or_token(text: str) -> str | None:
    """Return the policy-conformant number, or the raw token the policy rejects."""
    normalized = extract_schema_number(text)
    if normalized is not None:
        return normalized
    match = _SCHEMA_NUMERIC_TOKEN_RE.search(text)
    return match.group(1) if match is not None else None


def is_narrative_numeric_reference(text: str | None) -> bool:
    """Returns True if cell text represents a narrative disclaimer cross-reference."""
    if not text:
        return False
    return bool(_RE_NARRATIVE_NUMERIC_REF.search(text))


__all__ = [
    "NUMERIC_TOKEN_RE",
    "clean_numeric",
    "extract_schema_number",
    "extract_schema_number_or_token",
    "format_scaled_number_string",
    "is_narrative_numeric_reference",
    "is_zero_marker",
    "normalize_schema_decimal",
    "normalize_schema_integer",
    "normalize_schema_integer_value",
    "normalize_schema_integral_decimal",
    "normalize_schema_number",
    "parse_scaled_number",
    "strip_unit_suffix",
]

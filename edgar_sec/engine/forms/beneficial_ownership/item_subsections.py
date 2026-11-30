"""Statutory narrative subsection parser for Schedule 13D/13G items."""

from __future__ import annotations

import re

from edgar_sec.domain.forms.common.checkmarks import VARIABLE_CHECKED_PATTERN
from edgar_sec.domain.forms.families.beneficial_ownership.models import (
    NarrativeField,
)
from edgar_sec.domain.forms.families.beneficial_ownership.phrases import (
    ITEM5_13G_INSTRUCTION_PATTERNS,
    ITEM6_13G_INSTRUCTION_PATTERNS,
    ITEM7_13G_INSTRUCTION_PATTERNS,
    ITEM8_13G_INSTRUCTION_PATTERNS,
    ITEM9_13G_INSTRUCTION_PATTERNS,
    STATUTORY_AMOUNT_OWNED_LABELS,
    STATUTORY_BUSINESS_LABELS,
    STATUTORY_CITIZENSHIP_LABELS,
    STATUTORY_CUSIP_LABELS,
    STATUTORY_ISSUER_ADDRESS_LABELS,
    STATUTORY_ISSUER_NAME_LABELS,
    STATUTORY_ITEM6_LABELS,
    STATUTORY_PERCENT_CLASS_LABELS,
    STATUTORY_PERSON_ADDRESS_LABELS,
    STATUTORY_PERSON_NAME_LABELS,
    STATUTORY_POWER_GROUP_LABELS,
    STATUTORY_SECURITY_CLASS_LABELS,
    STATUTORY_SHARED_DISPOSITIVE_LABELS,
    STATUTORY_SHARED_VOTING_LABELS,
    STATUTORY_SOLE_DISPOSITIVE_LABELS,
    STATUTORY_SOLE_VOTING_LABELS,
)
from edgar_sec.domain.taxonomy.jurisdictions import clean_entity_name
from edgar_sec.engine.document.page_markers.candidates import looks_like_prose
from edgar_sec.engine.forms.common.identity.entities import (
    ORGANIZATION_SUFFIX_ALT,
    is_boilerplate_entity_name,
    parse_cusip,
)
from edgar_sec.foundation.text.dates import parse_date
from edgar_sec.engine.forms.common.values.none_markers import (
    NOT_APPLICABLE_13G_TERMS,
)
from edgar_sec.engine.forms.common.values.numbers import (
    PERCENT_OF_CLASS_RE,
    _SCHEMA_UNIT_SUFFIX_ALT,
    normalize_schema_number,
)
from edgar_sec.engine.forms.common.tables.tables import (
    strip_markup_tags,
    strip_separator_runs,
)
from edgar_sec.engine.tables.numeric_cells import NUMERIC_TOKEN_RE
from edgar_sec.foundation.regex.builder import build_alternation

_ISSUER_ALIAS_ALT = build_alternation(
    ("Issuer", "Company", r"[A-Z][a-z]+"), auto_escape=False, compact=False
)
_RE_NARRATIVE_ISSUER_ANCHOR = re.compile(
    rf"(?i)\b(?:of)\s+([A-Z][^,\n]{{2,60}}?(?:,\s*(?:{ORGANIZATION_SUFFIX_ALT})\.?)?)"
    rf"(?:,\s*a\s+[A-Za-z\s]+corporation|\s*\((?:the\s+)?[\"“]?(?:{_ISSUER_ALIAS_ALT})[\"”]?\))"
)

RE_SUBSECTION_SPLIT = re.compile(
    r"(?im)(?:^[ \t]*|[;.]\s+)(?:\(?\bITEM\s+\d+\b\s*)?(?:\(([a-f])\)|([a-f])[.:]|\b([a-f])\))[ \t]*(?:[:.-][ \t]*)?"
)
_RE_ROMAN_SPLIT = re.compile(
    r"(?im)(?:^[ \t]*|[;.]\s+)(?:\(c\)\s*)?(?:\(([ivx]+|\d+)\)|([ivx]+|\d+)[.:]|\b([ivx]+|\d+)\))[ \t]*(?:[:.-][ \t]*)?"
)
_SUBSECTION_BOUNDARY_TERMS = (
    r"ITEM\s+\d+\b",
    r"SIGNATURE\b",
    r"</?PAGE>",
    r"PAGE\s+\d+\s+OF\s+\d+",
)
_SUBSECTION_BOUNDARY_ALT = build_alternation(
    _SUBSECTION_BOUNDARY_TERMS, auto_escape=False, compact=True
)
_RE_SUBSECTION_BOUNDARY = re.compile(rf"(?im)^\s*(?:{_SUBSECTION_BOUNDARY_ALT})")

_ISSUER_NAME_LABELS = build_alternation(
    STATUTORY_ISSUER_NAME_LABELS, auto_escape=True, compact=True
)
_ISSUER_ADDRESS_LABELS = build_alternation(
    STATUTORY_ISSUER_ADDRESS_LABELS, auto_escape=True, compact=True
)
_PERSON_NAME_LABELS = build_alternation(
    STATUTORY_PERSON_NAME_LABELS, auto_escape=True, compact=True
)
_PERSON_ADDRESS_LABELS = build_alternation(
    STATUTORY_PERSON_ADDRESS_LABELS, auto_escape=True, compact=True
)
_BUSINESS_LABELS = build_alternation(
    STATUTORY_BUSINESS_LABELS, auto_escape=True, compact=True
)
_CITIZENSHIP_LABELS = build_alternation(
    STATUTORY_CITIZENSHIP_LABELS, auto_escape=True, compact=True
)
_SECURITY_CLASS_LABELS = build_alternation(
    STATUTORY_SECURITY_CLASS_LABELS, auto_escape=True, compact=True
)
_CUSIP_LABELS = build_alternation(
    STATUTORY_CUSIP_LABELS, auto_escape=True, compact=True
)
_AMOUNT_OWNED_LABELS = build_alternation(
    STATUTORY_AMOUNT_OWNED_LABELS, auto_escape=True, compact=True
)
_PERCENT_CLASS_LABELS = build_alternation(
    STATUTORY_PERCENT_CLASS_LABELS, auto_escape=True, compact=True
)
_POWER_GROUP_LABELS = build_alternation(
    STATUTORY_POWER_GROUP_LABELS, auto_escape=True, compact=True
)
_SOLE_VOTING_LABELS = build_alternation(
    STATUTORY_SOLE_VOTING_LABELS, auto_escape=True, compact=True
)
_SHARED_VOTING_LABELS = build_alternation(
    STATUTORY_SHARED_VOTING_LABELS, auto_escape=True, compact=True
)
_SOLE_DISPOSITIVE_LABELS = build_alternation(
    STATUTORY_SOLE_DISPOSITIVE_LABELS, auto_escape=True, compact=True
)
_SHARED_DISPOSITIVE_LABELS = build_alternation(
    STATUTORY_SHARED_DISPOSITIVE_LABELS, auto_escape=True, compact=True
)
_ITEM6_LABELS = build_alternation(
    STATUTORY_ITEM6_LABELS, auto_escape=True, compact=True
)
_ITEM7_LABELS = build_alternation(
    (
        "IDENTIFICATION AND CLASSIFICATION OF THE SUBSIDIARY WHICH ACQUIRED THE SECURITY BEING REPORTED ON BY THE PARENT HOLDING COMPANY OR CONTROL PERSON",
        "IDENTIFICATION AND CLASSIFICATION OF THE SUBSIDIARY",
        "IDENTIFICATION OF SUBSIDIARY",
    ),
    auto_escape=True,
    compact=True,
)
_ITEM8_LABELS = build_alternation(
    (
        "IDENTIFICATION AND CLASSIFICATION OF MEMBERS OF THE GROUP",
        "IDENTIFICATION AND CLASSIFICATION OF GROUP MEMBERS",
        "MEMBERS OF THE GROUP",
    ),
    auto_escape=True,
    compact=True,
)
_ITEM9_LABELS = build_alternation(
    ("NOTICE OF DISSOLUTION OF GROUP", "DISSOLUTION OF GROUP"),
    auto_escape=True,
    compact=True,
)
_NOT_APPLICABLE_TERMS = NOT_APPLICABLE_13G_TERMS
_NOT_APPLICABLE_ALT = build_alternation(
    _NOT_APPLICABLE_TERMS, auto_escape=True, compact=True
)
_RE_NOT_APPLICABLE = re.compile(rf"(?i)^\s*(?:{_NOT_APPLICABLE_ALT})[.\s]*$")
_RE_ITEM5_INSTRUCTION = re.compile(
    rf"(?is)^\s*(?:item\s+5[.:]?\s*)?(?:{build_alternation(ITEM5_13G_INSTRUCTION_PATTERNS, auto_escape=False, compact=False)})\s*[:.-]?"
)
_RE_ITEM6_INSTRUCTION = re.compile(
    rf"(?is)^\s*(?:item\s+6[.:]?\s*)?(?:{build_alternation(ITEM6_13G_INSTRUCTION_PATTERNS, auto_escape=False, compact=False)})\s*[:.-]?"
)
_RE_ITEM7_INSTRUCTION = re.compile(
    rf"(?is)^\s*(?:item\s+7[.:]?\s*)?(?:{build_alternation(ITEM7_13G_INSTRUCTION_PATTERNS, auto_escape=False, compact=False)})\s*[:.-]?"
)
_RE_ITEM8_INSTRUCTION = re.compile(
    rf"(?is)^\s*(?:item\s+8[.:]?\s*)?(?:{build_alternation(ITEM8_13G_INSTRUCTION_PATTERNS, auto_escape=False, compact=False)})\s*[:.-]?"
)
_RE_ITEM9_INSTRUCTION = re.compile(
    rf"(?is)^\s*(?:item\s+9[.:]?\s*)?(?:{build_alternation(ITEM9_13G_INSTRUCTION_PATTERNS, auto_escape=False, compact=False)})\s*[:.-]?"
)

_LABEL_PATTERNS: dict[str, re.Pattern[str]] = {
    "issuerName": re.compile(rf"(?i)^\s*(?:{_ISSUER_NAME_LABELS})\s*[:.-]?\s*"),
    "issuerAddress": re.compile(rf"(?i)^\s*(?:{_ISSUER_ADDRESS_LABELS})\s*[:.-]?\s*"),
    "issuerPrincipalAddress": re.compile(
        rf"(?i)^\s*(?:{_ISSUER_ADDRESS_LABELS})\s*[:.-]?\s*"
    ),
    "issuerPrincipalExecutiveOfficeAddress": re.compile(
        rf"(?i)^\s*(?:{_ISSUER_ADDRESS_LABELS})\s*[:.-]?\s*"
    ),
    "filingPersonName": re.compile(rf"(?i)^\s*(?:{_PERSON_NAME_LABELS})\s*[:.-]?\s*"),
    "principalBusinessAddress": re.compile(
        rf"(?i)^\s*(?:{_PERSON_ADDRESS_LABELS})\s*[:.-]?\s*"
    ),
    "principalBusinessOfficeOrResidenceAddress": re.compile(
        rf"(?i)^\s*(?:{_PERSON_ADDRESS_LABELS})\s*[:.-]?\s*"
    ),
    "principalBusiness": re.compile(rf"(?i)^\s*(?:{_BUSINESS_LABELS})\s*[:.-]?\s*"),
    "principalJob": re.compile(rf"(?i)^\s*(?:{_BUSINESS_LABELS})\s*[:.-]?\s*"),
    "citizenshipOrOrganization": re.compile(
        rf"(?i)^\s*(?:{_CITIZENSHIP_LABELS})\s*[:.-]?\s*"
    ),
    "citizenship": re.compile(rf"(?i)^\s*(?:{_CITIZENSHIP_LABELS})\s*[:.-]?\s*"),
    "securityTitle": re.compile(rf"(?i)^\s*(?:{_SECURITY_CLASS_LABELS})\s*[:.-]?\s*"),
    "securitiesClassTitle": re.compile(
        rf"(?i)^\s*(?:{_SECURITY_CLASS_LABELS})\s*[:.-]?\s*"
    ),
    "cusip": re.compile(rf"(?i)^\s*(?:{_CUSIP_LABELS})\s*[:.-]?\s*"),
    "aggregateAmountOwned": re.compile(
        rf"(?i)^\s*(?:{_AMOUNT_OWNED_LABELS})\s*[:.-]?\s*"
    ),
    "percentOfClass": re.compile(rf"(?i)^\s*(?:{_PERCENT_CLASS_LABELS})\s*[:.-]?\s*"),
    "votingAndDispositivePowers": re.compile(
        rf"(?i)^\s*(?:{_POWER_GROUP_LABELS})\s*[:.-]?\s*"
    ),
    "soleVotingPower": re.compile(rf"(?i)^\s*(?:{_SOLE_VOTING_LABELS})\s*[:.-]?\s*"),
    "sharedVotingPower": re.compile(
        rf"(?i)^\s*(?:{_SHARED_VOTING_LABELS})\s*[:.-]?\s*"
    ),
    "soleDispositivePower": re.compile(
        rf"(?i)^\s*(?:{_SOLE_DISPOSITIVE_LABELS})\s*[:.-]?\s*"
    ),
    "sharedDispositivePower": re.compile(
        rf"(?i)^\s*(?:{_SHARED_DISPOSITIVE_LABELS})\s*[:.-]?\s*"
    ),
    "ownershipMoreThan5PercentOnBehalfOfAnotherPerson": re.compile(
        rf"(?i)^\s*(?:{_ITEM6_LABELS})\s*[:.-]?\s*"
    ),
    "subsidiaryIdentificationAndClassification": re.compile(
        rf"(?i)^\s*(?:{_ITEM7_LABELS})\s*[:.-]?\s*"
    ),
    "identificationAndClassificationOfGroupMembers": re.compile(
        rf"(?i)^\s*(?:{_ITEM8_LABELS})\s*[:.-]?\s*"
    ),
    "groupDissolutionNotice": re.compile(rf"(?i)^\s*(?:{_ITEM9_LABELS})\s*[:.-]?\s*"),
}

_SUBSECTION_FIELD_MAP_13G: dict[int, dict[str, str]] = {
    1: {
        "a": "issuerName",
        "b": "issuerPrincipalExecutiveOfficeAddress",
    },
    2: {
        "a": "filingPersonName",
        "b": "principalBusinessOfficeOrResidenceAddress",
        "c": "citizenship",
        "d": "securitiesClassTitle",
        "e": "cusip",
    },
    4: {
        "a": "aggregateAmountOwned",
        "b": "percentOfClass",
        "c": "votingAndDispositivePowers",
    },
}

_ROMAN_FIELD_MAP: dict[str, str] = {
    "i": "soleVotingPower",
    "1": "soleVotingPower",
    "ii": "sharedVotingPower",
    "2": "sharedVotingPower",
    "iii": "soleDispositivePower",
    "3": "soleDispositivePower",
    "iv": "sharedDispositivePower",
    "4": "sharedDispositivePower",
}

_SUBSECTION_FIELD_MAP_13D: dict[int, dict[str, str]] = {
    1: {
        "a": "securityTitle",
        "b": "issuerName",
        "c": "issuerPrincipalAddress",
    },
    2: {
        "a": "filingPersonName",
        "b": "principalBusinessAddress",
        "c": "principalJob",
        "d": "hasBeenConvicted",
        "e": "convictionDescription",
        "f": "citizenship",
    },
    5: {
        "a": "percentageOfClassSecurities",
        "b": "numberOfShares",
        "c": "transactionDesc",
        "d": "listOfShareholders",
        "e": "date5PercentOwnership",
    },
}

_INVALID_NAME_STARTS = build_alternation(
    ("amount", "percent", "number of shares", "check", "item"),
    auto_escape=True,
    compact=True,
)
_RE_INVALID_NAME = re.compile(rf"(?i)^\s*(?:{_INVALID_NAME_STARTS}|\d+)\b")
_NUMERIC_FIELD_TAGS = {
    "aggregateAmountOwned",
    "soleVotingPower",
    "sharedVotingPower",
    "soleDispositivePower",
    "sharedDispositivePower",
}

_ZERO_OWNERSHIP_ALT = build_alternation(
    (
        r"beneficially\s+owns?\s+no",
        r"owns?\s+0\s+shares",
        r"ceased\s+to\s+be(?:\s+a)?\s+(?:beneficial\s+owner|record\s+holder)",
        r"not\s+applicable",
        r"none",
    ),
    auto_escape=False,
)
_RE_ZERO_OWNERSHIP = re.compile(rf"(?i)\b(?:{_ZERO_OWNERSHIP_ALT})\b")

_SHARE_PREFIX_ALT = build_alternation(
    (
        r"aggregate(?:\s+number|\s+amount)?(?:\s+of\s+(?:securities|shares))?",
        r"beneficially\s+own[s]?",
        r"ownership\s+of",
        r"held\s+by",
    ),
    auto_escape=False,
)
_CONNECTOR_ALT = build_alternation(
    (r"an\s+aggregate\s+of\s+", r"of\s+", r"[:.-]\s*"),
    auto_escape=False,
)
_RE_SHARE_COUNT = re.compile(
    rf"(?i)(?:(?:{_SHARE_PREFIX_ALT})\s*(?:{_CONNECTOR_ALT})?|^|\b)"
    rf"({NUMERIC_TOKEN_RE.pattern})\s*(?:{_SCHEMA_UNIT_SUFFIX_ALT})\b"
)

_RE_CHECKED_SUBPART_POST = re.compile(
    rf"(?i)(?:\(?\s*([a-k])\s*\)|([a-k])\.)\s*{VARIABLE_CHECKED_PATTERN}"
)
_RE_CHECKED_SUBPART_PRE = re.compile(
    rf"(?i){VARIABLE_CHECKED_PATTERN}\s*(?:\(?\s*([a-k])\s*\)|([a-k])\.)"
)
_RE_ITEM5_13G_CESSATION = re.compile(
    rf"(?is)ceased\s+to\s+be.*{VARIABLE_CHECKED_PATTERN}|{VARIABLE_CHECKED_PATTERN}.*ceased\s+to\s+be"
)
_ITEM3_CLASSIFICATION_MAP: dict[str, str] = {
    "a": "BD",
    "b": "BK",
    "c": "IC",
    "d": "IV",
    "e": "IA",
    "f": "EP",
    "g": "HC",
    "h": "SA",
    "i": "CP",
    "j": "FI",
    "k": "OO",
}

_BK_TERMS_ALT = build_alternation(
    ("bank loan", "borrowed funds", "credit facility"),
    auto_escape=True,
)
_RE_WC = re.compile(r"(?i)\bworking\s+capital\b")
_RE_PF = re.compile(r"(?i)\bpersonal\s+funds\b")
_RE_BK = re.compile(rf"(?i)\b(?:{_BK_TERMS_ALT})\b")
_RE_AF = re.compile(r"(?i)\baffiliate\s+funds\b")
_RE_OO = re.compile(r"(?i)\bother\s+funds\b")

_CERTIFICATION_PREFIX = build_alternation(
    ("certifications", "certification", "certify"),
    auto_escape=True,
)
_RE_CERTIFICATION_HEADER = re.compile(
    rf"(?i)^\s*(?:item\s+10\s*[:.-]?\s*)?(?:{_CERTIFICATION_PREFIX})\s*[:.-]?\s*"
)


_RE_SHARES_OUTSTANDING_TAIL = re.compile(
    r"\s+(?:common\s+)?(?:shares\s+)?outstanding\b"
)


def _is_class_outstanding(text: str, match: re.Match[str]) -> bool:
    before = text[max(0, match.start() - 80) : match.start()].lower()
    after = text[match.end() : match.end() + 40].lower()
    if "issued and outstanding" in before:
        return True
    if not _RE_SHARES_OUTSTANDING_TAIL.match(after):
        return False
    return not any(
        verb in before for verb in ("own", "owned", "beneficially", "deemed")
    )


def extract_prose_ownership(text: str) -> tuple[str | None, str | None]:
    """Extracts aggregate share count and class percent from prose text."""
    clean_text = strip_markup_tags(text)
    if _RE_ZERO_OWNERSHIP.search(clean_text[:500]):
        return "0", "0"
    shares: str | None = None
    pct: str | None = None
    for m_s in _RE_SHARE_COUNT.finditer(clean_text):
        if _is_class_outstanding(clean_text, m_s):
            continue
        shares = normalize_schema_number(
            m_s.group(1),
            integer=True,
            strip_units=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        if shares:
            break
    m_p = PERCENT_OF_CLASS_RE.search(clean_text)
    if m_p:
        pct = normalize_schema_number(
            m_p.group(1),
            integer=False,
            strip_percent=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
    return shares, pct


def extract_item3_classification_codes(text: str) -> str | None:
    """Extracts SEC 2-character filer type codes from Schedule 13G Item 3."""
    codes: list[str] = []
    seen: set[str] = set()
    for m in _RE_CHECKED_SUBPART_POST.finditer(text):
        letter = (m.group(1) or m.group(2)).lower()
        code = _ITEM3_CLASSIFICATION_MAP.get(letter)
        if code and code not in seen:
            seen.add(code)
            codes.append(code)
    for m in _RE_CHECKED_SUBPART_PRE.finditer(text):
        letter = (m.group(1) or m.group(2)).lower()
        code = _ITEM3_CLASSIFICATION_MAP.get(letter)
        if code and code not in seen:
            seen.add(code)
            codes.append(code)
    return ", ".join(codes) if codes else None


def extract_item3_fund_codes(text: str) -> str | None:
    """Extracts SEC 2-character source-of-funds codes from Schedule 13D Item 3."""
    checks = (
        ("WC", _RE_WC),
        ("PF", _RE_PF),
        ("BK", _RE_BK),
        ("AF", _RE_AF),
        ("OO", _RE_OO),
    )
    codes = [code for code, regex in checks if regex.search(text)]
    return ", ".join(codes) if codes else None


def _relabel_by_value_label(raw_val: str, tag: str, item_number: int) -> str:
    if item_number not in {1, 2}:
        return tag
    own_pattern = _LABEL_PATTERNS.get(tag)
    if own_pattern is not None and own_pattern.match(raw_val):
        return tag
    for other_tag, pattern in _LABEL_PATTERNS.items():
        if other_tag != tag and pattern.match(raw_val):
            return other_tag
    return tag


def _numeric_value_is_prose(text: str) -> bool:
    stripped = text.strip()
    parsed = parse_date(stripped)
    if parsed is not None and parsed.source == stripped:
        return True
    words = stripped.split()
    if len(words) <= 6:
        return False
    head = [word.strip(".,:").lower() for word in words[:2]]
    return head[0] in {"none", "n/a"} or head[:2] == ["not", "applicable"]


def clean_subsection_value(tag: str, raw_value: str) -> str:
    """Strips leading statutory labels, HTML tags, and padding from a subsection value."""
    text = strip_markup_tags(raw_value)
    label_pattern = _LABEL_PATTERNS.get(tag)
    if label_pattern is not None:
        text = label_pattern.sub("", text).strip()
    text = strip_separator_runs(text)
    if tag in {"issuerName", "filingPersonName"}:
        if _RE_INVALID_NAME.match(text):
            return ""
        if looks_like_prose(text) or is_boilerplate_entity_name(text):
            if tag == "issuerName" and (m := _RE_NARRATIVE_ISSUER_ANCHOR.search(text)):
                cand = clean_entity_name(m.group(1))
                return cand if not is_boilerplate_entity_name(cand) else ""
            return ""
        return clean_entity_name(text)
    if tag in _NUMERIC_FIELD_TAGS or tag == "percentOfClass":
        if _numeric_value_is_prose(text):
            return ""
        is_int = tag != "percentOfClass"
        norm = normalize_schema_number(
            text,
            integer=is_int,
            strip_units=is_int,
            strip_percent=not is_int,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        return norm if norm is not None else ""
    if tag == "cusip":
        parsed_cusip = parse_cusip(text)
        return parsed_cusip if parsed_cusip else text
    return text


def extract_subsections(
    item_number: int,
    item_text: str,
    family: str = "13G",
    *,
    base_offset: int = 0,
) -> tuple[NarrativeField, ...]:
    """Extracts structured subsections from a statutory narrative item."""
    if not item_text.strip():
        return ()

    end_off = base_offset + len(item_text)

    def _field(tag: str, value: str) -> NarrativeField:
        return NarrativeField(
            tag=tag,
            value=value,
            start_offset=base_offset,
            end_offset=end_off,
            source_text=item_text,
        )

    if family == "13G" and item_number in {3, 5, 6, 7, 8, 9, 10}:
        clean_text = strip_markup_tags(item_text)
        if _RE_NOT_APPLICABLE.match(clean_text):
            return (_field("notApplicableFlag", "Y"),)

    if item_number == 3:
        if family == "13G":
            type_code = extract_item3_classification_codes(item_text)
            if type_code:
                return (_field("typeOfReportingPerson", type_code),)
            return (_field("notApplicableFlag", "Y"),)
        else:
            fund_code = extract_item3_fund_codes(item_text)
            if fund_code:
                return (_field("fundType", fund_code),)

    if item_number == 5:
        if family == "13G":
            if _RE_ITEM5_13G_CESSATION.search(item_text) or _RE_ZERO_OWNERSHIP.search(
                item_text
            ):
                return (
                    _field("is5PercentCessation", "Y"),
                    _field("aggregateAmountOwned", "0"),
                    _field("percentOfClass", "0"),
                )
            clean_it5 = _RE_ITEM5_INSTRUCTION.sub(
                "", strip_markup_tags(item_text)
            ).strip()
            if (
                not clean_it5
                or _RE_NOT_APPLICABLE.match(clean_it5)
                or clean_it5 in {"[ ]", "()", "( )"}
            ):
                return (_field("notApplicableFlag", "Y"),)
            return (_field("notApplicableFlag", "Y"),)
        elif family == "13D" and _RE_ZERO_OWNERSHIP.search(item_text):
            return (
                _field("aggregateAmountOwned", "0"),
                _field("percentOfClass", "0"),
            )

    if item_number == 10 and family == "13G":
        clean_cert = strip_markup_tags(item_text)
        clean_cert = _RE_CERTIFICATION_HEADER.sub("", clean_cert).strip()
        if not clean_cert or _RE_NOT_APPLICABLE.match(clean_cert):
            return (_field("notApplicableFlag", "Y"),)
        return (_field("certifications", clean_cert),)

    if family == "13G" and item_number in {6, 7, 8, 9}:
        tag_map_13g = {
            6: "ownershipMoreThan5PercentOnBehalfOfAnotherPerson",
            7: "subsidiaryIdentificationAndClassification",
            8: "identificationAndClassificationOfGroupMembers",
            9: "groupDissolutionNotice",
        }
        inst_patterns = {
            6: _RE_ITEM6_INSTRUCTION,
            7: _RE_ITEM7_INSTRUCTION,
            8: _RE_ITEM8_INSTRUCTION,
            9: _RE_ITEM9_INSTRUCTION,
        }
        tag = tag_map_13g[item_number]
        clean_val = (
            inst_patterns[item_number].sub("", strip_markup_tags(item_text)).strip()
        )
        clean_val = clean_subsection_value(tag, clean_val)
        if not clean_val or _RE_NOT_APPLICABLE.match(clean_val):
            return (_field("notApplicableFlag", "Y"),)
        return (_field(tag, clean_val),)

    field_map_registry = (
        _SUBSECTION_FIELD_MAP_13G if family == "13G" else _SUBSECTION_FIELD_MAP_13D
    )
    field_map = field_map_registry.get(item_number)

    matches = list(RE_SUBSECTION_SPLIT.finditer(item_text))
    if not matches:
        if (family == "13D" and item_number == 5) or (
            family == "13G" and item_number == 4
        ):
            shares, pct = extract_prose_ownership(item_text)
            p_fields: list[NarrativeField] = []
            if shares:
                p_fields.append(
                    NarrativeField(
                        tag="aggregateAmountOwned",
                        value=shares,
                        start_offset=base_offset,
                        end_offset=base_offset + len(item_text),
                        source_text=item_text,
                    )
                )
            if pct:
                p_fields.append(
                    NarrativeField(
                        tag="percentOfClass",
                        value=pct,
                        start_offset=base_offset,
                        end_offset=base_offset + len(item_text),
                        source_text=item_text,
                    )
                )
            return tuple(p_fields)
        return ()

    if not field_map:
        return ()

    fields: list[NarrativeField] = []
    if matches and matches[0].start() > 0 and field_map.get("a"):
        lead_letter = next(
            (g for g in matches[0].groups() if g is not None), ""
        ).lower()
        if lead_letter in {"b", "2"}:
            lead_val = item_text[: matches[0].start()].strip()
            lead_clean = clean_subsection_value(field_map["a"], lead_val)
            if lead_clean:
                fields.append(
                    NarrativeField(
                        tag=field_map["a"],
                        value=lead_clean,
                        start_offset=base_offset,
                        end_offset=base_offset + matches[0].start(),
                        source_text=lead_val,
                    )
                )

    for idx, match in enumerate(matches):
        letter = next((g for g in match.groups() if g is not None), "").lower()
        tag = field_map.get(letter)
        if tag is None:
            continue
        val_start = match.end()
        val_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(item_text)
        raw_val = item_text[val_start:val_end]
        if b_match := _RE_SUBSECTION_BOUNDARY.search(raw_val):
            val_end = val_start + b_match.start()
            raw_val = item_text[val_start:val_end]
        tag = _relabel_by_value_label(raw_val, tag, item_number)

        if tag == "votingAndDispositivePowers":
            sub_matches = list(_RE_ROMAN_SPLIT.finditer(raw_val))
            if sub_matches:
                for s_idx, sm in enumerate(sub_matches):
                    s_key = next((g for g in sm.groups() if g is not None), "").lower()
                    s_tag = _ROMAN_FIELD_MAP.get(s_key)
                    if s_tag is None:
                        continue
                    s_start = val_start + sm.end()
                    s_end = (
                        val_start + sub_matches[s_idx + 1].start()
                        if s_idx + 1 < len(sub_matches)
                        else val_end
                    )
                    s_raw = item_text[s_start:s_end]
                    if sb_match := _RE_SUBSECTION_BOUNDARY.search(s_raw):
                        s_end = s_start + sb_match.start()
                        s_raw = item_text[s_start:s_end]
                    s_clean = clean_subsection_value(s_tag, s_raw)
                    if not s_clean:
                        continue
                    s_trailing = len(s_raw) - len(s_raw.rstrip())
                    s_field_start = base_offset + val_start + sm.start()
                    s_field_end = base_offset + s_end - s_trailing
                    fields.append(
                        NarrativeField(
                            tag=s_tag,
                            value=s_clean,
                            start_offset=s_field_start,
                            end_offset=s_field_end,
                            source_text=item_text[
                                val_start + sm.start() : s_end - s_trailing
                            ],
                        )
                    )
                continue

        cleaned_val = clean_subsection_value(tag, raw_val)
        if not cleaned_val:
            continue
        trailing = len(raw_val) - len(raw_val.rstrip())
        start_offset = base_offset + match.start()
        end_offset = base_offset + val_end - trailing
        source_excerpt = item_text[match.start() : val_end - trailing]
        fields.append(
            NarrativeField(
                tag=tag,
                value=cleaned_val,
                start_offset=start_offset,
                end_offset=end_offset,
                source_text=source_excerpt,
            )
        )

        if (
            family == "13D"
            and item_number == 5
            and tag == "percentageOfClassSecurities"
        ):
            shares, pct = extract_prose_ownership(raw_val)
            if shares:
                fields.append(
                    NarrativeField(
                        tag="aggregateAmountOwned",
                        value=shares,
                        start_offset=base_offset + val_start,
                        end_offset=base_offset + val_end,
                        source_text=raw_val,
                    )
                )
            if pct:
                fields.append(
                    NarrativeField(
                        tag="percentOfClass",
                        value=pct,
                        start_offset=base_offset + val_start,
                        end_offset=base_offset + val_end,
                        source_text=raw_val,
                    )
                )

    return tuple(fields)


__all__ = [
    "RE_SUBSECTION_SPLIT",
    "clean_subsection_value",
    "extract_item3_classification_codes",
    "extract_item3_fund_codes",
    "extract_prose_ownership",
    "extract_subsections",
]

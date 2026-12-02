"""XBRL instance document parser extracting contexts, units, and atomic facts."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import io
import xml.etree.ElementTree as ET

from edgar_sec.domain.identity import AccessionNumber
from edgar_sec.engine.xbrl.schema.models import (
    XbrlFact,
    qname_local,
    split_concept_qname,
)
from edgar_sec.engine.xbrl.parsing.xml_parser import (
    split_qname,
    strip_namespace,
)
from edgar_sec.engine.xbrl.taxonomy.archive import table_for_namespaces
from edgar_sec.engine.xbrl.taxonomy.item_types import is_numeric_item_type


@dataclass(slots=True)
class _ParsedContext:
    context_id: str
    period_type: str
    start_date: str | None = None
    end_date: str | None = None
    instant_date: str | None = None
    dimensions: dict[str, str] = field(default_factory=dict)


def _extract_contexts(root: ET.Element) -> dict[str, _ParsedContext]:
    contexts: dict[str, _ParsedContext] = {}
    for elem in root:
        if strip_namespace(elem.tag) != "context":
            continue
        cid = elem.attrib.get("id")
        if not cid:
            continue

        period_type = "duration"
        start_date: str | None = None
        end_date: str | None = None
        instant_date: str | None = None
        dims: dict[str, str] = {}

        for child in elem:
            tag = strip_namespace(child.tag)
            if tag == "period":
                for p_child in child:
                    ptag = strip_namespace(p_child.tag)
                    if ptag == "startDate":
                        start_date = (p_child.text or "").strip()
                    elif ptag == "endDate":
                        end_date = (p_child.text or "").strip()
                    elif ptag == "instant":
                        instant_date = (p_child.text or "").strip()
                        period_type = "instant"
            elif tag == "entity":
                for e_child in child:
                    if strip_namespace(e_child.tag) in ("segment", "scenario"):
                        for m in e_child:
                            mtag = strip_namespace(m.tag)
                            if mtag == "explicitMember":
                                dim = m.attrib.get("dimension", "")
                                val = (m.text or "").strip()
                                if dim and val:
                                    dims[dim] = val
                            elif mtag == "typedMember":
                                dim = m.attrib.get("dimension", "")
                                val = "".join(m.itertext()).strip()
                                if dim and val:
                                    dims[dim] = val

        contexts[cid] = _ParsedContext(
            context_id=cid,
            period_type=period_type,
            start_date=start_date,
            end_date=end_date,
            instant_date=instant_date,
            dimensions=dims,
        )
    return contexts


def _find_measure_text(elem: ET.Element) -> str:
    for child in elem.iter():
        if strip_namespace(child.tag) == "measure":
            val = (child.text or "").strip()
            return qname_local(val)
    return ""


def _extract_units(root: ET.Element) -> dict[str, str]:
    units: dict[str, str] = {}
    for elem in root:
        if strip_namespace(elem.tag) != "unit":
            continue
        uid = elem.attrib.get("id")
        if not uid:
            continue
        divide = next((c for c in elem if strip_namespace(c.tag) == "divide"), None)
        if divide is not None:
            num_elem = next(
                (c for c in divide if strip_namespace(c.tag) == "unitNumerator"), None
            )
            den_elem = next(
                (c for c in divide if strip_namespace(c.tag) == "unitDenominator"), None
            )
            num = _find_measure_text(num_elem) if num_elem is not None else ""
            den = _find_measure_text(den_elem) if den_elem is not None else ""
            if num and den:
                units[uid] = f"{num}/{den}"
                continue
            if num or den:
                units[uid] = num or den
                continue
        units[uid] = _find_measure_text(elem)
    return units


def extract_prefix_namespaces(xml_data: bytes | str) -> dict[str, str]:
    """Prefix -> namespace URI map declared by an instance document."""
    payload = xml_data.encode("utf-8") if isinstance(xml_data, str) else xml_data
    prefixes: dict[str, str] = {}

    try:
        for _, (prefix, uri) in ET.iterparse(io.BytesIO(payload), events=("start-ns",)):
            if prefix and uri and prefix not in prefixes:
                prefixes[prefix] = uri
    except Exception:
        pass
    return prefixes


def _parse_document(
    xml_data: bytes | str,
) -> tuple[ET.Element, dict[str, str], dict[str, str]]:
    """One streaming pass: the root element plus both namespace maps.

    Both maps are first-declaration-wins, matching the standalone
    extractors this pass replaces inside parse_instance_facts.
    """
    payload = xml_data.encode("utf-8") if isinstance(xml_data, str) else xml_data
    root: ET.Element | None = None
    ns_map: dict[str, str] = {}
    prefixes: dict[str, str] = {}
    for event, item in ET.iterparse(io.BytesIO(payload), events=("start-ns", "start")):
        if event == "start-ns":
            prefix, uri = item
            if prefix and uri:
                if uri not in ns_map:
                    ns_map[uri] = prefix
                if prefix not in prefixes:
                    prefixes[prefix] = uri
        elif root is None:
            root = item
    if root is None:
        raise ET.ParseError("no element found")
    return root, ns_map, prefixes


def _resolve_qname(tag: str, ns_map: dict[str, str]) -> str:
    ns, local = split_qname(tag)
    if not ns:
        if "_" in local and not split_concept_qname(local)[0]:
            pfx, _, n = local.partition("_")
            return f"{pfx}:{n}"
        return local

    if ns in ns_map:
        return f"{ns_map[ns]}:{local}"

    if "us-gaap" in ns:
        return f"us-gaap:{local}"
    if "dei" in ns:
        return f"dei:{local}"
    if "srt" in ns:
        return f"srt:{local}"

    # No bound prefix is known for this namespace: return the local name
    # unqualified rather than fabricating a prefix from the namespace URI
    # (whose last segment is a version or date token, not a prefix).
    return local


def _semantic_identity(fact: XbrlFact) -> tuple[object, ...]:
    """Every fact field except decimals: the duplicate-detection key."""
    return (
        str(fact.accession),
        fact.concept_qname,
        fact.value,
        fact.unit,
        fact.period_type,
        fact.start_date,
        fact.end_date,
        fact.instant_date,
        tuple(sorted(fact.dimensions.items())),
        fact.context_id,
    )


def _dedupe_facts(facts: list[XbrlFact]) -> tuple[XbrlFact, ...]:
    """Collapse duplicates to the most precise occurrence (query precedent)."""
    best: dict[tuple[object, ...], int] = {}
    for index, fact in enumerate(facts):
        key = _semantic_identity(fact)
        current = best.get(key)
        if current is None or _precision_rank(fact) < _precision_rank(facts[current]):
            best[key] = index
    keep = set(best.values())
    return tuple(fact for index, fact in enumerate(facts) if index in keep)


def _precision_rank(fact: XbrlFact) -> float:
    if fact.decimals is None:
        return 0.0001
    return 0.5 * (10.0 ** (-fact.decimals))


def parse_instance_facts(
    xml_data: bytes | str,
    accession: AccessionNumber | str,
    item_types: Mapping[str, str] | None = None,
) -> tuple[XbrlFact, ...]:
    """Parse XBRL instance XML and extract typed facts mapped to contexts and units.
    Declared non-numeric item types stay strings; undeclared concepts float-sniff.
    """
    root, ns_map, prefixes = _parse_document(xml_data)
    if item_types is None:
        item_types = table_for_namespaces(prefixes)
    acc = (
        accession
        if isinstance(accession, AccessionNumber)
        else AccessionNumber(accession)
    )

    contexts = _extract_contexts(root)
    units = _extract_units(root)
    facts: list[XbrlFact] = []

    for elem in root:
        local_tag = strip_namespace(elem.tag)
        if local_tag in (
            "context",
            "unit",
            "schemaRef",
            "linkbaseRef",
            "roleRef",
            "arcroleRef",
        ):
            continue

        cref = elem.attrib.get("contextRef")
        if not cref:
            continue

        qname = _resolve_qname(elem.tag, ns_map)

        raw_val = (elem.text or "").strip()
        val: float | str | None = None
        if raw_val:
            declared = item_types.get(qname)
            if declared is not None and not is_numeric_item_type(declared):
                val = raw_val
            else:
                try:
                    val = float(raw_val)
                except ValueError:
                    val = raw_val

        dec_str = elem.attrib.get("decimals")
        decimals: int | None = None
        if dec_str is not None:
            try:
                decimals = int(dec_str)
            except ValueError:
                decimals = None

        uref = elem.attrib.get("unitRef")
        unit_str = units.get(uref or "") if uref else None

        ctx = contexts.get(cref)
        period_type = ctx.period_type if ctx else "duration"
        start_date = ctx.start_date if ctx else None
        end_date = ctx.end_date if ctx else None
        instant_date = ctx.instant_date if ctx else None
        dims = ctx.dimensions if ctx else {}

        facts.append(
            XbrlFact(
                accession=acc,
                concept_qname=qname,
                value=val,
                unit=unit_str,
                decimals=decimals,
                period_type=period_type,
                start_date=start_date,
                end_date=end_date,
                instant_date=instant_date,
                dimensions=dims,
                context_id=cref,
            )
        )

    return _dedupe_facts(facts)

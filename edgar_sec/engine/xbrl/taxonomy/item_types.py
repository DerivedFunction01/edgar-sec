"""Standard-namespace item types: a derived table merged under extension declarations."""

from __future__ import annotations

import dataclasses
import re
from typing import TYPE_CHECKING, Iterable, Mapping

from edgar_sec.engine.xbrl.schema.models import ConceptDeclaration

if TYPE_CHECKING:
    from edgar_sec.engine.xbrl.taxonomy.domain import DomainTaxonomy


@dataclasses.dataclass(frozen=True, slots=True)
class TextCoordinateRule:
    """The modifier a declared item type asserts, and the types that assert it."""

    modifier_id: str
    item_types: frozenset[str]


def coordinate_rule(
    taxonomy: DomainTaxonomy, item_type: str
) -> TextCoordinateRule | None:
    """Resolve the coordinate rule whose def asserts the given item type."""
    for modifier in taxonomy.subatomic_modifiers:
        if item_type in modifier.asserted_item_types:
            return TextCoordinateRule(
                modifier_id=modifier.modifier_id,
                item_types=frozenset(modifier.asserted_item_types),
            )
    return None


def text_coordinate_rule(taxonomy: DomainTaxonomy) -> TextCoordinateRule | None:
    """Resolve the text-coordinate rule from the def declaring asserted types."""
    return coordinate_rule(taxonomy, "textBlockItemType")


def percent_coordinate_rule(taxonomy: DomainTaxonomy) -> TextCoordinateRule | None:
    """Resolve the percent-coordinate rule from the def asserting percent types."""
    return coordinate_rule(taxonomy, "percentItemType")


_ITEM_TYPE_LOCAL_RE = re.compile(r"ItemType$")


def is_item_type(item_type: str | None) -> bool:
    """True when a type QName names an XBRL item type (the family suffix)."""
    local = item_type_local(item_type)
    return local is not None and _ITEM_TYPE_LOCAL_RE.search(local) is not None


def item_type_local(item_type: str | None) -> str | None:
    """Local part of an item-type QName (prefixes carry no family meaning)."""
    if item_type is None:
        return None
    return item_type.rsplit(":", 1)[-1]


NUMERIC_ITEM_TYPES: frozenset[str] = frozenset(
    {
        "decimalItemType",
        "monetaryItemType",
        "sharesItemType",
        "pureItemType",
        "integerItemType",
        "nonPositiveIntegerItemType",
        "negativeIntegerItemType",
        "longItemType",
        "intItemType",
        "shortItemType",
        "byteItemType",
        "nonNegativeIntegerItemType",
        "unsignedLongItemType",
        "unsignedIntItemType",
        "unsignedShortItemType",
        "unsignedByteItemType",
        "positiveIntegerItemType",
        "floatItemType",
        "doubleItemType",
        "percentItemType",
        "perShareItemType",
        "perUnitItemType",
        "areaItemType",
        "volumeItemType",
        "massItemType",
        "energyItemType",
        "flowItemType",
    }
)


def is_numeric_item_type(item_type: str | None) -> bool:
    """Whether a declared item type is in the closed numeric family."""
    return item_type_local(item_type) in NUMERIC_ITEM_TYPES


NON_ADDITIVE_ITEM_TYPES: frozenset[str] = frozenset(
    {"perShareItemType", "sharesItemType", "percentItemType"}
)


def is_non_additive_item_type(item_type: str | None) -> bool:
    """Whether a declared item type denotes a span average, not an accumulation.

    Per-share, share-count, and rate types average over their span, so
    differencing two cumulative spans cannot recover a sub-period.
    """
    return item_type_local(item_type) in NON_ADDITIVE_ITEM_TYPES


def merge_declarations(
    declarations: Iterable[ConceptDeclaration],
    table: Mapping[str, str],
) -> tuple[ConceptDeclaration, ...]:
    """Fill missing item types from the standard table; declarations win."""
    merged: list[ConceptDeclaration] = []
    for declaration in declarations:
        if declaration.item_type is None:
            item_type = table.get(declaration.concept_qname)
            if item_type is not None:
                declaration = dataclasses.replace(declaration, item_type=item_type)
        merged.append(declaration)
    return tuple(merged)


def declaration_for(
    qname: str,
    table: Mapping[str, str],
    declarations: Iterable[ConceptDeclaration] | Mapping[str, ConceptDeclaration] = (),
) -> ConceptDeclaration | None:
    """Effective declaration for a qname: extension first, table underneath."""
    if isinstance(declarations, Mapping):
        found = declarations.get(qname)
        declarations = (found,) if found is not None else ()
    for declaration in declarations:
        if declaration.concept_qname == qname:
            if declaration.item_type is None and qname in table:
                return dataclasses.replace(declaration, item_type=table[qname])
            return declaration
    item_type = table.get(qname)
    if item_type is None:
        return None
    return ConceptDeclaration(
        concept_qname=qname,
        name=qname.partition(":")[2],
        item_type=item_type,
    )

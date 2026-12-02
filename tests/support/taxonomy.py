"""Offline taxonomy doubles: minimal release-schema payloads."""

from __future__ import annotations


def taxonomy_schema_payload(
    namespace: str,
    elements: tuple[tuple[str, str], ...] = (
        ("Assets", "debit"),
        ("Liabilities", "credit"),
    ),
) -> bytes:
    """A minimal core XSD carrying the given elements as monetary items."""
    body = "".join(
        f'<xs:element name="{name}" type="xbrli:monetaryItemType" '
        f'substitutionGroup="xbrli:item" xbrli:periodType="instant" '
        f'xbrli:balance="{balance}"/>'
        for name, balance in elements
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" '
        'xmlns:xbrli="http://www.xbrl.org/2003/instance" '
        f'targetNamespace="{namespace}" elementFormDefault="qualified">'
        f"{body}</xs:schema>"
    ).encode("utf-8")


__all__ = ["taxonomy_schema_payload"]

"""Shared value helpers for the Form 13F text-era grammars."""

from __future__ import annotations

import re

from edgar_sec.domain.forms.families.form_13f.taxonomy import (
    FORM13F_INVESTMENT_DISCRETION_MAP,
)

_VALUE_SCALE = 1000
_NUMBER = re.compile(r"^[\d,]+(?:\.\d+)?$")
_MASKED_CUSIP_RE = re.compile(r"^[0-9A-Za-z]{6}#{3}$")
_DISCRETION_WORDS = frozenset(FORM13F_INVESTMENT_DISCRETION_MAP) | {"NO DISC"}
_DISCRETION_TOKENS = ("SOLE", "DFND", "OTR")
_MISALIGNED_DISCRETION = ("SH", "PRN", "PUT", "CALL")


def _clean(text: str) -> str:
    return text.strip().strip("_").strip()


def _to_int(text: str | None) -> int | None:
    if not text:
        return None
    try:
        return int(float(text.replace(",", "").replace("$", "")))
    except ValueError:
        return None


def _masked_cusip(text: str | None) -> str | None:
    """Masked identifier as filed: the six-character issuer prefix
    intact, the issue and check positions printed as ###."""
    if not text:
        return None
    compact = text.strip().replace(" ", "").replace("-", "")
    if not _MASKED_CUSIP_RE.match(compact):
        return None
    if not any(char.isdigit() for char in compact[:6]):
        return None
    return compact

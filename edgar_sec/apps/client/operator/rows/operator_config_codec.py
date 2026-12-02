"""Serializer for the operator config file form.

The inverse of operator_config's parser: a ParsedConfig becomes the
JSON-native dict parse_config accepts, with the format constants the
two sides share homed here.
"""

from __future__ import annotations

from dataclasses import MISSING, fields, is_dataclass
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from edgar_sec.apps.client.operator.operator_config import (
        ParsedConfig,
        SetPlan,
    )

ACCEPTED_FORMAT_VERSION = "1.0"
_SEED_KINDS = {
    "seed": "seed_query",
    "seed_query": "seed_query",
    "snapshot": "seed_snapshot",
    "seed_snapshot": "seed_snapshot",
    "company": "seed_company",
    "seed_company": "seed_company",
    "dataset": "seed_dataset",
    "seed_dataset": "seed_dataset",
}
_COMBINATORS = frozenset({"union", "intersect", "difference"})


def _encode_value(value: Any) -> Any:
    """One options value as JSON-native data."""
    if is_dataclass(value) and not isinstance(value, type):
        return _encode_options(value)
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (tuple, list)):
        return [_encode_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return [_encode_value(item) for item in sorted(value, key=repr)]
    if isinstance(value, dict):
        return {str(key): _encode_value(item) for key, item in value.items()}
    return value


def _field_default(item: Any) -> Any:
    if item.default is not MISSING:
        return item.default
    if item.default_factory is not MISSING:
        return item.default_factory()
    return MISSING


def _encode_options(options: Any) -> dict[str, Any]:
    """An options dataclass as a JSON-native dict decode_options reads back.

    A key equal to its field default is dropped: decode_options passes only
    present keys, so the constructor default restores the same value.
    """
    encoded: dict[str, Any] = {}
    for item in fields(options):
        value = _encode_value(getattr(options, item.name))
        default = _field_default(item)
        if default is not MISSING and value == _encode_value(default):
            continue
        encoded[item.name] = value
    return encoded


def _encode_set_plan(plan: SetPlan) -> dict[str, Any]:
    """One set declaration in file form, under its spec id as the kind key."""
    if plan.spec_id in _COMBINATORS:
        body = {"left": plan.options.left, "right": plan.options.right}
        return {plan.spec_id: body}
    if plan.spec_id not in _SEED_KINDS.values():
        raise ValueError(f"cannot encode set declaration kind: {plan.spec_id}")
    body = _encode_options(plan.options)
    body.pop("into", None)
    return {plan.spec_id: body}


def encode_config(parsed: ParsedConfig) -> dict[str, Any]:
    """Serialize a parsed config to the file form parse_config accepts."""
    return {
        "format_version": ACCEPTED_FORMAT_VERSION,
        "session": dict(parsed.session_decl),
        "sets": {plan.name: _encode_set_plan(plan) for plan in parsed.sets},
        "operations": [
            {"op": plan.spec_id, "options": _encode_options(plan.options)}
            for plan in parsed.operations
        ],
    }

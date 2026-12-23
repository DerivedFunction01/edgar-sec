"""Declarative relational specifications for snapshot tables.

Governs how delta tables combine with ancestors along a DAG lineage.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import pyarrow as pa

from edgar_sec.foundation.runtime.settings.parquet import DEFAULT_ROW_GROUP_SIZE

MergeStrategy = Literal["upsert", "append", "scoped_mask"]

IndexKey = str | tuple[str, ...]
"""One declared index key: a schema column, or a composite of columns."""

KEY_INDEX_SCHEMA = pa.schema(
    [
        ("key_value", pa.string()),
        ("part_path", pa.string()),
        ("row_group", pa.int64()),
        ("primary_key", pa.string()),
    ]
)
"""Rows of a `<relation>_key_index_<key>` relation: one row per source row."""


def key_columns(key: IndexKey) -> tuple[str, ...]:
    """Columns an index key spans, in declared order."""
    return (key,) if isinstance(key, str) else tuple(key)


def index_relation_name(relation_name: str, key: IndexKey) -> str:
    """Manifest relation name carrying the index for one declared key."""
    return f"{relation_name}_key_index_{'_'.join(key_columns(key))}"


@dataclass(frozen=True, slots=True)
class RelationSpec:
    """Declarative relational schema and merge contract for a snapshot table."""

    name: str
    schema: pa.Schema
    primary_key: tuple[str, ...]
    merge_strategy: MergeStrategy
    sort_order: tuple[str, ...]
    parent_relation: str | None = None
    parent_join_key: tuple[str, ...] | None = None
    tie_breaker_column: str | None = None
    tie_breaker_op: Literal["min", "max"] = "min"
    max_rows_per_part: int | None = DEFAULT_ROW_GROUP_SIZE
    entity_key: str | None = None
    index_keys: tuple[IndexKey, ...] = ()

    def __post_init__(self) -> None:
        if not self.name or not self.name.isidentifier():
            raise ValueError(f"invalid relation name: {self.name!r}")
        if not self.primary_key:
            raise ValueError(f"relation {self.name} must define a primary key")
        schema_names = set(self.schema.names)
        if self.entity_key and self.entity_key not in schema_names:
            raise ValueError(
                f"entity_key {self.entity_key!r} not in schema for {self.name}"
            )
        if self.max_rows_per_part is not None and self.max_rows_per_part <= 0:
            raise ValueError(
                f"max_rows_per_part must be positive, got {self.max_rows_per_part}"
            )
        for col in self.primary_key:
            if col not in schema_names:
                raise ValueError(
                    f"primary key column {col!r} not in schema for {self.name}"
                )
        for col in self.sort_order:
            if col not in schema_names:
                raise ValueError(f"sort column {col!r} not in schema for {self.name}")
        seen_index_relations: set[str] = set()
        for key in self.index_keys:
            cols = key_columns(key)
            if not cols:
                raise ValueError(f"empty index key on relation {self.name}")
            for col in cols:
                if col not in schema_names:
                    raise ValueError(
                        f"index key column {col!r} not in schema for {self.name}"
                    )
            rel = index_relation_name(self.name, key)
            if rel in seen_index_relations:
                raise ValueError(f"duplicate index key {key!r} on relation {self.name}")
            seen_index_relations.add(rel)
        if self.merge_strategy == "scoped_mask":
            if not self.parent_relation:
                raise ValueError(
                    f"scoped_mask relation {self.name} requires parent_relation"
                )
            if not self.parent_join_key:
                raise ValueError(
                    f"scoped_mask relation {self.name} requires parent_join_key"
                )
        if self.merge_strategy == "append" and self.tie_breaker_column:
            if self.tie_breaker_column not in schema_names:
                raise ValueError(
                    f"tie breaker {self.tie_breaker_column!r} not in schema"
                )
            if self.tie_breaker_op not in ("min", "max"):
                raise ValueError(f"invalid tie_breaker_op: {self.tie_breaker_op}")


__all__ = [
    "IndexKey",
    "KEY_INDEX_SCHEMA",
    "MergeStrategy",
    "RelationSpec",
    "index_relation_name",
    "key_columns",
]

"""Remote catalog root: a provider-backed DAG snapshots root with a local cache.

Fetches the catalog index into the cache on first use, prunes parts through the
catalog, and fetches only the pruned parts, so the existing digest-verifying
resolution runs unchanged on the materialized cache.
"""

from __future__ import annotations

from pathlib import Path

from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.infra.storage.dag.manifest import PartDescriptor
from edgar_sec.infra.storage.dag.paths import CATALOG_DB_NAME
from edgar_sec.infra.storage.remote.provider import RemoteObjectProvider


class RemoteCatalogRoot:
    """Materialize a provider-held snapshot DAG into a local snapshots-root cache."""

    def __init__(
        self,
        provider: RemoteObjectProvider,
        cache_root: Path | str,
        *,
        branch: str | None = None,
    ) -> None:
        self.provider = provider
        self.cache_root = Path(cache_root)
        self.branch = branch or None
        self._index_ready = False

    @property
    def snapshots_root(self) -> Path:
        """Local cache directory, shaped exactly like a DAG snapshots root."""
        return self.cache_root

    def open_catalog(self) -> DAGCatalog:
        """Fetch the catalog index into the cache and open it read-only."""
        self._ensure_index()
        return DAGCatalog(self.cache_root, read_only=True)

    def tip_snapshot_id(self) -> str:
        """Snapshot id the configured branch pointer names."""
        catalog = self.open_catalog()
        pointer = (
            catalog.read_pointer(self.branch) if self.branch else catalog.read_pointer()
        )
        if pointer is None:
            branch_label = self.branch or "default"
            raise ValueError(
                f"remote catalog from {self.provider.name} has no "
                f"{branch_label!r} branch pointer"
            )
        return str(pointer["snapshot_id"])

    def resolve_range(
        self,
        relation: str,
        min_key: str,
        max_key: str,
        *,
        verify_digests: bool = True,
    ) -> tuple[Path, ...]:
        """Fetch only the parts whose key range overlaps, and return their paths."""
        catalog = self.open_catalog()
        descriptors = catalog.prune_parts_for_range(
            self.tip_snapshot_id(), relation, min_key, max_key
        )
        return self._materialize(descriptors, verify_digests=verify_digests)

    def resolve_key(
        self,
        relation: str,
        key: str | tuple[str, ...],
        values: list[str],
        *,
        verify_digests: bool = True,
    ) -> dict[str, list[tuple[str, int, str]]]:
        """Resolve key values to (part path, row group, primary key) locators.

        Materializes only the overlapping index parts and the located source
        parts. Composite keys take their pre-encoded text form.
        """
        import pyarrow.parquet as pq

        from edgar_sec.infra.storage.dag.spec import index_relation_name, key_columns
        from edgar_sec.infra.storage.dag.working.key_index import encode_key_value

        if not values:
            return {}
        cols = key_columns(key)
        if len(cols) == 1:
            wanted = {encode_key_value((v,)) for v in values}
        else:
            wanted = set(values)
        wanted.discard(None)
        if not wanted:
            return {}
        encoded = sorted(w for w in wanted if w is not None)
        catalog = self.open_catalog()
        tip_id = self.tip_snapshot_id()
        index_rel = index_relation_name(relation, key)
        descriptors = catalog.prune_parts_for_range(
            tip_id, index_rel, encoded[0], encoded[-1]
        )
        index_paths = self._materialize(descriptors, verify_digests=verify_digests)
        found: dict[str, list[tuple[str, int, str]]] = {}
        source_paths: set[str] = set()
        for path in index_paths:
            data = pq.read_table(path).to_pydict()
            for i, kv in enumerate(data["key_value"]):
                if kv in wanted:
                    loc = (
                        str(data["part_path"][i]),
                        int(data["row_group"][i]),
                        str(data["primary_key"][i]),
                    )
                    found.setdefault(kv, []).append(loc)
                    source_paths.add(loc[0])
        if source_paths:
            active = catalog.get_active_parts(tip_id, {relation})
            self._materialize(
                [p for p in active if p.path in source_paths],
                verify_digests=verify_digests,
            )
        return found

    def resolve_relation(
        self, relation: str, *, verify_digests: bool = True
    ) -> tuple[Path, ...]:
        """Fetch every active part of a relation and resolve it via the catalog."""
        catalog = self.open_catalog()
        tip_id = self.tip_snapshot_id()
        self._materialize(
            catalog.get_active_parts(tip_id, {relation}),
            verify_digests=verify_digests,
        )
        return catalog.resolve_active_relation(
            tip_id, relation, verify_digests=verify_digests
        )

    def _ensure_index(self) -> None:
        if self._index_ready:
            return
        index_path = self.cache_root / CATALOG_DB_NAME
        if not index_path.is_file():
            self.cache_root.mkdir(parents=True, exist_ok=True)
            self.provider.fetch(CATALOG_DB_NAME, index_path)
        self._index_ready = True

    def _materialize(
        self, descriptors: list[PartDescriptor], *, verify_digests: bool
    ) -> tuple[Path, ...]:
        return tuple(
            self._materialize_part(part, verify_digests=verify_digests)
            for part in descriptors
        )

    def _materialize_part(self, part: PartDescriptor, *, verify_digests: bool) -> Path:
        root = self.cache_root.resolve()
        path = (root / part.path).resolve()
        if path != root and root not in path.parents:
            raise ValueError(f"DAG part escapes the catalog root: {part.path}")
        cache_hit = path.is_file() and (
            not verify_digests or self._digest_matches(path, part)
        )
        if not cache_hit:
            self.provider.fetch(part.path, path)
        if verify_digests and not self._digest_matches(path, part):
            raise ValueError(f"DAG part digest mismatch: {part.path}")
        if not path.is_file():
            raise ValueError(f"DAG part is missing: {part.path}")
        return path

    @staticmethod
    def _digest_matches(path: Path, part: PartDescriptor) -> bool:
        if not part.sha256:
            return True
        return path.is_file() and file_sha256(path) == part.sha256


__all__ = ["RemoteCatalogRoot"]

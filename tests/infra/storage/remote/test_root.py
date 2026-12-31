"""Remote catalog root tests over a hand-built DAG fixture store.

The fixture store is published with DAGCatalog itself; providers serve it from
a local directory or through a stubbed huggingface_hub module, never the network.
"""

from __future__ import annotations

import sqlite3
import sys
import types
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest

from edgar_sec.foundation.hashing import file_sha256
from edgar_sec.infra.storage.dag.catalog import DAGCatalog
from edgar_sec.infra.storage.dag.manifest import DAGNodeManifest, PartDescriptor
from edgar_sec.infra.storage.dag.paths import CATALOG_DB_NAME
from edgar_sec.infra.storage.remote.huggingface import (
    HuggingFaceBucketProvider,
    HuggingFaceDatasetProvider,
)
from edgar_sec.infra.storage.remote.local import LocalDirectoryProvider
from edgar_sec.infra.storage.remote.provider import (
    RemoteObjectProvider,
    RemoteUploadError,
)
from edgar_sec.infra.storage.remote.root import RemoteCatalogRoot

_SNAPSHOT_ID = "fixture-snapshot"
_RELATION = "filing_targets"
_BANDS = (
    ("0000000001", "0000000999"),
    ("0000001000", "0000001999"),
    ("0000002000", "0000002999"),
)


def _part_bytes(index: int) -> bytes:
    return f"fixture part {index}\n".encode() * (index + 2)


def _build_store(root: Path) -> list[str]:
    """Publish one checkpoint with three disjoint-range parts; return part paths."""
    descriptors: list[PartDescriptor] = []
    part_paths: list[str] = []
    for index, (key_min, key_max) in enumerate(_BANDS):
        relative = f"{_SNAPSHOT_ID}/{_RELATION}/part-{index:05d}.parquet"
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(_part_bytes(index))
        descriptors.append(
            PartDescriptor(
                path=relative,
                sha256=file_sha256(target),
                row_count=10,
                byte_size=target.stat().st_size,
                key_min=key_min,
                key_max=key_max,
            )
        )
        part_paths.append(relative)
    manifest = DAGNodeManifest(
        snapshot_id=_SNAPSHOT_ID,
        kind="checkpoint",
        parents=(),
        checkpoint_anchor_id=_SNAPSHOT_ID,
        lineage_depth=0,
        created_at="2026-01-01T00:00:00+00:00",
        relations={_RELATION: tuple(descriptors)},
        logical_fingerprint="fixture-fingerprint",
    )
    DAGCatalog(root).publish_node(manifest)
    with sqlite3.connect(root / CATALOG_DB_NAME) as con:
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    return part_paths


class _CountingProvider:
    """Wrap a provider and record every fetched relative path."""

    def __init__(self, inner: RemoteObjectProvider) -> None:
        self.inner = inner
        self.fetched: list[str] = []

    @property
    def name(self) -> str:
        return self.inner.name

    def fetch(self, relative_path: str, dest: Path) -> None:
        self.fetched.append(relative_path)
        self.inner.fetch(relative_path, dest)

    def put(self, relative_path: str, source: Path) -> None:
        self.inner.put(relative_path, source)

    def put_many(self, entries: Iterable[tuple[str, Path]]) -> None:
        self.inner.put_many(entries)


def _stub_hf_module(monkeypatch: pytest.MonkeyPatch, store_root: Path) -> None:
    """Install a fake huggingface_hub whose downloads read the fixture store."""

    def fake_download(**kwargs: object) -> str:
        return str(store_root / str(kwargs["filename"]))

    def fake_bucket_download(
        bucket_id: str,
        files: list[tuple[str, str]],
        *,
        raise_on_missing_files: bool = False,
        token: object = None,
    ) -> None:
        for remote, local in files:
            source = store_root / remote
            if not source.is_file():
                if raise_on_missing_files:
                    raise FileNotFoundError(remote)
                continue
            target = Path(local)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())

    def fake_upload_file(**kwargs: object) -> None:
        target = store_root / str(kwargs["path_in_repo"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(Path(str(kwargs["path_or_fileobj"])).read_bytes())

    def fake_batch_bucket_files(
        bucket_id: str,
        *,
        add: list[tuple[str, str]] | None = None,
        token: object = None,
    ) -> None:
        for source, remote in add or []:
            target = store_root / remote
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(Path(source).read_bytes())

    module = types.ModuleType("huggingface_hub")
    module.hf_hub_download = fake_download  # type: ignore[attr-defined]
    module.download_bucket_files = fake_bucket_download  # type: ignore[attr-defined]
    module.upload_file = fake_upload_file  # type: ignore[attr-defined]
    module.batch_bucket_files = fake_batch_bucket_files  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)


ProviderFactory = Callable[[Path], RemoteObjectProvider]


@pytest.fixture(params=["local", "huggingface", "huggingface-bucket"])
def provider_factory(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> ProviderFactory:
    """Yield a factory building each shipped provider over a fixture store."""
    if request.param == "local":
        return lambda store: LocalDirectoryProvider(store)

    def build_dataset(store: Path) -> RemoteObjectProvider:
        _stub_hf_module(monkeypatch, store)
        return HuggingFaceDatasetProvider("fixture/dataset")

    def build_bucket(store: Path) -> RemoteObjectProvider:
        _stub_hf_module(monkeypatch, store)
        return HuggingFaceBucketProvider("fixture/bucket")

    return build_bucket if request.param == "huggingface-bucket" else build_dataset


def test_ranged_lookup_fetches_only_the_pruned_part(
    tmp_path: Path, provider_factory: ProviderFactory
) -> None:
    """A ranged lookup pulls the index plus the single overlapping part."""
    store = tmp_path / "store"
    part_paths = _build_store(store)
    counting = _CountingProvider(provider_factory(store))
    root = RemoteCatalogRoot(counting, tmp_path / "cache")

    resolved = root.resolve_range(_RELATION, "0000001500", "0000001500")

    assert resolved == (tmp_path / "cache" / part_paths[1],)
    assert counting.fetched == [CATALOG_DB_NAME, part_paths[1]]
    assert not (tmp_path / "cache" / part_paths[0]).exists()
    assert not (tmp_path / "cache" / part_paths[2]).exists()


def test_verified_cache_entry_is_not_refetched(
    tmp_path: Path, provider_factory: ProviderFactory
) -> None:
    """A second identical lookup fetches nothing."""
    store = tmp_path / "store"
    _build_store(store)
    counting = _CountingProvider(provider_factory(store))
    root = RemoteCatalogRoot(counting, tmp_path / "cache")

    root.resolve_range(_RELATION, "0000001500", "0000001500")
    fetched_after_first = list(counting.fetched)
    root.resolve_range(_RELATION, "0000001500", "0000001500")

    assert counting.fetched == fetched_after_first


def test_corrupted_fetched_part_is_rejected(
    tmp_path: Path, provider_factory: ProviderFactory
) -> None:
    """A fetched part whose bytes diverge from the catalog digest is refused."""
    store = tmp_path / "store"
    part_paths = _build_store(store)
    (store / part_paths[1]).write_bytes(b"corrupted bytes")
    root = RemoteCatalogRoot(provider_factory(store), tmp_path / "cache")

    with pytest.raises(ValueError, match="digest mismatch"):
        root.resolve_range(_RELATION, "0000001500", "0000001500")


def test_resolve_relation_uses_catalog_resolution(
    tmp_path: Path, provider_factory: ProviderFactory
) -> None:
    """A full-relation resolve returns every active part in catalog order."""
    store = tmp_path / "store"
    part_paths = _build_store(store)
    root = RemoteCatalogRoot(provider_factory(store), tmp_path / "cache")

    resolved = root.resolve_relation(_RELATION)

    assert resolved == tuple(tmp_path / "cache" / p for p in part_paths)


def test_put_then_fetch_round_trips(
    tmp_path: Path, provider_factory: ProviderFactory
) -> None:
    """A stored object lands in the store and fetches back byte-identical."""
    store = tmp_path / "store"
    store.mkdir()
    provider = provider_factory(store)
    staged = tmp_path / "stage" / "x.bin"
    staged.parent.mkdir()
    staged.write_bytes(b"staged bytes")

    provider.put("raw/x.bin", staged)

    assert (store / "raw" / "x.bin").read_bytes() == b"staged bytes"
    fetched = tmp_path / "fetched.bin"
    provider.fetch("raw/x.bin", fetched)
    assert fetched.read_bytes() == b"staged bytes"


def test_put_many_stores_every_entry(
    tmp_path: Path, provider_factory: ProviderFactory
) -> None:
    """A batch add stores all of its entries under their paths."""
    store = tmp_path / "store"
    store.mkdir()
    provider = provider_factory(store)
    stage = tmp_path / "stage"
    stage.mkdir()
    entries = []
    for index in range(3):
        source = stage / f"f{index}.bin"
        source.write_bytes(f"bytes {index}".encode())
        entries.append((f"raw/f{index}.bin", source))

    provider.put_many(entries)

    for index in range(3):
        assert (store / "raw" / f"f{index}.bin").read_bytes() == (
            f"bytes {index}".encode()
        )


def test_put_of_a_missing_source_names_provider_and_path(
    tmp_path: Path, provider_factory: ProviderFactory
) -> None:
    """Storing a source that does not exist fails naming provider and path."""
    store = tmp_path / "store"
    store.mkdir()
    provider = provider_factory(store)

    with pytest.raises(RemoteUploadError, match="raw/x.bin"):
        provider.put("raw/x.bin", tmp_path / "stage" / "missing.bin")
    with pytest.raises(RemoteUploadError, match="no such local file"):
        provider.put_many([("raw/x.bin", tmp_path / "stage" / "missing.bin")])

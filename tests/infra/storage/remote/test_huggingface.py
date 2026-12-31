"""Hugging Face bucket provider tests, over a stubbed huggingface_hub module."""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from edgar_sec.infra.storage.remote.huggingface import HuggingFaceBucketProvider
from edgar_sec.infra.storage.remote.provider import (
    RemoteFetchError,
    RemoteUploadError,
)


def _stub_bucket_module(
    monkeypatch: pytest.MonkeyPatch, store_root: Path
) -> list[tuple[str, str]]:
    """Install a fake download_bucket_files reading the fixture store."""
    calls: list[tuple[str, str]] = []

    def fake_bucket_download(
        bucket_id: str,
        files: list[tuple[str, str]],
        *,
        raise_on_missing_files: bool = False,
        token: object = None,
    ) -> None:
        for remote, local in files:
            calls.append((bucket_id, remote))
            source = store_root / remote
            if not source.is_file():
                if raise_on_missing_files:
                    raise FileNotFoundError(remote)
                continue
            target = Path(local)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())

    module = types.ModuleType("huggingface_hub")
    module.download_bucket_files = fake_bucket_download  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)
    return calls


def _stub_bucket_upload_module(
    monkeypatch: pytest.MonkeyPatch, store_root: Path
) -> list[tuple[str, list[tuple[str, str]]]]:
    """Install a fake batch_bucket_files writing the fixture store."""
    calls: list[tuple[str, list[tuple[str, str]]]] = []

    def fake_batch_bucket_files(
        bucket_id: str,
        *,
        add: list[tuple[str, str]] | None = None,
        token: object = None,
    ) -> None:
        calls.append((bucket_id, list(add or [])))
        for source, remote in add or []:
            target = store_root / remote
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(Path(source).read_bytes())

    module = types.ModuleType("huggingface_hub")
    module.batch_bucket_files = fake_batch_bucket_files  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)
    return calls


def test_bucket_fetch_writes_the_object_atomically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = tmp_path / "store"
    (store / "parts").mkdir(parents=True)
    (store / "parts" / "a.parquet").write_bytes(b"bucket bytes")
    calls = _stub_bucket_module(monkeypatch, store)
    provider = HuggingFaceBucketProvider("fixture/bucket")

    dest = tmp_path / "cache" / "parts" / "a.parquet"
    provider.fetch("parts/a.parquet", dest)

    assert dest.read_bytes() == b"bucket bytes"
    assert calls == [("fixture/bucket", "parts/a.parquet")]
    assert provider.name == "huggingface bucket fixture/bucket"
    assert list(dest.parent.glob("*.tmp.*")) == []


def test_bucket_fetch_of_a_missing_object_names_provider_and_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = tmp_path / "store"
    store.mkdir()
    _stub_bucket_module(monkeypatch, store)
    provider = HuggingFaceBucketProvider("fixture/bucket")

    with pytest.raises(RemoteFetchError, match="huggingface bucket fixture/bucket"):
        provider.fetch("parts/missing.parquet", tmp_path / "cache" / "x.parquet")
    with pytest.raises(RemoteFetchError, match="parts/missing.parquet"):
        provider.fetch("parts/missing.parquet", tmp_path / "cache" / "x.parquet")


def test_bucket_fetch_without_the_sdk_names_provider_and_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = types.ModuleType("huggingface_hub")
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)
    provider = HuggingFaceBucketProvider("fixture/bucket")

    with pytest.raises(RemoteFetchError, match="not installed"):
        provider.fetch("parts/a.parquet", tmp_path / "cache" / "a.parquet")


def test_bucket_put_many_batch_adds_every_entry_in_one_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = tmp_path / "store"
    store.mkdir()
    calls = _stub_bucket_upload_module(monkeypatch, store)
    provider = HuggingFaceBucketProvider("fixture/bucket")
    stage = tmp_path / "stage"
    stage.mkdir()
    entries = []
    for name in ("a.bin", "b.bin"):
        source = stage / name
        source.write_bytes(f"bytes {name}".encode())
        entries.append((f"raw/{name}", source))

    provider.put_many(entries)

    assert len(calls) == 1
    bucket_id, adds = calls[0]
    assert bucket_id == "fixture/bucket"
    assert adds == [(str(source), f"raw/{source.name}") for _, source in entries]
    assert (store / "raw" / "a.bin").read_bytes() == b"bytes a.bin"
    assert (store / "raw" / "b.bin").read_bytes() == b"bytes b.bin"


def test_bucket_put_stores_a_single_object(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = tmp_path / "store"
    store.mkdir()
    calls = _stub_bucket_upload_module(monkeypatch, store)
    provider = HuggingFaceBucketProvider("fixture/bucket")
    staged = tmp_path / "stage.bin"
    staged.write_bytes(b"one")

    provider.put("raw/one.bin", staged)

    assert calls == [("fixture/bucket", [(str(staged), "raw/one.bin")])]
    assert (store / "raw" / "one.bin").read_bytes() == b"one"


def test_bucket_put_of_a_missing_source_names_provider_and_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = tmp_path / "store"
    store.mkdir()
    calls = _stub_bucket_upload_module(monkeypatch, store)
    provider = HuggingFaceBucketProvider("fixture/bucket")

    with pytest.raises(RemoteUploadError, match="huggingface bucket fixture/bucket"):
        provider.put("raw/x.bin", tmp_path / "missing.bin")
    with pytest.raises(RemoteUploadError, match="raw/x.bin"):
        provider.put_many([("raw/x.bin", tmp_path / "missing.bin")])
    assert calls == []


def test_bucket_put_without_the_sdk_names_provider_and_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = types.ModuleType("huggingface_hub")
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)
    provider = HuggingFaceBucketProvider("fixture/bucket")
    staged = tmp_path / "stage.bin"
    staged.write_bytes(b"one")

    with pytest.raises(RemoteUploadError, match="not installed"):
        provider.put("raw/one.bin", staged)

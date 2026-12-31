"""Hugging Face bucket provider tests, over a stubbed huggingface_hub module."""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from edgar_sec.infra.storage.remote.huggingface import HuggingFaceBucketProvider
from edgar_sec.infra.storage.remote.provider import RemoteFetchError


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

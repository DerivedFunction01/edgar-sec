"""Remote root factory tests: settings-driven construction, nothing hardcoded."""

from __future__ import annotations

from pathlib import Path

import pytest

from edgar_sec.foundation.runtime.settings import resolve_settings
from edgar_sec.infra.storage.remote.factory import (
    build_provider,
    remote_root_from_settings,
)
from edgar_sec.infra.storage.remote.huggingface import (
    HuggingFaceBucketProvider,
    HuggingFaceDatasetProvider,
)
from edgar_sec.infra.storage.remote.local import LocalDirectoryProvider


def test_no_provider_configured_means_no_remote_root() -> None:
    """Default settings resolve to no remote root, leaving local behavior intact."""
    resolved = resolve_settings(include=["storage.remote_root"], env={})

    assert resolved["storage.remote_root.provider"] == ""
    assert remote_root_from_settings(resolved) is None


def test_env_configures_local_remote_root(tmp_path: Path) -> None:
    """Environment values alone select and locate the local provider."""
    env = {
        "STORAGE_REMOTE_ROOT_PROVIDER": "local",
        "STORAGE_REMOTE_ROOT_SOURCE": str(tmp_path / "store"),
        "STORAGE_REMOTE_ROOT_CACHE_ROOT": str(tmp_path / "cache"),
    }
    resolved = resolve_settings(include=["storage.remote_root"], env=env)

    root = remote_root_from_settings(resolved)

    assert root is not None
    assert isinstance(root.provider, LocalDirectoryProvider)
    assert root.cache_root == tmp_path / "cache"


def test_build_provider_selects_implementation() -> None:
    """Each provider kind maps to its implementation; unknown kinds are refused."""
    assert isinstance(build_provider("local", "store"), LocalDirectoryProvider)
    assert isinstance(
        build_provider("huggingface", "owner/dataset"), HuggingFaceDatasetProvider
    )
    assert isinstance(
        build_provider("huggingface-bucket", "owner/bucket"),
        HuggingFaceBucketProvider,
    )
    with pytest.raises(ValueError, match="unknown remote root provider"):
        build_provider("carrier-pigeon", "coop")


def test_bucket_provider_requires_a_bucket_id() -> None:
    with pytest.raises(ValueError, match="requires a source bucket id"):
        build_provider("huggingface-bucket", "")


def test_env_configures_bucket_remote_root(tmp_path: Path) -> None:
    """Environment values alone select the bucket provider kind."""
    env = {
        "STORAGE_REMOTE_ROOT_PROVIDER": "huggingface-bucket",
        "STORAGE_REMOTE_ROOT_SOURCE": "owner/bucket",
        "STORAGE_REMOTE_ROOT_CACHE_ROOT": str(tmp_path / "cache"),
    }
    resolved = resolve_settings(include=["storage.remote_root"], env=env)

    root = remote_root_from_settings(resolved)

    assert root is not None
    assert isinstance(root.provider, HuggingFaceBucketProvider)
    assert root.provider.bucket_id == "owner/bucket"

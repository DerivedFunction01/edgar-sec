"""Build a remote root from resolved settings.

Reads the ``storage.remote_root`` settings group; an empty provider kind means
no remote root is configured and callers keep today's local resolution.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from edgar_sec.infra.storage.remote.huggingface import (
    HuggingFaceBucketProvider,
    HuggingFaceDatasetProvider,
)
from edgar_sec.infra.storage.remote.local import LocalDirectoryProvider
from edgar_sec.infra.storage.remote.provider import RemoteObjectProvider
from edgar_sec.infra.storage.remote.root import RemoteCatalogRoot

_PROVIDER_LOCAL = "local"
_PROVIDER_HUGGINGFACE = "huggingface"
_PROVIDER_HUGGINGFACE_BUCKET = "huggingface-bucket"
_DERIVED_CACHE_DIR = "remote_root"


def build_provider(
    kind: str,
    source: str,
    *,
    revision: str = "",
    token: str = "",
) -> RemoteObjectProvider:
    """Instantiate the provider implementation named by ``kind``."""
    normalized = kind.strip().lower()
    if normalized == _PROVIDER_LOCAL:
        if not source:
            raise ValueError("remote root provider 'local' requires a source directory")
        return LocalDirectoryProvider(Path(source))
    if normalized == _PROVIDER_HUGGINGFACE:
        if not source:
            raise ValueError(
                "remote root provider 'huggingface' requires a source repo id"
            )
        return HuggingFaceDatasetProvider(
            source,
            revision=revision or None,
            token=token or None,
        )
    if normalized == _PROVIDER_HUGGINGFACE_BUCKET:
        if not source:
            raise ValueError(
                "remote root provider 'huggingface-bucket' requires a source bucket id"
            )
        return HuggingFaceBucketProvider(
            source,
            token=token or None,
        )
    raise ValueError(f"unknown remote root provider kind: {kind!r}")


def remote_root_from_settings(
    resolved: Mapping[str, object],
) -> RemoteCatalogRoot | None:
    """Return the configured remote root, or None when none is configured."""
    kind = str(resolved.get("storage.remote_root.provider", "") or "").strip()
    if not kind:
        return None
    provider = build_provider(
        kind,
        str(resolved.get("storage.remote_root.source", "") or ""),
        revision=str(resolved.get("storage.remote_root.revision", "") or ""),
        token=str(resolved.get("storage.remote_root.token", "") or ""),
    )
    cache_setting = resolved.get("storage.remote_root.cache_root", "")
    if cache_setting:
        cache_root = Path(str(cache_setting))
    else:
        cache_base = Path(str(resolved.get("cache.root", "") or "."))
        cache_root = cache_base / _DERIVED_CACHE_DIR
    branch = str(resolved.get("storage.remote_root.branch", "") or "").strip()
    return RemoteCatalogRoot(provider, cache_root, branch=branch or None)


__all__ = ["build_provider", "remote_root_from_settings"]

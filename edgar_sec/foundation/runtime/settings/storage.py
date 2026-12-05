"""Remote storage root settings, shared by every DAG-backed pipeline.

``storage.remote_root.provider`` -> ``STORAGE_REMOTE_ROOT_PROVIDER``; an empty
provider disables the remote root and local resolution applies unchanged.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from . import SettingSpec


def get_storage_specs() -> dict[str, dict[str, SettingSpec]]:
    """Return settings specifications for remote storage roots."""
    from . import SettingSpec

    return {
        "storage": {
            "remote_root": {
                "provider": SettingSpec(
                    value_type=str,
                    default="",
                    env=True,
                    config=True,
                    description=(
                        "remote root provider kind (e.g. local, huggingface);"
                        " empty disables the remote root"
                    ),
                ),
                "source": SettingSpec(
                    value_type=str,
                    default="",
                    env=True,
                    config=True,
                    description=(
                        "provider-specific root locator: a directory for the"
                        " local provider, a dataset repo id for huggingface"
                    ),
                ),
                "revision": SettingSpec(
                    value_type=str,
                    default="",
                    env=True,
                    config=True,
                    description=(
                        "provider revision or ref to read; empty means the"
                        " provider's default revision"
                    ),
                ),
                "branch": SettingSpec(
                    value_type=str,
                    default="",
                    env=True,
                    config=True,
                    description=(
                        "DAG branch pointer to follow; empty means the"
                        " catalog's default branch"
                    ),
                ),
                "cache_root": SettingSpec(
                    value_type=Path,
                    default="",
                    env=True,
                    config=True,
                    machine_local=True,
                    description=(
                        "local snapshots-root cache for fetched objects;"
                        " empty means a derived directory under the cache root"
                    ),
                ),
                "token": SettingSpec(
                    value_type=str,
                    default="",
                    env=True,
                    secret=True,
                    description=(
                        "provider access token; empty means the provider's own"
                        " ambient credential resolution"
                    ),
                ),
            },
        },
    }


__all__ = ["get_storage_specs"]

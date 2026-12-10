"""Shared runtime resource, work-unit, and read-batch settings."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

from ..resources import (
    DEFAULT_MEMORY_FRACTION,
    DEFAULT_WORKER_MEMORY_MIB,
    DEFAULT_WORKER_MEMORY_SAFETY,
)
from .validators import (
    validate_fraction,
    validate_non_negative_int,
    validate_positive_int,
)

if TYPE_CHECKING:
    from . import SettingSpec

DEFAULT_CHUNK_SIZE = 1000
DEFAULT_READ_BATCH_SIZE = 4096


def _default_threads(resolved: dict) -> int:
    from ..resources import per_connection_threads

    share = int(resolved.get("runtime.thread_share", 0) or 0)
    connections = int(resolved.get("runtime.connections", 1) or 1)
    return per_connection_threads(share or None, connections)


def _default_workers(resolved: dict) -> int:
    from ..resources import auto_worker_count, available_memory_bytes

    return auto_worker_count(
        available_memory_bytes(),
        worker_memory_mib=int(
            resolved.get("runtime.worker_memory_mib", DEFAULT_WORKER_MEMORY_MIB)
        ),
        safety_fraction=float(
            resolved.get("runtime.worker_memory_safety", DEFAULT_WORKER_MEMORY_SAFETY)
        ),
    )


def _default_memory_limit(resolved: dict) -> str:
    from ..resources import default_memory_limit

    fraction = resolved.get("runtime.memory_fraction")
    if fraction is None:
        return default_memory_limit()
    return default_memory_limit(float(fraction))


def _default_temp_directory() -> str:
    return str(Path(tempfile.gettempdir()) / "edgar-sec-spill")


def resolve_read_batch_size(value: int | None = None) -> int:
    if value is not None:
        try:
            validate_positive_int(value)
        except ValueError as exc:
            raise ValueError("batch_size must be positive") from exc
        return value
    from . import resolve_settings

    return int(resolve_settings(include=("runtime",))["runtime.read_batch_size"])


def get_runtime_specs() -> dict[str, dict[str, SettingSpec]]:
    from . import SettingSpec

    return {
        "runtime": {
            "worker_memory_mib": SettingSpec(
                value_type=int,
                default=DEFAULT_WORKER_MEMORY_MIB,
                env=True,
                machine_local=True,
                validate=validate_positive_int,
                description="peak memory estimate per worker process (MiB)",
            ),
            "worker_memory_safety": SettingSpec(
                value_type=float,
                default=DEFAULT_WORKER_MEMORY_SAFETY,
                env=True,
                machine_local=True,
                validate=validate_fraction,
                description="available-memory safety fraction for automatic workers",
            ),
            "workers": SettingSpec(
                value_type=int,
                default=_default_workers,
                env=True,
                cli=True,
                machine_local=True,
                validate=validate_positive_int,
                description="worker processes; memory-derived when unset",
            ),
            "chunk_size": SettingSpec(
                value_type=int,
                default=DEFAULT_CHUNK_SIZE,
                env=True,
                cli=True,
                validate=validate_positive_int,
                description="source rows per resumable work unit (chunk)",
            ),
            "read_batch_size": SettingSpec(
                value_type=int,
                default=DEFAULT_READ_BATCH_SIZE,
                env=True,
                machine_local=True,
                validate=validate_positive_int,
                description="rows read per batch when callers do not specify a size",
            ),
            "thread_share": SettingSpec(
                value_type=int,
                default=0,
                env=True,
                machine_local=True,
                validate=validate_non_negative_int,
                description="thread share stamped for this job by the venue envelope; 0 = no share stamped",
            ),
            "connections": SettingSpec(
                value_type=int,
                default=1,
                env=True,
                machine_local=True,
                validate=validate_positive_int,
                description="declared storage connections this job holds; the thread share divides across them",
            ),
            "threads": SettingSpec(
                value_type=int,
                default=_default_threads,
                env=True,
                cli=True,
                machine_local=True,
                validate=validate_positive_int,
                description="threads per connection for engine staging; the stamped thread share divided across the declared connections when a share is stamped, machine-derived otherwise",
            ),
            "memory_fraction": SettingSpec(
                value_type=float,
                default=DEFAULT_MEMORY_FRACTION,
                env=True,
                machine_local=True,
                validate=validate_fraction,
                description="fraction of physical memory used to derive the memory limit",
            ),
            "memory_limit": SettingSpec(
                value_type=str,
                default=_default_memory_limit,
                env=True,
                cli=True,
                machine_local=True,
                description="explicit memory limit (e.g. 2GB)",
            ),
            "temp_directory": SettingSpec(
                value_type=str,
                default=_default_temp_directory,
                env=True,
                machine_local=True,
                description="runtime scratch/spill directory; machine-derived when unset",
            ),
        },
    }


__all__ = [
    "DEFAULT_CHUNK_SIZE",
    "DEFAULT_READ_BATCH_SIZE",
    "get_runtime_specs",
    "resolve_read_batch_size",
]

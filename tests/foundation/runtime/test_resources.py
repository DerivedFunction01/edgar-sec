"""Unit tests for foundation.runtime.resources."""

from __future__ import annotations

from pathlib import Path

from edgar_sec.foundation.runtime.resources import (
    auto_worker_count,
    available_memory_bytes,
    default_cpu_cores,
    default_memory_limit,
    default_threads,
    derive_resources,
    per_connection_threads,
    usable_memory_bytes,
)


def test_memory_probes_are_positive() -> None:
    avail = available_memory_bytes()
    assert avail > 0

    usable = usable_memory_bytes(avail)
    assert 0 <= usable <= avail

    assert default_memory_limit().endswith("MiB")


def test_cpu_and_thread_counts_are_at_least_one() -> None:
    assert default_cpu_cores() >= 1
    assert default_threads() >= 1


def test_auto_worker_count_is_bounded_by_cores_and_memory() -> None:
    avail = available_memory_bytes()
    cores = default_cpu_cores()
    workers = auto_worker_count(avail, worker_memory_mib=512, cpu_cores=cores)
    assert 1 <= workers <= cores


def test_auto_worker_count_never_zero_under_tight_memory() -> None:
    assert auto_worker_count(1, worker_memory_mib=512) == 1


def test_usable_memory_bytes_rejects_bad_arguments() -> None:
    for kwargs in (
        {"safety_fraction": 0.0},
        {"safety_fraction": 1.5},
        {"reserve_bytes": -1},
    ):
        try:
            usable_memory_bytes(1000, **kwargs)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {kwargs}")


def test_derive_resources_produces_usable_profile() -> None:
    res = derive_resources()
    assert res.cpu_cores >= 1
    assert res.worker_threads >= 1
    assert res.workers >= 1
    assert res.memory_limit_mb >= 256
    assert res.temp_dir.is_dir()
    assert Path(res.temp_directory).is_dir()


def test_derive_resources_honors_thread_override() -> None:
    res = derive_resources(requested_threads=1)
    assert res.threads == 1
    assert res.workers == 1


def test_per_connection_threads_divides_the_share() -> None:
    assert per_connection_threads(8, 2) == 4
    assert per_connection_threads(8, 2) * 2 == 8
    assert per_connection_threads(9, 3) == 3


def test_per_connection_threads_floors_at_one() -> None:
    assert per_connection_threads(3, 4) == 1


def test_per_connection_threads_falls_back_without_a_share() -> None:
    assert per_connection_threads(None, 2, fallback=5) == 5
    assert per_connection_threads(0, 2, fallback=5) == 5
    assert per_connection_threads(None, 2) == default_threads()


def test_per_connection_threads_rejects_bad_arguments() -> None:
    for share, connections in ((8, 0), (-1, 2)):
        try:
            per_connection_threads(share, connections)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {(share, connections)}")


def test_derive_resources_divides_a_stamped_share_across_connections() -> None:
    res = derive_resources(
        cli_overrides={"runtime.thread_share": 8, "runtime.connections": 2}
    )
    assert res.threads == 4
    assert res.threads * 2 == 8


def test_derive_resources_reads_the_share_from_the_environment() -> None:
    res = derive_resources(
        env={"RUNTIME_THREAD_SHARE": "9", "RUNTIME_CONNECTIONS": "3"}
    )
    assert res.threads == 3


def test_derive_resources_without_a_share_keeps_machine_threads() -> None:
    res = derive_resources(env={"RUNTIME_THREAD_SHARE": "0"})
    assert res.threads == default_threads()


def test_worker_ceiling_is_independent_of_configured_worker_override() -> None:
    res = derive_resources(cli_overrides={"runtime.workers": 1000})
    assert res.workers == 1000
    assert res.worker_ceiling < res.workers
    assert 1 <= res.worker_ceiling <= res.cpu_cores

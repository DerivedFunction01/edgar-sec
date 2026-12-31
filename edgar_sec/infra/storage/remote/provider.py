"""Provider interface for remote catalog objects.

A provider fetches one object, named by its catalog-relative path, into a
local file, and stores local files back by path. The resolver core depends
only on this protocol, never on a vendor SDK.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Protocol, runtime_checkable


class RemoteFetchError(RuntimeError):
    """A provider could not fetch a catalog object; the message names both."""


class RemoteUploadError(RuntimeError):
    """A provider could not store an object; the message names both."""


@runtime_checkable
class RemoteObjectProvider(Protocol):
    """Fetch-by-path and put-by-path access to one remote catalog store."""

    @property
    def name(self) -> str:
        """Human-readable provider identity, used in error messages."""
        ...

    def fetch(self, relative_path: str, dest: Path) -> None:
        """Write the object at ``relative_path`` to ``dest``, atomically.

        Raises RemoteFetchError naming the provider and the path on failure.
        """
        ...

    def put(self, relative_path: str, source: Path) -> None:
        """Store the local file ``source`` at ``relative_path``.

        Raises RemoteUploadError naming the provider and the path on failure.
        """
        ...

    def put_many(self, entries: Iterable[tuple[str, Path]]) -> None:
        """Store each ``(relative_path, source)`` pair, batch where supported.

        Raises RemoteUploadError naming the provider and the failing path.
        """
        ...


__all__ = ["RemoteFetchError", "RemoteObjectProvider", "RemoteUploadError"]

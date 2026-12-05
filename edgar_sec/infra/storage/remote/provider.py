"""Provider interface for remote catalog objects.

A provider fetches one object, named by its catalog-relative path, into a local
file. The resolver core depends only on this protocol, never on a vendor SDK.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable


class RemoteFetchError(RuntimeError):
    """A provider could not fetch a catalog object; the message names both."""


@runtime_checkable
class RemoteObjectProvider(Protocol):
    """Fetch-by-path access to one remote catalog store."""

    @property
    def name(self) -> str:
        """Human-readable provider identity, used in error messages."""
        ...

    def fetch(self, relative_path: str, dest: Path) -> None:
        """Write the object at ``relative_path`` to ``dest``, atomically.

        Raises RemoteFetchError naming the provider and the path on failure.
        """
        ...


__all__ = ["RemoteFetchError", "RemoteObjectProvider"]

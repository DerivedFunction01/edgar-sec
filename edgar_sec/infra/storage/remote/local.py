"""Local-directory provider: serves a catalog store held in a plain directory.

Doubles as the restore-from-disk source and as the offline test provider.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from collections.abc import Iterable

from edgar_sec.infra.storage.remote.provider import (
    RemoteFetchError,
    RemoteUploadError,
)


class LocalDirectoryProvider:
    """Fetch and store catalog objects as files in a local directory tree."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)

    @property
    def name(self) -> str:
        return f"local directory {self.root}"

    def _contained(
        self, relative_path: str, error: type[RemoteFetchError | RemoteUploadError]
    ) -> Path:
        target = (self.root / relative_path).resolve()
        base = self.root.resolve()
        if target != base and base not in target.parents:
            raise error(
                f"{self.name}: catalog path escapes the provider root: {relative_path}"
            )
        return target

    def fetch(self, relative_path: str, dest: Path) -> None:
        """Copy ``relative_path`` from the directory tree onto ``dest``."""
        source = self._contained(relative_path, RemoteFetchError)
        if not source.is_file():
            raise RemoteFetchError(
                f"{self.name}: no such catalog object: {relative_path}"
            )
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest.with_name(f"{dest.name}.tmp.{os.getpid()}")
        try:
            shutil.copyfile(source, tmp_path)
            os.replace(tmp_path, dest)
        except OSError as exc:
            raise RemoteFetchError(
                f"{self.name}: failed to fetch {relative_path}: {exc}"
            ) from exc
        finally:
            tmp_path.unlink(missing_ok=True)

    def put(self, relative_path: str, source: Path) -> None:
        """Copy the local file ``source`` into the tree at ``relative_path``."""
        if not source.is_file():
            raise RemoteUploadError(
                f"{self.name}: no such local file to store: "
                f"{relative_path} (source {source})"
            )
        target = self._contained(relative_path, RemoteUploadError)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = target.with_name(f"{target.name}.tmp.{os.getpid()}")
        try:
            shutil.copyfile(source, tmp_path)
            os.replace(tmp_path, target)
        except OSError as exc:
            raise RemoteUploadError(
                f"{self.name}: failed to store {relative_path}: {exc}"
            ) from exc
        finally:
            tmp_path.unlink(missing_ok=True)

    def put_many(self, entries: Iterable[tuple[str, Path]]) -> None:
        """Store each entry in order; the first failure stops the batch."""
        for relative_path, source in entries:
            self.put(relative_path, source)


__all__ = ["LocalDirectoryProvider"]

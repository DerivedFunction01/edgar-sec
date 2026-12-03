"""Local-directory provider: serves a catalog store held in a plain directory.

Doubles as the restore-from-disk source and as the offline test provider.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from edgar_sec.infra.storage.remote.provider import RemoteFetchError


class LocalDirectoryProvider:
    """Fetch catalog objects by copying them out of a local directory tree."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)

    @property
    def name(self) -> str:
        return f"local directory {self.root}"

    def fetch(self, relative_path: str, dest: Path) -> None:
        """Copy ``relative_path`` from the directory tree onto ``dest``."""
        source = (self.root / relative_path).resolve()
        base = self.root.resolve()
        if source != base and base not in source.parents:
            raise RemoteFetchError(
                f"{self.name}: catalog path escapes the provider root: {relative_path}"
            )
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


__all__ = ["LocalDirectoryProvider"]

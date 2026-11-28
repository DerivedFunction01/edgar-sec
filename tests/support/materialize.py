"""Atomic materialization of shared, content-keyed fixture directories."""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path


def _reclaim_stale(root: Path) -> None:
    """Move a sentinel-less leftover dir aside and delete it, best effort."""
    try:
        aside = Path(tempfile.mkdtemp(prefix=f".{root.name}.stale-", dir=root.parent))
        aside.rmdir()
        os.rename(root, aside)
    except OSError:
        return
    shutil.rmtree(aside, ignore_errors=True)


def materialize_dir(root: Path, sentinel: str, write: Callable[[Path], object]) -> Path:
    """Materialize ``root``: build in a private sibling, then rename into place.
    Concurrent builders race only at the rename; losers reuse the winner's dir.
    """
    if (root / sentinel).is_file():
        return root
    root.parent.mkdir(parents=True, exist_ok=True)
    for _attempt in range(5):
        staging = Path(tempfile.mkdtemp(prefix=f".{root.name}.tmp-", dir=root.parent))
        try:
            write(staging)
            try:
                os.rename(staging, root)
            except OSError:
                shutil.rmtree(staging, ignore_errors=True)
                if (root / sentinel).is_file():
                    return root
                _reclaim_stale(root)
                continue
            return root
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
    return root


__all__ = ["materialize_dir"]

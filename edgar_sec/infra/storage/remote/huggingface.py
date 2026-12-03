"""Hugging Face datasets provider for remote catalog objects.

``huggingface_hub`` is an optional dependency, imported lazily inside fetch so
importing this module (or the resolver core) never requires it installed.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from edgar_sec.infra.storage.remote.provider import RemoteFetchError

_REPO_TYPE = "dataset"


class HuggingFaceDatasetProvider:
    """Fetch catalog objects from one Hugging Face dataset repository."""

    def __init__(
        self,
        repo_id: str,
        *,
        revision: str | None = None,
        token: str | None = None,
    ) -> None:
        self.repo_id = repo_id
        self.revision = revision
        self.token = token

    @property
    def name(self) -> str:
        return f"huggingface dataset {self.repo_id}"

    def fetch(self, relative_path: str, dest: Path) -> None:
        """Download ``relative_path`` from the dataset repo onto ``dest``."""
        try:
            from huggingface_hub import hf_hub_download
        except ImportError as exc:
            raise RemoteFetchError(
                f"{self.name}: huggingface_hub is not installed; "
                f"cannot fetch {relative_path}"
            ) from exc
        try:
            downloaded = hf_hub_download(
                repo_id=self.repo_id,
                repo_type=_REPO_TYPE,
                filename=relative_path,
                revision=self.revision,
                token=self.token,
            )
        except Exception as exc:
            raise RemoteFetchError(
                f"{self.name}: failed to fetch {relative_path}: {exc}"
            ) from exc
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest.with_name(f"{dest.name}.tmp.{os.getpid()}")
        try:
            shutil.copyfile(downloaded, tmp_path)
            os.replace(tmp_path, dest)
        except OSError as exc:
            raise RemoteFetchError(
                f"{self.name}: failed to fetch {relative_path}: {exc}"
            ) from exc
        finally:
            tmp_path.unlink(missing_ok=True)


__all__ = ["HuggingFaceDatasetProvider"]

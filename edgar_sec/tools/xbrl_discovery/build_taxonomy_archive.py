"""Build the per-vintage taxonomy archive from the official releases.

Thin CLI over the library builder
(``edgar_sec.engine.xbrl.taxonomy.archive_build``), writing one parquet
slice per (taxonomy, version) under the taxonomy archive dir.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from edgar_sec.engine.xbrl.paths import resolve_xbrl_paths
from edgar_sec.engine.xbrl.taxonomy.archive_build import build

__all__ = ["build", "main"]


def main() -> int:
    """Build the archive into the taxonomy directory (or --out-dir)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=Path.home() / "workspace" / "xbrl-triage" / "taxonomy-archive-src",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=resolve_xbrl_paths().default_taxonomy_archive_dir,
    )
    args = parser.parse_args()
    total = build(args.cache_dir, args.out_dir)
    print(f"wrote {total} rows -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Scanner flagging personal denylist literals in tracked text.
Flags a tracked line containing a provisioned literal; no list, no
findings. A sha-bound companion beside the list suppresses accepted
(path, list line) findings to notices; the list itself is exempt."""

from __future__ import annotations

import os
from pathlib import Path

from ...hashing import file_sha256, is_sha256_hex_digest
from ..base import SEVERITY_NOTICE, Scanner, ScannerFinding
from ..files import tracked_paths
from ..lines import finding

DENYLIST_ENV_VAR = "STARTER_DENYLIST_FILE"
DEFAULT_DENYLIST_PATH = Path("var/config/denylist.txt")
ACCEPTANCES_NAME = "denylist-acceptances"

SCAN_SUFFIXES = (
    ".py",
    ".md",
    ".toml",
    ".yaml",
    ".yml",
    ".json",
    ".ts",
    ".tsx",
    ".js",
    ".mjs",
    ".sh",
    ".tmpl",
    ".txt",
)
SCAN_NAMES = frozenset({".gitignore"})

# The mirror tests seed a fake literal in their own source to pin
# behaviour; that source is not content under scan.
EXCLUDED_PREFIX = "tests/foundation/scanners/"


def _resolve_denylist(root: Path) -> Path | None:
    """The denylist in force: the env-named file, else the default."""
    raw = os.environ.get(DENYLIST_ENV_VAR)
    if raw:
        return Path(raw)
    default = root / DEFAULT_DENYLIST_PATH
    if default.is_file():
        return default
    return None


def _load_denylist(root: Path) -> list[tuple[int, str]]:
    """Provisioned (list line number, literal) pairs; empty if none."""
    denylist_path = _resolve_denylist(root)
    if denylist_path is None:
        return []
    try:
        lines = denylist_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    pairs: list[tuple[int, str]] = []
    for lineno, line in enumerate(lines, start=1):
        literal = line.strip()
        if literal and not literal.startswith("#"):
            pairs.append((lineno, literal))
    return pairs


def _load_acceptances(denylist_path: Path) -> frozenset[tuple[str, int]]:
    """Accepted (path, list line) pairs; empty unless the companion binds.
    The companion sits beside the list, sha-bound to it; a mismatch or
    any malformed line leaves it unbound."""
    companion = denylist_path.parent / ACCEPTANCES_NAME
    try:
        lines = companion.read_text(encoding="utf-8").splitlines()
    except OSError:
        return frozenset()
    if not lines:
        return frozenset()
    stated = lines[0].strip().lower()
    if not is_sha256_hex_digest(stated):
        return frozenset()
    try:
        actual = file_sha256(denylist_path)
    except OSError:
        return frozenset()
    if stated != actual:
        return frozenset()
    accepted: set[tuple[str, int]] = set()
    for raw in lines[1:]:
        parts = raw.split("\t")
        if len(parts) != 2 or not parts[0] or not parts[1].isdigit():
            return frozenset()
        number = int(parts[1])
        if number < 1:
            return frozenset()
        accepted.add((parts[0], number))
    return frozenset(accepted)


def _read_lines(path: Path) -> list[str] | None:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def _in_population(path: Path) -> bool:
    return path.suffix in SCAN_SUFFIXES or path.name in SCAN_NAMES


def _walk(root: Path) -> list[Path]:
    """Walk-mode candidates when no tracked listing is available."""
    found: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or not _in_population(path):
            continue
        parts = path.relative_to(root).parts
        if any(part.startswith(".") for part in parts[:-1]):
            continue
        found.append(path)
    return found


def population(root: Path) -> list[Path]:
    """Tracked text files, the scanner mirror tests excluded."""
    tracked = tracked_paths(root)
    if tracked is not None:
        candidates = [root / name for name in tracked]
    else:
        candidates = _walk(root)
    files: list[Path] = []
    for path in candidates:
        if not _in_population(path) or not path.is_file():
            continue
        relpath = path.relative_to(root).as_posix()
        if relpath.startswith(EXCLUDED_PREFIX):
            continue
        files.append(path)
    return files


def _suppressed(relpath: str, lineno: int, list_line: int) -> ScannerFinding:
    return ScannerFinding(
        scanner="denylist",
        source="static",
        path=relpath,
        line=lineno,
        message=(
            "personal denylist literal suppressed by acceptance"
            f" (path {relpath}, list line {list_line}; content withheld)"
        ),
        hint=(
            "Accepted finding: the companion file beside the denylist"
            " names this (path, list line) pair."
        ),
        severity=SEVERITY_NOTICE,
    )


def scan_tree(root: Path) -> list[ScannerFinding]:
    """Scan one tree root and return the denylist findings."""
    findings: list[ScannerFinding] = []
    pairs = _load_denylist(root)
    if not pairs:
        return findings
    denylist_path = _resolve_denylist(root)
    accepted: frozenset[tuple[str, int]] = frozenset()
    if denylist_path is not None:
        accepted = _load_acceptances(denylist_path)
    denylist_real = None
    if denylist_path is not None:
        try:
            denylist_real = denylist_path.resolve()
        except OSError:
            denylist_real = None
    for path in population(root):
        if denylist_real is not None:
            try:
                if path.resolve() == denylist_real:
                    continue
            except OSError:
                pass
        lines = _read_lines(path)
        if lines is None:
            continue
        relpath = path.relative_to(root).as_posix()
        for lineno, line in enumerate(lines, start=1):
            matched = sorted(
                {number for number, literal in pairs if literal in line}
            )
            if not matched:
                continue
            if all((relpath, number) in accepted for number in matched):
                for number in matched:
                    findings.append(_suppressed(relpath, lineno, number))
                continue
            # Never include the literal or the line content here.
            findings.append(
                finding(
                    "denylist",
                    relpath,
                    lineno,
                    "personal denylist literal present (content withheld)",
                    "Remove the literal; personal literals live only in"
                    " the untracked denylist file.",
                )
            )
    return findings


def scan_denylist() -> list[ScannerFinding]:
    """Report denylist literals in the current tree's tracked text."""
    return scan_tree(Path.cwd())


SCANNER = Scanner(
    name="denylist",
    description="no personal denylist literals in tracked content",
    run=scan_denylist,
)

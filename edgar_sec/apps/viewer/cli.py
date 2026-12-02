"""Command entry for the dataset viewer.

The bind address defaults to loopback as a refusal of remote access: the viewer serves
whole filings, so a remote bind is a deliberate ``--host``.

The built UI is generated at start when missing: ``dist/`` is gitignored, so a fresh
tree has none, and starting into the JSON placeholder by default would serve a broken
viewer silently. ``--allow-unbuilt`` is the explicit opt-out; ``--api-only`` never
needs the build (the vite dev server serves the UI instead).
"""

from __future__ import annotations

import argparse
import logging
import shutil
import subprocess
from pathlib import Path

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8500

UI_DIR = Path(__file__).parent / "ui"
UI_DIST = UI_DIR / "dist"

# (install, build) argv per package manager, in preference order. Both routes run the
# project's own build script; bun is preferred only because the lockfile is bun's.
_BUILD_COMMANDS: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("bun", ("bun", "install"), ("bun", "run", "build")),
    ("npm", ("npm", "install"), ("npm", "run", "build")),
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m edgar_sec.apps.viewer.cli",
        description="Serve the read-only dataset viewer (API + built UI).",
    )
    parser.add_argument(
        "--artifacts",
        dest="artifacts_root",
        default=None,
        help="artifacts workspace (default: the resolved project artifacts root)",
    )
    parser.add_argument(
        "--host",
        default=DEFAULT_HOST,
        help=f"bind address (default: {DEFAULT_HOST}; remote binds are deliberate)",
    )
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument(
        "--api-only",
        action="store_true",
        help="serve the API without the built UI (pair with the vite dev server)",
    )
    parser.add_argument(
        "--allow-unbuilt",
        action="store_true",
        help=(
            "start even if the UI is not built, serving a JSON placeholder at / "
            "(default: build the UI at start when dist/ is missing)"
        ),
    )
    return parser


def build_ui(ui_dir: Path = UI_DIR) -> str:
    """Build the UI in ``ui_dir``; return the command line used, or refuse loudly.

    The refusal names the build command and its failure: a viewer that cannot build
    its UI must not start into the placeholder as if nothing were wrong.
    """
    for manager, install_cmd, build_cmd in _BUILD_COMMANDS:
        if shutil.which(manager) is None:
            continue
        for cmd in (install_cmd, build_cmd):
            result = subprocess.run(cmd, cwd=ui_dir, check=False)
            if result.returncode != 0:
                raise SystemExit(
                    f"UI build failed: `{' '.join(cmd)}` exited "
                    f"{result.returncode} in {ui_dir}. Fix the build, or start "
                    "with --allow-unbuilt to serve without the UI."
                )
        if not (ui_dir / "dist").is_dir():
            raise SystemExit(
                f"UI build ran in {ui_dir} but produced no dist/ directory. "
                "Fix the build, or start with --allow-unbuilt to serve without "
                "the UI."
            )
        return " && ".join(" ".join(cmd) for cmd in (install_cmd, build_cmd))
    raise SystemExit(
        "UI is not built and no package manager is available to build it: "
        "install bun or npm, build in "
        f"{ui_dir} (`bun install && bun run build` or "
        "`npm install && npm run build`), or start with --allow-unbuilt to "
        "serve without the UI."
    )


def ensure_ui_built(*, api_only: bool, allow_unbuilt: bool) -> None:
    """Generate the UI at start when missing, unless serving without it was chosen."""
    if api_only or allow_unbuilt or UI_DIST.is_dir():
        return
    print(f"UI not built; building in {UI_DIR} ...")
    print(f"Built UI via: {build_ui()}")


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    import uvicorn

    from edgar_sec.apps.viewer.server import create_app

    logging.basicConfig(level=logging.WARNING)
    ensure_ui_built(api_only=args.api_only, allow_unbuilt=args.allow_unbuilt)
    root = Path(args.artifacts_root) if args.artifacts_root else None
    app = create_app(root)

    print(f"Serving viewer on http://{args.host}:{args.port}")
    if args.api_only:
        print("API-only mode: UI expected from the vite dev server.")
    if args.allow_unbuilt and not UI_DIST.is_dir():
        print("Unbuilt mode: serving a JSON placeholder at / (--allow-unbuilt).")
    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        print(
            f"WARNING: bound to {args.host}, not loopback. This serves published "
            f"artifacts to the network with no authentication."
        )
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()

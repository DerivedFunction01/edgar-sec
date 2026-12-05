"""Command entry for the dataset viewer API; the bind address defaults to loopback
as a refusal of remote access (a remote bind is a deliberate ``--host``). The
service is API-only: it serves published artifacts over HTTP and mounts no UI.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8500


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m edgar_sec.apps.viewer.cli",
        description="Serve the read-only dataset viewer API.",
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
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    import uvicorn

    from edgar_sec.apps.viewer.server import create_app

    logging.basicConfig(level=logging.WARNING)
    root = Path(args.artifacts_root) if args.artifacts_root else None
    app = create_app(root)

    print(f"Serving viewer API on http://{args.host}:{args.port}")
    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        print(
            f"WARNING: bound to {args.host}, not loopback. This serves published "
            f"artifacts to the network with no authentication."
        )
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()

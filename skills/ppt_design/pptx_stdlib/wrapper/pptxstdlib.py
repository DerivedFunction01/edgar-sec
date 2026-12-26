#!/usr/bin/env python3
"""User-facing entry point: thin wrapper, no building logic."""
import sys
from pathlib import Path

_here = Path(__file__).resolve()
_root = next(p for p in _here.parents if (p / "pptx_stdlib").is_dir())
sys.path.insert(0, str(_root))
from pptx_stdlib.wrapper.cli import main
if __name__ == "__main__":
    sys.exit(main())

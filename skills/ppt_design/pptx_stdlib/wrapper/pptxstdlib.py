#!/usr/bin/env python3
"""User-facing entry point: thin wrapper, no building logic."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pptx_stdlib.wrapper.cli import main
if __name__ == "__main__":
    sys.exit(main())

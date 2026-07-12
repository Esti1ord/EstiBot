#!/usr/bin/env python3
"""Run bounded content-safe Search Runtime v2 canaries."""
from __future__ import annotations

import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from qq_hermes_bridge.search.canary import run_cli


if __name__ == "__main__":
    raise SystemExit(run_cli(base_dir=BASE_DIR))

#!/usr/bin/env python3
"""Manage the privacy-safe previous search release artifact."""
from __future__ import annotations

import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from qq_hermes_bridge.search.release import main


if __name__ == "__main__":
    raise SystemExit(main(base_dir=BASE_DIR))

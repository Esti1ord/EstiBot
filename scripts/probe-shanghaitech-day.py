#!/usr/bin/env python3
"""Run/report the independent synthetic ShanghaiTech day comparison."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qq_hermes_bridge.model_day_probe import main

if __name__ == '__main__':
    raise SystemExit(main())

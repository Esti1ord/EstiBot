#!/usr/bin/env python3
"""Run isolated, synthetic attribution ablations; --live explicitly calls GLM."""
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qq_hermes_bridge.attribution_ablation import main

if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))

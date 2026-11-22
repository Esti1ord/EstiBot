#!/usr/bin/env python3
"""Evaluate the current GLM on isolated group-chat cases."""
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qq_hermes_bridge.glm_chat_eval import main

if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))

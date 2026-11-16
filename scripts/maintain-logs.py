#!/usr/bin/env python3
"""Prune/rotate only operational logs; emit aggregate counts, never contents."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qq_hermes_bridge import log_retention

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--log-dir", type=Path)
parser.add_argument("--migrate", action="store_true", help="Split historical mixed-day logs; stop old writers first")
args = parser.parse_args()
base = Path(__file__).resolve().parents[1]
root = args.log_dir or base / "logs"
try:
    result = log_retention.maintain(root, migrate=args.migrate)
except Exception as error:
    print(json.dumps({"ok": False, "error_type": type(error).__name__}))
    raise SystemExit(1) from None
print(json.dumps({"ok": True, "retention_days": log_retention.DAYS, **result}))

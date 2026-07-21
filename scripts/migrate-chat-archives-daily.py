#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qq_hermes_bridge.chat_archive_migration import MigrationResult, migrate


class _SafeArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise ValueError("invalid arguments")


def _parser() -> argparse.ArgumentParser:
    parser = _SafeArgumentParser(
        prog="migrate-chat-archives-daily",
        description="Migrate a stopped bridge archive from monthly JSONL to daily JSONL.",
    )
    parser.add_argument("root", metavar="ROOT", help="absolute private archive root")
    return parser


def _emit(result: MigrationResult) -> None:
    print(json.dumps(result.public(), separators=(",", ":"), sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(sys.argv[1:] if argv is None else argv)
        result = migrate(Path(args.root))
    except (OSError, RuntimeError, ValueError):
        result = MigrationResult("error")
    _emit(result)
    return 0 if result.status == "migrated" else 1


if __name__ == "__main__":
    raise SystemExit(main())

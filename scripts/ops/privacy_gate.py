#!/usr/bin/env python3
"""Scan release artifacts for privacy-sensitive qq-hermes leakage markers."""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_FORBIDDEN = (
    "API key",
    "Authorization",
    "Bearer ",
    "BRIDGE_INBOUND_TOKEN",
    "ONEBOT_ACCESS_TOKEN",
    "PRIMARY_MODEL_APIKEY",
    "DIRECT_CHAT_MODEL_API_KEY",
    "完整 prompt 中的专有标记",
    "<thinking>",
    "/home/roxy/.hermes/config.yaml",
)
SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{12,}"),
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|secret)\s*[:=]\s*[^\s,;]{8,}"),
)


@dataclass
class Finding:
    path: str
    line: int
    marker: str


def iter_files(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(item for item in sorted(path.rglob("*")) if item.is_file())
        else:
            raise FileNotFoundError(str(path))
    return files


def scan_text(text: str, *, path: str, forbidden: tuple[str, ...] = DEFAULT_FORBIDDEN) -> list[Finding]:
    findings: list[Finding] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        for marker in forbidden:
            if marker and marker in line:
                findings.append(Finding(path, line_number, marker))
        for pattern in SECRET_PATTERNS:
            if pattern.search(line):
                findings.append(Finding(path, line_number, pattern.pattern))
    return findings


def scan_paths(paths: list[Path], *, forbidden: tuple[str, ...] = DEFAULT_FORBIDDEN) -> list[Finding]:
    findings: list[Finding] = []
    for file_path in iter_files(paths):
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        findings.extend(scan_text(text, path=str(file_path), forbidden=forbidden))
    return findings


def build_summary(findings: list[Finding], *, scanned: list[str]) -> dict[str, object]:
    return {
        "ok": not findings,
        "scanned": scanned,
        "failure_count": len(findings),
        "findings": [finding.__dict__ for finding in findings],
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Privacy leakage release gate for qq-hermes artifacts.")
    parser.add_argument("paths", nargs="*", type=Path, help="Files or directories to scan; reads stdin if omitted")
    parser.add_argument("--forbid", action="append", default=[], help="Additional forbidden substring")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    forbidden = tuple(DEFAULT_FORBIDDEN + tuple(args.forbid))
    try:
        if args.paths:
            findings = scan_paths(args.paths, forbidden=forbidden)
            scanned = [str(path) for path in args.paths]
        else:
            findings = scan_text(sys.stdin.read(), path="<stdin>", forbidden=forbidden)
            scanned = ["<stdin>"]
    except Exception as exc:
        print(json.dumps({"ok": False, "failure_count": 1, "error": str(exc)}, ensure_ascii=False, sort_keys=True))
        return 2
    summary = build_summary(findings, scanned=scanned)
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())

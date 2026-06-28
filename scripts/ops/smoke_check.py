#!/usr/bin/env python3
"""Run post-deploy qq-hermes smoke checks and print a JSON checklist."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops import privacy_gate


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str = ""
    duration_ms: float = 0.0
    metadata: dict[str, object] = field(default_factory=dict)


def redact_detail(value: object) -> str:
    text = str(value or "")
    redacted = text.replace("Authorization", "<redacted>").replace("Bearer ", "<redacted> ")
    if len(redacted) > 180:
        redacted = redacted[:177] + "..."
    return redacted


def timed_check(name: str, fn: Callable[[], tuple[bool, str, dict[str, object] | None]]) -> CheckResult:
    started = time.perf_counter()
    try:
        ok, detail, metadata = fn()
    except Exception as exc:  # pragma: no cover - defensive for manual smoke runs
        ok, detail, metadata = False, redact_detail(exc), None
    return CheckResult(name=name, ok=ok, detail=redact_detail(detail), duration_ms=round((time.perf_counter() - started) * 1000.0, 3), metadata=metadata or {})


def command_ok(command: list[str], *, timeout: float = 3.0) -> tuple[bool, str, dict[str, object] | None]:
    completed = subprocess.run(command, check=False, capture_output=True, text=True, timeout=timeout)
    detail = "ok" if completed.returncode == 0 else (completed.stderr or completed.stdout or f"exit {completed.returncode}").strip()
    return completed.returncode == 0, detail, {"returncode": completed.returncode}


def http_get(url: str, *, timeout: float = 3.0) -> tuple[int, str, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "qq-hermes-smoke/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - user-provided local smoke URL
        body = response.read(200_000).decode("utf-8", errors="replace")
        content_type = response.headers.get("content-type", "")
        return int(response.status), content_type, body


def check_health(base_url: str, timeout: float) -> tuple[bool, str, dict[str, object] | None]:
    status, content_type, body = http_get(f"{base_url.rstrip('/')}/health", timeout=timeout)
    ok = status == 200 and ("ok" in body.lower() or "healthy" in body.lower())
    return ok, f"status={status}", {"content_type": content_type}


def check_metrics(base_url: str, timeout: float) -> tuple[bool, str, dict[str, object] | None]:
    status, content_type, body = http_get(f"{base_url.rstrip('/')}/metrics", timeout=timeout)
    required = ("qq_hermes_", "# TYPE")
    ok = status == 200 and all(item in body for item in required)
    privacy = privacy_gate.scan_text(body, path="metrics")
    if privacy:
        return False, "metrics privacy gate failed", {"finding_count": len(privacy)}
    return ok, f"status={status}", {"content_type": content_type, "bytes": len(body)}


def check_test_endpoint(base_url: str, timeout: float) -> tuple[bool, str, dict[str, object] | None]:
    status, content_type, body = http_get(f"{base_url.rstrip('/')}/test", timeout=timeout)
    ok = status in {200, 405} and "Traceback" not in body
    return ok, f"status={status}", {"content_type": content_type}


def build_checks(args: argparse.Namespace) -> list[CheckResult]:
    checks: list[CheckResult] = []
    if not args.skip_system:
        checks.append(timed_check("systemd_service", lambda: command_ok(["systemctl", "--user", "is-active", args.service_name], timeout=args.timeout)))
        checks.append(timed_check("napcat_container", lambda: command_ok(["docker", "ps", "--filter", f"name={args.napcat_name}", "--format", "{{.Names}}"], timeout=args.timeout)))
    if not args.skip_http:
        checks.append(timed_check("health", lambda: check_health(args.base_url, args.timeout)))
        checks.append(timed_check("metrics", lambda: check_metrics(args.base_url, args.timeout)))
        checks.append(timed_check("test_endpoint", lambda: check_test_endpoint(args.base_url, args.timeout)))
    if args.privacy_artifact:
        checks.append(timed_check("privacy_gate", lambda: (not privacy_gate.scan_paths([args.privacy_artifact]), "privacy scan complete", {"path": str(args.privacy_artifact)})))
    return checks


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Post-deploy qq-hermes smoke checklist.")
    parser.add_argument("--base-url", default="http://127.0.0.1:18765")
    parser.add_argument("--timeout", type=float, default=3.0)
    parser.add_argument("--service-name", default="qq-hermes-bridge.service")
    parser.add_argument("--napcat-name", default="napcat")
    parser.add_argument("--skip-system", action="store_true", help="Skip systemctl/docker checks for CI or non-prod hosts")
    parser.add_argument("--skip-http", action="store_true", help="Skip HTTP checks")
    parser.add_argument("--privacy-artifact", type=Path, help="Optional metrics/admin/log artifact to scan as release gate")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    checks = build_checks(args)
    failed = [check for check in checks if not check.ok]
    summary = {
        "ok": not failed,
        "base_url": args.base_url,
        "total": len(checks),
        "passed": len(checks) - len(failed),
        "failed": len(failed),
        "checks": [check.__dict__ for check in checks],
    }
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

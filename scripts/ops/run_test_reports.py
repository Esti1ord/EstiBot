#!/usr/bin/env python3
"""Run CI-safe test/report collectors for qq-hermes.

The runner is intentionally conservative by default:
- no real QQ/OneBot/model/OCR/network calls are made by this script itself;
- optional benchmark/eval/smoke/privacy scripts are invoked only with safe/dry flags;
- missing optional scripts are recorded as skipped;
- boolean checks (py_compile/pytest) are summarized instead of storing full logs.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_REPORT_DIR = "test_results"
PYTEST_TARGETS = [
    "tests/test_metrics_module.py",
    "tests/test_runtime_stats_module.py",
    "tests/test_prompt_service_module.py",
    "tests/test_admin_routes.py",
    "tests/test_direct_reply_inflight.py",
    "tests/test_proactive_speaking.py",
    "tests/test_bridge_ocr.py",
]

SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|secret|password|passwd|cookie|authorization)(\s*[:=]\s*)([^\s,;]+)"),
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"https?://[^\s\]})\"']+"),
    re.compile(r"/home/[^\s\]})\"']+/(?:\.hermes|\.config|napcat|groups|logs)[^\s\]})\"']*"),
]

HUMAN_ADAPTATION_ITEMS: list[dict[str, str]] = [
    {
        "id": "real_model_eval",
        "area": "L5 eval",
        "needs": "Decide which real model/provider, prompt profile, and scoring rubric to use for human-calibrated chat quality evaluation.",
        "private_data": "Do not commit API keys, model base URLs, raw prompts, or model outputs from private chats.",
    },
    {
        "id": "private_eval_datasets",
        "area": "L5 eval",
        "needs": "Create or curate private dataset files for group-chat cases, direct replies, proactive decisions, and OCR scenarios.",
        "private_data": "Store under ignored local paths such as eval_data/private/ or test_results/input/; remove QQ user ids, nicknames, URLs, and secrets from sharable fixtures.",
    },
    {
        "id": "production_base_url",
        "area": "L6 smoke/monitoring",
        "needs": "Set the production or staging bridge base URL only in local environment or CI secrets when enabling real HTTP smoke checks.",
        "private_data": "Do not write production URLs, bridge tokens, or Authorization headers into reports.",
    },
    {
        "id": "service_names",
        "area": "L6 deployment",
        "needs": "Adapt systemd unit names, docker compose service names, container labels, and log locations to the user's deployment.",
        "private_data": "Keep hostnames, usernames, local paths, and service credentials out of committed config.",
    },
    {
        "id": "napcat_test_group_image_tests",
        "area": "L3 OneBot/NapCat E2E",
        "needs": "Choose safe test group ids, bot account, NapCat endpoint, image fixtures, and sender ids before enabling live E2E checks.",
        "private_data": "Never commit NapCat login state, QR codes, real group ids tied to private users, image URLs, or cookies.",
    },
    {
        "id": "alert_thresholds_slos",
        "area": "L4/L6 performance",
        "needs": "Tune SLO thresholds for e2e latency, queue wait, prompt render time, Hermes call duration, OCR duration, send duration, and error rates.",
        "private_data": "Thresholds may be committed, but raw incident chats and provider responses must stay local.",
    },
    {
        "id": "prometheus_dashboard_labels",
        "area": "L6 monitoring",
        "needs": "Map local Prometheus job names, scrape targets, Grafana dashboard variables, and optional group_id label policy.",
        "private_data": "Avoid dashboard variables that expose raw group ids by default; keep tokens and scrape credentials in secret stores.",
    },
    {
        "id": "privacy_markers",
        "area": "privacy gates",
        "needs": "Extend marker lists for organization-specific tokens, internal hosts, private nicknames, and redaction rules before running on local artifacts.",
        "private_data": "Do not add real secrets as test markers; use synthetic marker strings.",
    },
]


@dataclass
class CommandSpec:
    name: str
    kind: str
    command: list[str]
    output_type: str = "text"
    required_script: str | None = None


def redact_text(value: str) -> str:
    redacted = value
    for pattern in SECRET_PATTERNS:
        if "https?" in pattern.pattern:
            redacted = pattern.sub("[redacted-url]", redacted)
        elif "bearer" in pattern.pattern.lower():
            redacted = pattern.sub(r"\1[redacted]", redacted)
        elif "/home/" in pattern.pattern:
            redacted = pattern.sub("[redacted-path]", redacted)
        else:
            redacted = pattern.sub(r"\1\2[redacted]", redacted)
    return redacted


def sanitize_json(value: Any) -> Any:
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            key_s = str(key)
            if re.search(r"(?i)(token|secret|password|cookie|authorization|api[_-]?key|provider_url|base_url|image_url|url|prompt|raw|ocr_text|message_text)", key_s):
                sanitized[key_s] = "[redacted]"
            else:
                sanitized[key_s] = sanitize_json(item)
        return sanitized
    if isinstance(value, list):
        return [sanitize_json(item) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def parse_json_from_output(stdout: str) -> Any | None:
    text = stdout.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for line in reversed(text.splitlines()):
        candidate = line.strip()
        if not candidate:
            continue
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    return None


def safe_env() -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        {
            "QQ_HERMES_TEST_SAFE_MODE": "1",
            "QQ_HERMES_NO_NETWORK": "1",
            "PROMETHEUS_INCLUDE_GROUP_ID_LABEL": "false",
            "OCR_EXTERNAL_PROVIDER_ALLOWED": "false",
        }
    )
    for key in list(env):
        if re.search(r"(?i)(api.*key|token|secret|password|cookie|authorization)", key):
            env.pop(key, None)
    return env


def command_specs(repo_root: Path, python: str, pytest_targets: list[str], include_boolean: bool) -> list[CommandSpec]:
    specs: list[CommandSpec] = []
    if include_boolean:
        specs.extend(
            [
                CommandSpec(
                    name="py_compile",
                    kind="boolean",
                    command=[python, "-m", "py_compile", "bridge.py", *[str(path.relative_to(repo_root)) for path in sorted((repo_root / "qq_hermes_bridge").glob("*.py"))]],
                ),
                CommandSpec(
                    name="pytest_focused",
                    kind="boolean",
                    command=[python, "-m", "pytest", *pytest_targets, "-q"],
                ),
            ]
        )
    specs.extend(
        [
            CommandSpec(
                name="load_onebot_benchmark",
                kind="benchmark",
                required_script="scripts/perf/load_onebot.py",
                output_type="json",
                command=[python, "scripts/perf/load_onebot.py", "--groups", "2", "--messages", "6", "--model-delay-ms", "0", "--coalesce-window-ms", "0"],
            ),
            CommandSpec(
                name="eval_dataset",
                kind="eval",
                required_script="scripts/eval/run_eval.py",
                output_type="json",
                command=[python, "scripts/eval/run_eval.py", "--dataset", "eval_data/_templates"],
            ),
            CommandSpec(
                name="smoke_privacy_only",
                kind="smoke",
                required_script="scripts/ops/smoke_check.py",
                output_type="json",
                command=[python, "scripts/ops/smoke_check.py", "--skip-system", "--skip-http", "--privacy-artifact", "docs/ops/metrics-dashboard.md"],
            ),
            CommandSpec(
                name="privacy_gate",
                kind="privacy",
                required_script="scripts/ops/privacy_gate.py",
                output_type="json",
                command=[python, "scripts/ops/privacy_gate.py", "docs/ops/metrics-dashboard.md"],
            ),
        ]
    )
    return specs


def run_spec(spec: CommandSpec, repo_root: Path, artifact_dir: Path, timeout_s: int) -> dict[str, Any]:
    started = time.time()
    result: dict[str, Any] = {
        "name": spec.name,
        "kind": spec.kind,
        "status": "unknown",
        "command": shlex.join(spec.command),
        "duration_ms": 0,
        "returncode": None,
        "artifacts": {},
    }
    if spec.required_script and not (repo_root / spec.required_script).exists():
        result.update({"status": "skipped", "reason": "script_missing", "duration_ms": 0})
        return result

    try:
        completed = subprocess.run(
            spec.command,
            cwd=repo_root,
            env=safe_env(),
            text=True,
            capture_output=True,
            timeout=timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        result.update(
            {
                "status": "timeout",
                "duration_ms": int((time.time() - started) * 1000),
                "reason": "timeout",
                "stdout_tail": redact_text((exc.stdout or "")[-1000:] if isinstance(exc.stdout, str) else ""),
                "stderr_tail": redact_text((exc.stderr or "")[-1000:] if isinstance(exc.stderr, str) else ""),
            }
        )
        return result

    result["duration_ms"] = int((time.time() - started) * 1000)
    result["returncode"] = completed.returncode
    result["status"] = "passed" if completed.returncode == 0 else "failed"

    if spec.output_type == "json":
        parsed = parse_json_from_output(completed.stdout)
        payload = sanitize_json(parsed if parsed is not None else {"stdout": completed.stdout, "stderr": completed.stderr})
        output_path = artifact_dir / f"{spec.name}.json"
        output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        result["artifacts"]["json"] = str(output_path)
        if isinstance(payload, dict):
            result["metrics_keys"] = sorted(str(key) for key in payload.keys())[:50]
    else:
        # Boolean checks are intentionally brief: enough to diagnose pass/fail, not a full content log.
        result["stdout_tail"] = redact_text(completed.stdout[-1200:])
        result["stderr_tail"] = redact_text(completed.stderr[-1200:])
    return result


def write_human_adaptation_files(artifact_dir: Path) -> dict[str, str]:
    json_path = artifact_dir / "human_adaptation_items.json"
    md_path = artifact_dir / "human_adaptation_items.md"
    payload = {"items": HUMAN_ADAPTATION_ITEMS}
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = ["# Human Judgment and User-Specific Adaptation Items", ""]
    lines.append("These items are intentionally not auto-filled by the safe runner. Keep private deployment data, real chats, tokens, URLs, and QQ identifiers out of committed files.")
    lines.append("")
    for item in HUMAN_ADAPTATION_ITEMS:
        lines.extend(
            [
                f"## {item['id']}",
                "",
                f"- Area: {item['area']}",
                f"- User action: {item['needs']}",
                f"- Privacy note: {item['private_data']}",
                "",
            ]
        )
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return {"json": str(json_path), "markdown": str(md_path)}


def write_reports(artifact_dir: Path, summary: dict[str, Any]) -> dict[str, str]:
    summary_path = artifact_dir / "summary.json"
    report_path = artifact_dir / "report.md"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = ["# qq-hermes Test Run Report", ""]
    lines.append(f"- Run id: `{summary['run_id']}`")
    lines.append(f"- Safe mode: `{summary['safe_mode']}`")
    lines.append(f"- Overall status: `{summary['overall_status']}`")
    lines.append("")
    lines.append("## Boolean checks")
    lines.append("")
    for item in summary["runs"]:
        if item["kind"] == "boolean":
            lines.append(f"- `{item['name']}`: {item['status']} ({item.get('duration_ms', 0)} ms)")
    if not any(item["kind"] == "boolean" for item in summary["runs"]):
        lines.append("- Skipped by runner option.")
    lines.append("")
    lines.append("## Non-boolean outputs")
    lines.append("")
    for item in summary["runs"]:
        if item["kind"] != "boolean":
            artifact = item.get("artifacts", {}).get("json", "")
            detail = f"; artifact: `{artifact}`" if artifact else ""
            reason = f"; reason: {item.get('reason')}" if item.get("reason") else ""
            lines.append(f"- `{item['name']}` ({item['kind']}): {item['status']}{reason}{detail}")
    lines.append("")
    lines.append("## Human adaptation")
    lines.append("")
    lines.append("See `human_adaptation_items.md` and `human_adaptation_items.json` in this artifact directory.")
    lines.append("")
    lines.append("## Privacy note")
    lines.append("")
    lines.append("The runner uses safe defaults and redacts common URL/token/secret patterns before writing artifacts. Review artifacts before sharing outside the local machine.")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"json": str(summary_path), "markdown": str(report_path)}


def build_summary(repo_root: Path, artifact_dir: Path, runs: list[dict[str, Any]], adaptation_artifacts: dict[str, str]) -> dict[str, Any]:
    failed = [run for run in runs if run["status"] in {"failed", "timeout"}]
    return {
        "schema_version": 1,
        "run_id": artifact_dir.name,
        "created_at_epoch": int(time.time()),
        "repo_root": str(repo_root),
        "safe_mode": True,
        "overall_status": "failed" if failed else "passed",
        "runs": runs,
        "human_adaptation": {
            "count": len(HUMAN_ADAPTATION_ITEMS),
            "artifacts": adaptation_artifacts,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run safe qq-hermes test/report collectors.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output-dir", type=Path, default=None, help=f"Artifact root (default: <repo>/{DEFAULT_REPORT_DIR}).")
    parser.add_argument("--run-id", default=time.strftime("%Y%m%d-%H%M%S"))
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--skip-boolean-checks", action="store_true", help="Skip py_compile and focused pytest checks.")
    parser.add_argument("--pytest-target", action="append", dest="pytest_targets", default=None)
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    output_root = (args.output_dir if args.output_dir is not None else repo_root / DEFAULT_REPORT_DIR).resolve()
    artifact_dir = output_root / args.run_id
    artifact_dir.mkdir(parents=True, exist_ok=True)

    specs = command_specs(repo_root, args.python, args.pytest_targets or PYTEST_TARGETS, include_boolean=not args.skip_boolean_checks)
    runs = [run_spec(spec, repo_root, artifact_dir, args.timeout) for spec in specs]
    adaptation_artifacts = write_human_adaptation_files(artifact_dir)
    summary = build_summary(repo_root, artifact_dir, runs, adaptation_artifacts)
    report_artifacts = write_reports(artifact_dir, summary)
    summary["artifacts"] = report_artifacts
    # Rewrite summary after adding report paths.
    (artifact_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(json.dumps({"overall_status": summary["overall_status"], "artifacts": report_artifacts}, ensure_ascii=False))
    return 1 if summary["overall_status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Run pytest once, retaining its exit status and same-run review evidence."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "tests/fixtures/frozen_research_failures.json"
SYNTHETIC_ENV = {"GROUP_IDS": "101,202", "TARGET_GROUP_ID": "101"}


def fingerprint() -> dict:
    packages = {}
    for name in ("pytest", "Pillow", "numpy", "onnxruntime", "rapidocr-onnxruntime"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    try:
        from PIL import features
        freetype = features.version("freetype2")
    except ImportError:
        freetype = None
    font = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc")
    return {
        "python": sys.version, "executable": sys.executable, "packages": packages,
        "freetype": freetype, "zlib": zlib.ZLIB_RUNTIME_VERSION,
        "font_sha256": hashlib.sha256(font.read_bytes()).hexdigest() if font.is_file() else None,
    }


def summarize(xml_path: Path, known: set[str]) -> dict:
    root = ET.parse(xml_path).getroot()
    counts = Counter()
    failures, errors, observed_known = [], [], []
    modules = {}
    for case in root.iter("testcase"):
        identity = f"{case.get('classname', '')}::{case.get('name', '')}"
        status = next((tag for tag in ("error", "failure", "skipped") if case.find(tag) is not None), "passed")
        counts[status] += 1
        module = case.get("classname", "")
        modules.setdefault(module, Counter())[status] += 1
        if identity in known:
            observed_known.append(identity)
        if status == "failure":
            failures.append(identity)
        elif status == "error":
            errors.append(identity)
    suites = list(root.iter("testsuite"))
    reported = sum(int(suite.get("tests", "0")) for suite in suites)
    return {
        "counts": {key: counts[key] for key in ("passed", "failure", "error", "skipped")},
        "reported_tests": reported, "accounted_tests": sum(counts.values()),
        "totals_match": reported == sum(counts.values()),
        "failed": failures, "errors": errors,
        "known_research_failed": sorted(set(failures) & known),
        "unexpected_failed": sorted(set(failures) - known),
        "known_research_observed": sorted(observed_known),
        "modules": {name: dict(count) for name, count in modules.items()},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path, help="new directory for this invocation")
    parser.add_argument("paths", nargs="*", default=["tests"], help="pytest paths/nodeids (default: all tests)")
    args = parser.parse_args(argv)
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    xml_path = output / "junit.xml"
    command = [sys.executable, "-m", "pytest", *args.paths, "-q", "--tb=short", f"--junitxml={xml_path}"]
    env = {**os.environ, **SYNTHETIC_ENV}
    # Do not let developer options silently select/exclude cases or inject plugins.
    env.pop("PYTEST_ADDOPTS", None)
    env.pop("PYTEST_PLUGINS", None)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    manifest = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "head": head, "environment": fingerprint(), "synthetic_env": SYNTHETIC_ENV,
        "command": command, "cwd": str(ROOT),
        "source_sha256": {
            str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for directory in ("qq_hermes_bridge", "tests")
            for path in sorted((ROOT / directory).rglob("*.py"))
        },
        "inventory_sha256": hashlib.sha256(INVENTORY.read_bytes()).hexdigest(),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    started = time.monotonic()
    with (output / "pytest.log").open("w", encoding="utf-8") as log:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    report = {"pytest_exit_code": result.returncode, "seconds": round(time.monotonic() - started, 3)}
    known = set(json.loads(INVENTORY.read_text(encoding="utf-8"))["nodeids"])
    try:
        report.update(summarize(xml_path, known))
    except (OSError, ET.ParseError, ValueError):
        report["artifact_error"] = "missing_or_invalid_junit"
    (output / "result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("pytest_exit_code", "counts", "totals_match", "artifact_error") if key in report}))
    # Known failures are classified, never suppressed or converted into success.
    return result.returncode or (1 if report.get("artifact_error") or not report["totals_match"] else 0)


if __name__ == "__main__":
    raise SystemExit(main())

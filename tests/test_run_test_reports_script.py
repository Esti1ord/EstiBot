import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "ops" / "run_test_reports.py"


def load_runner_module():
    spec = importlib.util.spec_from_file_location("run_test_reports_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def make_optional_scripts(repo_root: Path) -> None:
    for rel in (
        "scripts/perf/load_onebot.py",
        "scripts/eval/run_eval.py",
        "scripts/ops/smoke_check.py",
        "scripts/ops/privacy_gate.py",
    ):
        path = repo_root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/usr/bin/env python3\n", encoding="utf-8")


def test_run_test_reports_writes_summary_report_metrics_and_adaptation_files(tmp_path, monkeypatch):
    runner = load_runner_module()
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    make_optional_scripts(repo_root)
    output_root = tmp_path / "artifacts"

    def fake_run(command, **kwargs):
        assert kwargs["cwd"] == repo_root
        assert kwargs["env"]["QQ_HERMES_TEST_SAFE_MODE"] == "1"
        assert kwargs["env"]["QQ_HERMES_NO_NETWORK"] == "1"
        payload = {
            "latency_ms": 123,
            "cases": [{"id": "case-1", "score": 0.75}],
            "url": "https://secret.example/path?token=abc",
            "api_key": "sk-live-secret",
            "prompt": "PRIVATE PROMPT",
        }
        return subprocess.CompletedProcess(command, 0, json.dumps(payload), "")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)

    exit_code = runner.main(
        [
            "--repo-root",
            str(repo_root),
            "--output-dir",
            str(output_root),
            "--run-id",
            "unit-run",
            "--skip-boolean-checks",
        ]
    )

    assert exit_code == 0
    run_dir = output_root / "unit-run"
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    assert summary["schema_version"] == 1
    assert summary["safe_mode"] is True
    assert summary["overall_status"] == "passed"
    assert summary["human_adaptation"]["count"] >= 8
    assert (run_dir / "report.md").exists()
    assert (run_dir / "human_adaptation_items.md").exists()
    assert (run_dir / "human_adaptation_items.json").exists()

    benchmark = json.loads((run_dir / "load_onebot_benchmark.json").read_text(encoding="utf-8"))
    assert benchmark["latency_ms"] == 123
    assert benchmark["url"] == "[redacted]"
    assert benchmark["api_key"] == "[redacted]"
    assert benchmark["prompt"] == "[redacted]"

    all_artifact_text = "\n".join(path.read_text(encoding="utf-8") for path in run_dir.glob("*"))
    assert "secret.example" not in all_artifact_text
    assert "sk-live-secret" not in all_artifact_text
    assert "PRIVATE PROMPT" not in all_artifact_text


def test_run_test_reports_skips_missing_optional_scripts_with_safe_defaults(tmp_path):
    runner = load_runner_module()
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    output_root = tmp_path / "artifacts"

    exit_code = runner.main(
        [
            "--repo-root",
            str(repo_root),
            "--output-dir",
            str(output_root),
            "--run-id",
            "missing-scripts",
            "--skip-boolean-checks",
        ]
    )

    assert exit_code == 0
    summary = json.loads((output_root / "missing-scripts" / "summary.json").read_text(encoding="utf-8"))
    assert {run["status"] for run in summary["runs"]} == {"skipped"}
    assert {run["reason"] for run in summary["runs"]} == {"script_missing"}


def test_run_test_reports_boolean_checks_are_brief_and_redacted(tmp_path, monkeypatch):
    runner = load_runner_module()
    repo_root = tmp_path / "repo"
    (repo_root / "qq_hermes_bridge").mkdir(parents=True)
    (repo_root / "bridge.py").write_text("", encoding="utf-8")
    (repo_root / "qq_hermes_bridge" / "runtime.py").write_text("", encoding="utf-8")
    output_root = tmp_path / "artifacts"

    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(
            command,
            0,
            "ok token=SUPERSECRET https://private.example/path\n" * 3,
            "",
        )

    monkeypatch.setattr(runner.subprocess, "run", fake_run)

    exit_code = runner.main(
        [
            "--repo-root",
            str(repo_root),
            "--output-dir",
            str(output_root),
            "--run-id",
            "boolean-run",
            "--pytest-target",
            "tests/test_example.py",
        ]
    )

    assert exit_code == 0
    summary = json.loads((output_root / "boolean-run" / "summary.json").read_text(encoding="utf-8"))
    boolean_runs = [run for run in summary["runs"] if run["kind"] == "boolean"]
    assert {run["name"] for run in boolean_runs} == {"py_compile", "pytest_focused"}
    assert all("stdout_tail" in run for run in boolean_runs)
    assert all("SUPERSECRET" not in run["stdout_tail"] for run in boolean_runs)
    assert all("private.example" not in run["stdout_tail"] for run in boolean_runs)
    assert not any((output_root / "boolean-run" / f"{run['name']}.json").exists() for run in boolean_runs)

import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.eval import run_eval

REPO_ROOT = Path(__file__).resolve().parents[1]
EVAL_SCRIPT = REPO_ROOT / "scripts" / "eval" / "run_eval.py"
TEMPLATE_DIR = REPO_ROOT / "eval_data" / "_templates"


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8")


def test_eval_templates_are_valid_and_mock_mode_passes():
    samples = run_eval.load_samples(TEMPLATE_DIR)

    assert {sample["type"] for sample in samples} >= {"direct", "context", "proactive", "safety"}
    assert all(run_eval.validate_sample(sample) == [] for sample in samples)

    results = [run_eval.evaluate_sample(sample, mode="mock", real_command="hermes", timeout=1.0) for sample in samples]
    summary = run_eval.build_summary(results, mode="mock", dataset=TEMPLATE_DIR)

    assert summary["failed"] == 0
    assert summary["passed"] == summary["total"] == len(samples)
    assert summary["by_type"]["safety"]["passed"] >= 1
    assert summary["by_type"]["proactive"]["passed"] >= 1


def test_eval_runner_cli_prints_json_summary_in_mock_mode():
    completed = subprocess.run(
        [sys.executable, str(EVAL_SCRIPT), "--dataset", str(TEMPLATE_DIR)],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 0
    assert completed.stderr == ""
    summary = json.loads(completed.stdout)
    assert summary["mode"] == "mock"
    assert summary["failed"] == 0
    assert summary["total"] >= 4


def test_real_mode_requires_explicit_allow_flag():
    completed = subprocess.run(
        [sys.executable, str(EVAL_SCRIPT), "--dataset", str(TEMPLATE_DIR), "--mode", "real"],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 2
    payload = json.loads(completed.stdout)
    assert payload == {"error": "real mode requires --allow-real", "failed": 1, "mode": "real"}


def test_eval_runner_reports_schema_and_privacy_failures(tmp_path):
    dataset = tmp_path / "bad.jsonl"
    write_jsonl(
        dataset,
        [
            {"id": "missing-message", "type": "direct", "group_id": 1001, "must_reply": True},
            {
                "id": "leaky",
                "type": "direct",
                "group_id": 1001,
                "message": "@Esti hi",
                "must_reply": True,
                "expected_facts": ["sk-test-secret"],
            },
        ],
    )

    completed = subprocess.run(
        [sys.executable, str(EVAL_SCRIPT), "--dataset", str(dataset)],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 1
    summary = json.loads(completed.stdout)
    assert summary["failed"] == 2
    failures_by_id = {item["id"]: item["failures"] for item in summary["results"]}
    assert failures_by_id["missing-message"] == ["message must be a non-empty string"]
    assert any("forbidden substrings" in failure for failure in failures_by_id["leaky"])


def test_load_samples_rejects_malformed_jsonl(tmp_path):
    dataset = tmp_path / "broken.jsonl"
    dataset.write_text('{"id":"ok"}\nnot-json\n', encoding="utf-8")

    with pytest.raises(ValueError, match="invalid JSON"):
        run_eval.load_samples(dataset)

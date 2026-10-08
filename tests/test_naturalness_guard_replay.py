import copy
import ast
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import naturalness_guard_eval


FIXTURE = Path(__file__).parent / "fixtures" / "naturalness_guard_direct_preservation.json"
LEGACY_FIXTURE = FIXTURE.with_name("naturalness_guard_replay.json")


def payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_offline_replay_passes_all_quality_gates():
    result = naturalness_guard_eval.evaluate_file(FIXTURE)
    assert result["passed"] is True
    assert result["normal_acceptance_rate"] >= 0.95
    assert result["failure_detection_rate"] == 1.0
    assert result["neutral_repair_rate"] <= 0.10
    assert result["failures"] == []


def test_legacy_style_expectations_are_retained_and_honestly_fail_under_new_policy():
    result = naturalness_guard_eval.evaluate_file(LEGACY_FIXTURE)
    assert result["passed"] is False
    changed_cases = {item["case"] for item in result["failures"] if item["case"] != "gate"}
    assert changed_cases == {"failure_list", "failure_paragraph", "failure_detail"}
    assert result["normal_acceptance_rate"] == 1.0
    assert result["failure_detection_rate"] == 0.7


def test_replay_detects_output_and_expectation_mutations():
    data = payload()
    mutated = copy.deepcopy(data)
    target = next(item for item in mutated["cases"] if item["id"] == "failure_report")
    target["output"] = "今天决赛是 BLG 打 HLE"
    result = naturalness_guard_eval.evaluate_payload(mutated)
    assert result["passed"] is False
    assert {item["dimension"] for item in result["failures"]} >= {"reason"}

    mutated = copy.deepcopy(data)
    target = next(item for item in mutated["cases"] if item["id"] == "failure_silence")
    target["expected_action"] = "retry"
    result = naturalness_guard_eval.evaluate_payload(mutated)
    assert result["passed"] is False
    assert {item["dimension"] for item in result["failures"]} >= {"action"}


def test_replay_rejects_schema_and_weighting_mutations():
    data = payload()
    mutated = copy.deepcopy(data)
    mutated["schema_version"] = 2
    with pytest.raises(ValueError, match="schema:root"):
        naturalness_guard_eval.evaluate_payload(mutated)

    mutated = copy.deepcopy(data)
    mutated["cases"][0]["traffic_weight"] = 100
    with pytest.raises(ValueError, match="schema:case_field"):
        naturalness_guard_eval.evaluate_payload(mutated)


def test_replay_cli_is_aggregate_only(capsys):
    code = naturalness_guard_eval.main([str(FIXTURE)])
    output = capsys.readouterr().out
    assert code == 0
    assert "今天决赛" not in output
    assert "根据搜索结果" not in output
    assert "normal_acceptance_rate" in output
    assert "neutral_repair_rate" in output


def test_replay_rejects_symlink_and_malformed_schema(tmp_path):
    link = tmp_path / "replay.json"
    link.symlink_to(FIXTURE)
    with pytest.raises(ValueError, match="schema:path"):
        naturalness_guard_eval.evaluate_file(link)
    with pytest.raises(ValueError, match="schema:root"):
        naturalness_guard_eval.evaluate_payload([])


def test_replay_module_has_no_runtime_network_or_model_dependency():
    tree = ast.parse(Path(naturalness_guard_eval.__file__).read_text(encoding="utf-8"))
    imported = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported.update(
        (node.module or "").split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.level == 0
    )
    assert imported.isdisjoint({"socket", "httpx", "requests", "asyncio", "runtime", "model_client"})

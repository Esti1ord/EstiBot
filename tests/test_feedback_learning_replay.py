from pathlib import Path
import copy
import ast
import json

from qq_hermes_bridge import feedback_learning_eval


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "feedback_learning_replay.json"


def test_feedback_learning_replay_recovers_bad_and_retains_good_preferences():
    result = feedback_learning_eval.evaluate_file(FIXTURE)
    assert result == {
        "schema_version": 1,
        "case_count": 4,
        "passed": 4,
        "score": 1.0,
        "failures": [],
    }


def test_feedback_replay_rejects_duplicate_and_coordinated_mutations(tmp_path):
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    duplicate = copy.deepcopy(payload)
    duplicate["cases"] = [copy.deepcopy(duplicate["cases"][0]) for _ in range(4)]
    target = tmp_path / "duplicate.json"
    target.write_text(json.dumps(duplicate), encoding="utf-8")
    result = feedback_learning_eval.evaluate_file(target)
    assert result["score"] == 0.0
    assert result["failures"] == ["schema:case"]

    coordinated = copy.deepcopy(payload)
    case = coordinated["cases"][0]
    case["seed"]["count"] = 1
    case["expect"] = "unchanged"
    target = tmp_path / "coordinated.json"
    target.write_text(json.dumps(coordinated), encoding="utf-8")
    result = feedback_learning_eval.evaluate_file(target)
    assert result["score"] == 0.0
    assert result["failures"] == ["schema:case"]


def test_feedback_replay_rejects_symlink_without_reading_target(tmp_path):
    link = tmp_path / "feedback.json"
    link.symlink_to(FIXTURE)
    result = feedback_learning_eval.evaluate_file(link)
    assert result["failures"] == ["schema:path"]


def test_feedback_replay_cli_is_aggregate_only(capsys):
    assert feedback_learning_eval.main([str(FIXTURE)]) == 0
    output = capsys.readouterr().out
    assert "mild_teasing" not in output
    assert "directness" not in output
    assert "message_length" not in output
    assert "PRIVATE" not in output
    assert '"score": 1.0' in output


def test_feedback_replay_has_no_runtime_network_model_or_private_state_imports():
    tree = ast.parse(Path(feedback_learning_eval.__file__).read_text(encoding="utf-8"))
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
    assert imported.isdisjoint({
        "runtime", "socket", "httpx", "requests", "asyncio", "model_client",
        "onebot", "subprocess", "os",
    })

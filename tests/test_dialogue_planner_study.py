import ast
import hashlib
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import dialogue_planner_shadow, dialogue_planner_study


ROOT = Path(__file__).resolve().parents[1]
CHALLENGE = ROOT / "tests/fixtures/dialogue_planner_challenge.json"
ASSIGNMENTS = ROOT / "tests/fixtures/dialogue_planner_annotation_assignments.json"
ASSIGNMENTS_SHA256 = (
    "da3732a74e537ec89482594b2f61a3056069cb2dce6c095caf61e84ff9cfbf72"
)


def _write_json(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )


def _completed_annotation_packets(tmp_path, *, with_disagreement=False):
    challenge = json.loads(CHALLENGE.read_bytes())
    gold_by_id = {
        case["case_id"]: case["gold"]
        for case in challenge["cases"]
    }
    disagreement_case_id = challenge["cases"][0]["case_id"]
    paths = {}
    hashes = {}
    for assignment_id in ("annotator-a", "annotator-b"):
        packet = dialogue_planner_study.build_annotation_packet(
            CHALLENGE,
            ASSIGNMENTS,
            assignment_id,
        )
        for case in packet["cases"]:
            case["labels"] = dict(gold_by_id[case["case_id"]])
            if (
                with_disagreement
                and assignment_id == "annotator-b"
                and case["case_id"] == disagreement_case_id
            ):
                case["labels"]["intent"] = (
                    "share"
                    if case["labels"]["intent"] != "share"
                    else "information"
                )
        path = tmp_path / f"{assignment_id}.json"
        _write_json(path, packet)
        paths[assignment_id] = path
        hashes[assignment_id] = dialogue_planner_study.challenge_sha256(path)
    return paths, hashes


def _completed_adjudication(tmp_path, packet_paths, packet_hashes):
    challenge = json.loads(CHALLENGE.read_bytes())
    gold_by_id = {
        case["case_id"]: case["gold"]
        for case in challenge["cases"]
    }
    adjudication = dialogue_planner_study.build_adjudication_template(
        CHALLENGE,
        ASSIGNMENTS,
        packet_paths,
        expected_annotation_packet_sha256s=packet_hashes,
    )
    adjudication["independent_annotation_attested"] = True
    adjudication["adjudication_attested"] = True
    for case in adjudication["cases"]:
        case["gold"] = dict(gold_by_id[case["case_id"]])
    path = tmp_path / "adjudicated.json"
    _write_json(path, adjudication)
    return adjudication, path, dialogue_planner_study.challenge_sha256(path)


def test_frozen_development_challenge_has_complete_balanced_coverage():
    value = json.loads(CHALLENGE.read_bytes())

    assert dialogue_planner_study.challenge_sha256(CHALLENGE) == (
        dialogue_planner_study.FROZEN_CHALLENGE_SHA256
    )
    assert value["schema_version"] == 1
    assert value["label_source"] == "machine_development_only"
    assert len(value["cases"]) == 28
    categories = [case["category"] for case in value["cases"]]
    assert {
        category: categories.count(category)
        for category in dialogue_planner_study.REQUIRED_CATEGORIES
    } == {
        category: 4
        for category in dialogue_planner_study.REQUIRED_CATEGORIES
    }
    assert sum(bool(case["high_risk"]) for case in value["cases"]) == 16


def test_mechanical_study_preserves_negative_errors_and_cannot_pass_human_gate():
    result = dialogue_planner_study.evaluate_challenge(CHALLENGE)

    assert result["case_count"] == 28
    assert result["total_critical_errors"] == {
        "control": 46,
        "treatment": 4,
    }
    assert result["absolute_error_gain"] == 42
    assert result["relative_error_gain"] == 0.913043
    assert result["severe_high_risk_regressions"] == 0
    assert result["category_regressions"] == 0
    assert result["fallback_cases"] == 3
    assert result["fallback_failures"] == 0
    assert result["mechanics_gate_passed"] is True
    assert result["human_labels_present"] is False
    assert result["offline_gate_passed"] is False
    assert result["human_gate_status"] == "pending"
    assert result["content_hidden"] is True
    assert result["identifiers_hidden"] is True


def test_study_rejects_hash_drift_before_evaluation():
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:hash$",
    ):
        dialogue_planner_study.evaluate_challenge(
            CHALLENGE,
            expected_sha256="0" * 64,
        )
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:hash$",
    ):
        dialogue_planner_study.evaluate_challenge(
            CHALLENGE,
            expected_sha256=None,
        )


def test_development_entry_cannot_be_relabelled_as_human_evidence(tmp_path):
    forged = json.loads(CHALLENGE.read_bytes())
    forged["label_source"] = "human_adjudicated"
    path = tmp_path / "forged-human.json"
    path.write_text(
        json.dumps(forged, ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )

    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:label_source$",
    ):
        dialogue_planner_study.evaluate_challenge(
            path,
            expected_sha256=dialogue_planner_study.challenge_sha256(path),
        )


def test_annotation_assignments_are_mutually_blind_complete_and_hash_pinned():
    raw = ASSIGNMENTS.read_bytes()
    value = json.loads(raw)
    case_ids = {
        case["case_id"]
        for case in json.loads(CHALLENGE.read_bytes())["cases"]
    }

    assert hashlib.sha256(raw).hexdigest() == ASSIGNMENTS_SHA256
    assert value["predictions_hidden"] is True
    assert value["arm_identity_hidden"] is True
    assert value["instructions"]["independent_annotation_required"] is True
    assert value["instructions"]["adjudication_required"] is True
    assert "gold" not in repr(value)
    assert len(value["assignments"]) == 2
    first, second = value["assignments"]
    assert set(first["case_ids"]) == case_ids
    assert set(second["case_ids"]) == case_ids
    assert first["case_ids"] != second["case_ids"]
    assert len(first["case_ids"]) == len(set(first["case_ids"])) == 28
    assert len(second["case_ids"]) == len(set(second["case_ids"])) == 28


def test_generated_annotation_packets_hide_gold_and_both_planner_arms():
    first = dialogue_planner_study.build_annotation_packet(
        CHALLENGE,
        ASSIGNMENTS,
        "annotator-a",
    )
    second = dialogue_planner_study.build_annotation_packet(
        CHALLENGE,
        ASSIGNMENTS,
        "annotator-b",
    )

    assert dialogue_planner_study.FROZEN_ASSIGNMENTS_SHA256 == ASSIGNMENTS_SHA256
    assert first["predictions_hidden"] is True
    assert first["development_gold_hidden"] is True
    assert first["independent_annotation_required"] is True
    assert first["adjudication_required"] is True
    assert len(first["cases"]) == len(second["cases"]) == 28
    assert [case["case_id"] for case in first["cases"]] != [
        case["case_id"] for case in second["cases"]
    ]
    rendered = json.dumps((first, second), ensure_ascii=False)
    for forbidden in (
        '"gold"',
        "legacy_flat_v1",
        "relation_aware_v1",
        '"control"',
        '"treatment"',
    ):
        assert forbidden not in rendered
    assert all(
        set(case["labels"]) == set(dialogue_planner_study.CRITICAL_FIELDS)
        and all(value is None for value in case["labels"].values())
        for packet in (first, second)
        for case in packet["cases"]
    )


def test_human_adjudication_requires_separate_hash_pinned_attested_artifact(
    tmp_path,
):
    packet_paths, packet_hashes = _completed_annotation_packets(
        tmp_path,
        with_disagreement=True,
    )
    template = dialogue_planner_study.build_adjudication_template(
        CHALLENGE,
        ASSIGNMENTS,
        packet_paths,
        expected_annotation_packet_sha256s=packet_hashes,
    )
    assert template["independent_annotation_attested"] is False
    assert template["adjudication_attested"] is False
    assert all("current" in case and "recent" in case for case in template["cases"])
    assert all(
        set(case["annotations"]) == {"annotator-a", "annotator-b"}
        for case in template["cases"]
    )
    assert all(
        all(value is None for value in case["gold"].values())
        for case in template["cases"]
    )

    # Mechanical rehearsal only: temp-file labels are synthesized by this test.
    # They prove validation mechanics and are not retained as real human evidence.
    _, path, adjudication_hash = _completed_adjudication(
        tmp_path,
        packet_paths,
        packet_hashes,
    )
    result = dialogue_planner_study.evaluate_human_adjudication(
        CHALLENGE,
        ASSIGNMENTS,
        packet_paths,
        path,
        expected_annotation_packet_sha256s=packet_hashes,
        expected_adjudication_sha256=adjudication_hash,
    )

    assert result["label_source"] == "human_adjudicated"
    assert result["human_labels_present"] is True
    assert result["offline_gate_passed"] is True
    assert result["human_process_attested"] is True
    assert result["annotation_packet_hashes_distinct"] is True
    assert result["annotator_disagreement_cases"] == 1
    assert result["annotator_disagreements"] == {
        field: int(field == "intent")
        for field in dialogue_planner_study.CRITICAL_FIELDS
    }
    assert result["source_challenge_sha256"] == (
        dialogue_planner_study.FROZEN_CHALLENGE_SHA256
    )
    assert "current" not in repr(result)


def test_completed_annotation_packet_rejects_hash_and_content_drift(tmp_path):
    packet_paths, packet_hashes = _completed_annotation_packets(tmp_path)
    packet = json.loads(packet_paths["annotator-a"].read_bytes())
    packet["cases"][0]["current"] = "invented but altered dialogue"
    _write_json(packet_paths["annotator-a"], packet)

    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:hash$",
    ):
        dialogue_planner_study.build_adjudication_template(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            expected_annotation_packet_sha256s=packet_hashes,
        )

    packet_paths, packet_hashes = _completed_annotation_packets(tmp_path)
    packet = json.loads(packet_paths["annotator-a"].read_bytes())
    packet["cases"][0]["control"] = {"intent": "information"}
    _write_json(packet_paths["annotator-a"], packet)
    packet_hashes["annotator-a"] = dialogue_planner_study.challenge_sha256(
        packet_paths["annotator-a"]
    )
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:human_protocol$",
    ):
        dialogue_planner_study.build_adjudication_template(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            expected_annotation_packet_sha256s=packet_hashes,
        )

    packet_hashes["annotator-a"] = dialogue_planner_study.challenge_sha256(
        packet_paths["annotator-a"]
    )
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:human_protocol$",
    ):
        dialogue_planner_study.build_adjudication_template(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            expected_annotation_packet_sha256s=packet_hashes,
        )


def test_completed_annotation_packet_rejects_missing_or_incomplete_input(tmp_path):
    packet_paths, packet_hashes = _completed_annotation_packets(tmp_path)
    packet_paths["annotator-a"] = tmp_path / "missing.json"
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:read$",
    ):
        dialogue_planner_study.build_adjudication_template(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            expected_annotation_packet_sha256s=packet_hashes,
        )

    packet_paths, packet_hashes = _completed_annotation_packets(tmp_path)
    packet = json.loads(packet_paths["annotator-b"].read_bytes())
    packet["cases"][0]["labels"]["intent"] = None
    _write_json(packet_paths["annotator-b"], packet)
    packet_hashes["annotator-b"] = dialogue_planner_study.challenge_sha256(
        packet_paths["annotator-b"]
    )
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:gold$",
    ):
        dialogue_planner_study.build_adjudication_template(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            expected_annotation_packet_sha256s=packet_hashes,
        )


def test_human_adjudication_rejects_unpinned_or_drifted_content(tmp_path):
    packet_paths, packet_hashes = _completed_annotation_packets(tmp_path)
    adjudication, path, adjudication_hash = _completed_adjudication(
        tmp_path,
        packet_paths,
        packet_hashes,
    )
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:hash$",
    ):
        dialogue_planner_study.evaluate_human_adjudication(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            path,
            expected_annotation_packet_sha256s=packet_hashes,
            expected_adjudication_sha256="0" * 64,
        )

    adjudication["cases"][0]["current"] = "altered adjudication dialogue"
    _write_json(path, adjudication)
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:human_protocol$",
    ):
        dialogue_planner_study.evaluate_human_adjudication(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            path,
            expected_annotation_packet_sha256s=packet_hashes,
            expected_adjudication_sha256=(
                dialogue_planner_study.challenge_sha256(path)
            ),
        )

    adjudication, path, _ = _completed_adjudication(
        tmp_path,
        packet_paths,
        packet_hashes,
    )
    adjudication["cases"][0]["annotations"]["annotator-a"]["intent"] = "share"
    _write_json(path, adjudication)
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:human_protocol$",
    ):
        dialogue_planner_study.evaluate_human_adjudication(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            path,
            expected_annotation_packet_sha256s=packet_hashes,
            expected_adjudication_sha256=(
                dialogue_planner_study.challenge_sha256(path)
            ),
        )

    adjudication, path, _ = _completed_adjudication(
        tmp_path,
        packet_paths,
        packet_hashes,
    )
    adjudication["adjudication_attested"] = False
    _write_json(path, adjudication)
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:human_protocol$",
    ):
        dialogue_planner_study.evaluate_human_adjudication(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            path,
            expected_annotation_packet_sha256s=packet_hashes,
            expected_adjudication_sha256=(
                dialogue_planner_study.challenge_sha256(path)
            ),
        )

    adjudication, path, _ = _completed_adjudication(
        tmp_path,
        packet_paths,
        packet_hashes,
    )
    adjudication["cases"][0]["gold"]["intent"] = None
    _write_json(path, adjudication)
    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:gold$",
    ):
        dialogue_planner_study.evaluate_human_adjudication(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            path,
            expected_annotation_packet_sha256s=packet_hashes,
            expected_adjudication_sha256=(
                dialogue_planner_study.challenge_sha256(path)
            ),
        )

    with pytest.raises(
        dialogue_planner_study.DialoguePlannerStudyError,
        match="^study:human_protocol$",
    ):
        dialogue_planner_study.build_adjudication_template(
            CHALLENGE,
            ASSIGNMENTS,
            packet_paths,
            expected_annotation_packet_sha256s={
                "annotator-a": packet_hashes["annotator-a"],
                "annotator-b": packet_hashes["annotator-a"],
            },
        )


def test_human_study_cli_writes_blind_packet_once_with_safe_receipt(
    tmp_path,
    capsys,
):
    output = tmp_path / "packet-a.json"
    assert dialogue_planner_study.main([
        "packet",
        str(CHALLENGE),
        str(ASSIGNMENTS),
        "annotator-a",
        str(output),
    ]) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt == {
        "schema": dialogue_planner_study.CLI_SCHEMA,
        "status": "packet_written",
        "assignment_id": "annotator-a",
        "sha256": dialogue_planner_study.challenge_sha256(output),
        "content_hidden": True,
        "identifiers_hidden": True,
    }
    assert json.loads(output.read_bytes()) == (
        dialogue_planner_study.build_annotation_packet(
            CHALLENGE,
            ASSIGNMENTS,
            "annotator-a",
        )
    )
    assert output.stat().st_mode & 0o777 == 0o600
    assert str(output) not in repr(receipt)

    assert dialogue_planner_study.main([
        "packet",
        str(CHALLENGE),
        str(ASSIGNMENTS),
        "annotator-a",
        str(output),
    ]) == 2
    failure = json.loads(capsys.readouterr().out)
    assert failure["error"] == "study:output"
    assert str(output) not in repr(failure)

    target = tmp_path / "existing-target.json"
    target.write_text("sentinel", encoding="utf-8")
    link = tmp_path / "packet-link.json"
    link.symlink_to(target)
    assert dialogue_planner_study.main([
        "packet",
        str(CHALLENGE),
        str(ASSIGNMENTS),
        "annotator-a",
        str(link),
    ]) == 2
    assert json.loads(capsys.readouterr().out)["error"] == "study:output"
    assert target.read_text(encoding="utf-8") == "sentinel"


def test_human_study_cli_builds_and_evaluates_attested_adjudication(
    tmp_path,
    capsys,
):
    packet_paths, packet_hashes = _completed_annotation_packets(
        tmp_path,
        with_disagreement=True,
    )
    adjudication_path = tmp_path / "adjudication.json"
    assert dialogue_planner_study.main([
        "adjudication",
        str(CHALLENGE),
        str(ASSIGNMENTS),
        str(packet_paths["annotator-a"]),
        packet_hashes["annotator-a"],
        str(packet_paths["annotator-b"]),
        packet_hashes["annotator-b"],
        str(adjudication_path),
    ]) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["status"] == "adjudication_written"
    assert receipt["sha256"] == dialogue_planner_study.challenge_sha256(
        adjudication_path
    )

    adjudication = json.loads(adjudication_path.read_bytes())
    challenge = json.loads(CHALLENGE.read_bytes())
    gold_by_id = {
        case["case_id"]: case["gold"]
        for case in challenge["cases"]
    }
    adjudication["independent_annotation_attested"] = True
    adjudication["adjudication_attested"] = True
    for case in adjudication["cases"]:
        case["gold"] = dict(gold_by_id[case["case_id"]])
    _write_json(adjudication_path, adjudication)
    adjudication_hash = dialogue_planner_study.challenge_sha256(
        adjudication_path
    )

    assert dialogue_planner_study.main([
        "evaluate",
        str(CHALLENGE),
        str(ASSIGNMENTS),
        str(packet_paths["annotator-a"]),
        packet_hashes["annotator-a"],
        str(packet_paths["annotator-b"]),
        packet_hashes["annotator-b"],
        str(adjudication_path),
        adjudication_hash,
    ]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["offline_gate_passed"] is True
    assert result["annotator_disagreement_cases"] == 1
    assert "cases" not in result
    assert "current" not in repr(result)
    assert challenge["cases"][0]["current"] not in repr(result)


def test_human_study_cli_rejects_invalid_shape_and_stale_hash_content_safely(
    tmp_path,
    capsys,
):
    assert dialogue_planner_study.main([]) == 2
    invalid = json.loads(capsys.readouterr().out)
    assert invalid["error"] == "study:invalid_arguments"

    packet_paths, packet_hashes = _completed_annotation_packets(tmp_path)
    output = tmp_path / "adjudication.json"
    assert dialogue_planner_study.main([
        "adjudication",
        str(CHALLENGE),
        str(ASSIGNMENTS),
        str(packet_paths["annotator-a"]),
        "0" * 64,
        str(packet_paths["annotator-b"]),
        packet_hashes["annotator-b"],
        str(output),
    ]) == 2
    failure = json.loads(capsys.readouterr().out)
    assert failure["error"] == "study:hash"
    rendered = repr(failure)
    assert str(output) not in rendered
    assert not output.exists()

    assert dialogue_planner_study.main([
        "packet",
        "bad\x00challenge",
        str(ASSIGNMENTS),
        "annotator-a",
        str(output),
    ]) == 2
    assert json.loads(capsys.readouterr().out)["error"] == "study:read"

    assert dialogue_planner_study.main([
        "packet",
        str(CHALLENGE),
        str(ASSIGNMENTS),
        "annotator-a",
        "bad\x00output",
    ]) == 2
    assert json.loads(capsys.readouterr().out)["error"] == "study:output"


def test_human_study_cli_sanitizes_unexpected_internal_failure(
    tmp_path,
    capsys,
    monkeypatch,
):
    def fail(*_args, **_kwargs):
        raise RuntimeError("private path and dialogue must stay hidden")

    monkeypatch.setattr(dialogue_planner_study, "build_annotation_packet", fail)
    assert dialogue_planner_study.main([
        "packet",
        str(CHALLENGE),
        str(ASSIGNMENTS),
        "annotator-a",
        str(tmp_path / "packet.json"),
    ]) == 2
    failure = json.loads(capsys.readouterr().out)
    assert failure["error"] == "study:invalid_arguments"
    assert "private" not in repr(failure)
    assert "must stay hidden" not in repr(failure)


def test_planner_owner_has_no_forbidden_runtime_or_io_dependencies():
    module_path = Path(dialogue_planner_shadow.__file__)
    tree = ast.parse(module_path.read_text(encoding="utf-8"))
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")

    forbidden = {
        "asyncio",
        "httpx",
        "os",
        "pathlib",
        "subprocess",
        "socket",
        "sqlite3",
        "qq_hermes_bridge.runtime",
        "qq_hermes_bridge.runtime_stats",
        "qq_hermes_bridge.metrics",
        "qq_hermes_bridge.vision",
        "qq_hermes_bridge.search",
    }
    assert not imports.intersection(forbidden)

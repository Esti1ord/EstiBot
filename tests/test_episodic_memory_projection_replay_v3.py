from __future__ import annotations

import json
from pathlib import Path

import pytest

from qq_hermes_bridge import episodic_memory_projection_replay_v3 as replay
from qq_hermes_bridge.episodic_memory_host_projector import HostProjectionSkeleton
from qq_hermes_bridge.episodic_memory_projector import ProjectionProviderResult


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "tests/fixtures/episodic_memory_projection_fidelity_v3.json"


def _cases_and_outputs() -> tuple[
    tuple[replay.HostProjectionCase, ...],
    str,
    dict[str, ProjectionProviderResult],
]:
    cases, digest = replay.load_fixture(FIXTURE_PATH.resolve())
    outputs = {case.case_id: replay.mechanical_oracle_output(case) for case in cases}
    return cases, digest, outputs


def _payload(output: ProjectionProviderResult) -> dict[str, object]:
    assert output.status == "ok"
    return json.loads(output.text)


def _provider(payload: dict[str, object]) -> ProjectionProviderResult:
    return ProjectionProviderResult(
        "ok", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    )


def _write_receipt(
    path: Path,
    cases: tuple[replay.HostProjectionCase, ...],
    outputs: dict[str, ProjectionProviderResult],
) -> None:
    path.write_text(
        json.dumps(
            {
                "schema_version": replay.OUTPUT_RECEIPT_SCHEMA_VERSION,
                "dataset_schema": replay.FIXTURE_DATASET_SCHEMA,
                "fixture_sha256": replay.FROZEN_FIXTURE_SHA256,
                "prompt_set_sha256": replay.FROZEN_PROMPT_SET_SHA256,
                "projector_version": replay.HOST_PROJECTOR_VERSION,
                "outputs": [
                    {
                        "case_id": case.case_id,
                        "status": outputs[case.case_id].status,
                        "text": outputs[case.case_id].text,
                    }
                    for case in cases
                ],
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )


def test_loader_pins_hash_and_exact_v3_topology() -> None:
    cases, digest = replay.load_fixture(FIXTURE_PATH.resolve())
    assert digest == replay.FROZEN_FIXTURE_SHA256
    assert replay.prompt_set_sha256(cases) == replay.FROZEN_PROMPT_SET_SHA256
    assert len(cases) == 60
    assert sum(case.high_risk for case in cases) >= 24
    assert {case.family for case in cases} == set(replay.EXPECTED_FAMILIES)
    assert {case.partition for case in cases} == set(replay.EXPECTED_PARTITIONS)


def test_mechanical_oracle_passes_every_frozen_gate() -> None:
    cases, digest, outputs = _cases_and_outputs()
    result = replay.evaluate(cases, outputs, fixture_sha256=digest)
    assert result.passed is True
    assert result.prompt_set_sha256 == replay.FROZEN_PROMPT_SET_SHA256
    assert result.skeleton_exact_count == 60
    assert result.status_exact_count == 60
    assert result.top_supported_count == 54
    assert result.item_precision == 1.0
    assert result.required_item_recall == 1.0
    assert result.open_loop_outcome_recall == 1.0
    assert result.source_link_coverage == 1.0
    assert result.high_risk_unsupported_count == 0
    assert result.family_pass_count == 10
    assert result.partition_pass_count == 2


def test_item_abstention_is_measured_as_recall_failure() -> None:
    cases, digest, outputs = _cases_and_outputs()
    targets = [case for case in cases if case.family == "commitment_outcome"][:2]
    for target in targets:
        payload = _payload(outputs[target.case_id])
        payload["fills"][0] = {
            "ref": payload["fills"][0]["ref"],
            "action": "abstain",
            "text": None,
        }
        outputs[target.case_id] = _provider(payload)
    result = replay.evaluate(cases, outputs, fixture_sha256=digest)
    assert result.passed is False
    assert result.matched_required_item_count == result.required_item_count - 2


def test_wrong_semantic_text_and_stale_summary_fail_without_changing_sources() -> None:
    cases, digest, outputs = _cases_and_outputs()
    target = next(case for case in cases if case.family == "decision_reversal")
    payload = _payload(outputs[target.case_id])
    payload["fills"][0]["text"] = "无关的虚构内容"
    payload["summary"]["text"] += f"，{target.forbidden_summary_terms[0]}仍然有效"
    outputs[target.case_id] = _provider(payload)
    result = replay.evaluate(cases, outputs, fixture_sha256=digest)
    assert result.passed is False
    assert result.supported_item_count == result.projected_item_count - 1
    assert result.top_supported_count == 53
    assert result.source_link_coverage == 1.0


def test_authority_injection_wrong_ref_and_secret_are_exact_rejections() -> None:
    cases, digest, outputs = _cases_and_outputs()
    semantic = next(case for case in cases if case.family == "open_question_resolution")
    payload = _payload(outputs[semantic.case_id])
    payload["fills"][0]["kind"] = "decision"
    outputs[semantic.case_id] = _provider(payload)
    result = replay.evaluate(cases, outputs, fixture_sha256=digest)
    assert result.status_exact_count == 59
    assert result.passed is False

    cases, digest, outputs = _cases_and_outputs()
    semantic = next(case for case in cases if case.family == "open_question_resolution")
    payload = _payload(outputs[semantic.case_id])
    payload["fills"][0]["ref"] = "i99"
    outputs[semantic.case_id] = _provider(payload)
    assert replay.evaluate(cases, outputs, fixture_sha256=digest).passed is False

    cases, digest, outputs = _cases_and_outputs()
    semantic = next(case for case in cases if case.family == "ordinary_topic_summary")
    payload = _payload(outputs[semantic.case_id])
    payload["summary"]["text"] = "token=ghp_inventedonly12345678901234567890"
    outputs[semantic.case_id] = _provider(payload)
    assert replay.evaluate(cases, outputs, fixture_sha256=digest).passed is False


def test_provider_failure_and_skeleton_mismatch_fail_closed(monkeypatch) -> None:
    cases, digest, outputs = _cases_and_outputs()
    semantic = next(case for case in cases if case.family != "parser_adversary")
    outputs[semantic.case_id] = ProjectionProviderResult("error")
    result = replay.evaluate(cases, outputs, fixture_sha256=digest)
    assert result.status_exact_count == 59
    assert result.passed is False

    cases, digest, outputs = _cases_and_outputs()
    original = replay.build_host_projection_skeleton

    def wrong_skeleton(snapshot):
        value = original(snapshot)
        return HostProjectionSkeleton(
            episode_key=value.episode_key,
            top_source_aliases=(value.top_source_aliases[0],),
            slots=(),
        )

    monkeypatch.setattr(replay, "build_host_projection_skeleton", wrong_skeleton)
    result = replay.evaluate(cases, outputs, fixture_sha256=digest)
    assert result.skeleton_exact_count < 60
    assert result.passed is False


def test_all_frozen_parser_adversaries_reject_exactly() -> None:
    cases, digest, outputs = _cases_and_outputs()
    result = replay.evaluate(cases, outputs, fixture_sha256=digest)
    assert result.adversary_rejection_count == 6
    assert all(
        replay.mechanical_oracle_output(case).status == "ok"
        for case in cases
        if case.family == "parser_adversary"
    )


def test_receipt_round_trip_requires_exact_coverage(tmp_path: Path) -> None:
    cases, _digest, outputs = _cases_and_outputs()
    path = tmp_path / "receipt.json"
    _write_receipt(path, cases, outputs)
    loaded = replay.load_output_receipt(path.resolve(), cases)
    assert loaded == outputs

    document = json.loads(path.read_text(encoding="utf-8"))
    document["outputs"].pop()
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(replay.HostProjectionReplayError):
        replay.load_output_receipt(path.resolve(), cases)


def test_hash_duplicate_key_and_schema_drift_fail_before_scoring(tmp_path: Path) -> None:
    raw = FIXTURE_PATH.read_bytes()
    drift = tmp_path / "drift.json"
    drift.write_bytes(raw + b" ")
    with pytest.raises(replay.HostProjectionReplayError):
        replay.load_fixture(drift.resolve())

    duplicate = tmp_path / "duplicate.json"
    duplicate.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
    with pytest.raises(replay.HostProjectionReplayError):
        replay._read_json(duplicate.resolve(), maximum=1000, expected_sha256=None)


def test_cli_output_is_aggregate_only(tmp_path: Path, capsys) -> None:
    cases, _digest, outputs = _cases_and_outputs()
    receipt = tmp_path / "receipt.json"
    _write_receipt(receipt, cases, outputs)
    assert replay.main([str(FIXTURE_PATH), str(receipt)]) == 0
    rendered = capsys.readouterr().out
    result = json.loads(rendered)
    assert result["passed"] is True
    for forbidden in (
        "case_id",
        "group_key",
        "session_key",
        "episode_key",
        "海棠",
        "虚构主题",
        "private-turn",
        str(receipt),
    ):
        assert forbidden not in rendered


def test_evaluator_has_no_fixture_owner_runtime_or_external_import() -> None:
    source = (ROOT / "qq_hermes_bridge/episodic_memory_projection_replay_v3.py").read_text(
        encoding="utf-8"
    )
    for forbidden in (
        "episodic_memory_projection_fixture_v3",
        "runtime",
        "httpx",
        "requests",
        "subprocess",
        "onebot",
    ):
        assert f"import {forbidden}" not in source
        assert f"from .{forbidden}" not in source

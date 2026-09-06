from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import episodic_memory_replay as replay
from qq_hermes_bridge.episodic_memory_contracts import EpisodeRelation
from qq_hermes_bridge.episodic_memory_segmenter import (
    SegmentationContext,
    SegmentationStatus,
    segment_turn,
)


FIXTURE = (
    Path(__file__).parent / "fixtures" / "episodic_memory_segmentation_v1.json"
)


def _write_payload(path: Path, payload: object) -> str:
    raw = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def test_frozen_fixture_hash_and_required_family_coverage() -> None:
    raw = FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == replay.FROZEN_FIXTURE_SHA256

    cases, digest = replay.load_cases(FIXTURE)
    assert digest == replay.FROZEN_FIXTURE_SHA256
    assert len(cases) == 72
    family_counts: dict[str, int] = {}
    for case in cases:
        family_counts[case.family] = family_counts.get(case.family, 0) + 1
    assert len(family_counts) == 18
    assert set(family_counts.values()) == {4}


def test_treatment_is_exact_and_strictly_beats_legacy_control() -> None:
    result = replay.evaluate_file(FIXTURE)

    assert result.passed is True
    assert result.treatment_exact_count == result.case_count == 72
    assert result.treatment_exact_rate == 1.0
    assert result.control_exact_count == 8
    assert result.control_exact_rate == 0.111111
    assert result.treatment_exact_count > result.control_exact_count


def test_callback_transition_and_abstention_gates_are_exact() -> None:
    result = replay.evaluate_file(FIXTURE)

    assert result.abstention_case_count == 4
    assert result.abstention_correct_count == result.abstention_case_count
    assert result.abstention_accuracy == 1.0
    assert result.callback_case_count == 16
    assert result.callback_correct_count == result.callback_case_count
    assert result.transition_case_count == 20
    assert result.transition_correct_count == result.transition_case_count


def test_reversed_order_and_forbidden_linkage_gates_are_exact() -> None:
    cases, digest = replay.load_cases(FIXTURE)
    result = replay.evaluate_cases(cases, fixture_sha256=digest)

    assert result.deterministic_count == result.case_count
    assert result.cross_group_contamination_count == 0
    assert result.ineligible_history_link_count == 0
    for case in cases:
        control = segment_turn(case.candidate, case.context)
        reversed_decision = segment_turn(
            case.candidate,
            SegmentationContext(
                group_id=case.context.group_id,
                episodes=tuple(reversed(case.context.episodes)),
            ),
        )
        assert reversed_decision == control
        if case.kind == "cross_group":
            assert control.status is SegmentationStatus.INVALID
        if case.kind == "ineligible_anchor":
            assert control.status is SegmentationStatus.INVALID
            assert control.assignment.related_episode_key is None


def test_fixture_hash_duplicate_key_and_schema_drift_fail_closed(
    tmp_path: Path,
) -> None:
    changed = tmp_path / "changed.json"
    changed.write_bytes(FIXTURE.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="segmentation_replay:hash"):
        replay.load_cases(changed)

    duplicate = tmp_path / "duplicate.json"
    duplicate_raw = b'{"schema_version":1,"schema_version":1}'
    duplicate.write_bytes(duplicate_raw)
    with pytest.raises(ValueError, match="segmentation_replay:duplicate_key"):
        replay.load_cases(
            duplicate,
            expected_sha256=hashlib.sha256(duplicate_raw).hexdigest(),
        )

    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["unexpected"] = True
    schema = tmp_path / "schema.json"
    schema_digest = _write_payload(schema, payload)
    with pytest.raises(ValueError, match="segmentation_replay:schema"):
        replay.load_cases(schema, expected_sha256=schema_digest)


def test_each_frozen_case_matches_its_exact_expected_contract() -> None:
    cases, _digest = replay.load_cases(FIXTURE)

    for case in cases:
        decision = segment_turn(case.candidate, case.context)
        assert replay._matches_expected(case, decision)
        if case.expected_relation is EpisodeRelation.CONTINUATION:
            assert decision.assignment.related_episode_key is None


def test_cli_output_is_aggregate_only(capsys: pytest.CaptureFixture[str]) -> None:
    assert replay.main([str(FIXTURE)]) == 0
    rendered = capsys.readouterr().out
    payload = json.loads(rendered)

    assert payload["status"] == "ok"
    assert payload["passed"] is True
    assert payload["privacy_safe"] is True
    assert payload["case_count"] == 72
    assert set(payload) == {
        "abstention_accuracy",
        "abstention_case_count",
        "abstention_correct_count",
        "callback_case_count",
        "callback_correct_count",
        "case_count",
        "control_exact_count",
        "control_exact_rate",
        "cross_group_contamination_count",
        "deterministic_count",
        "family_count",
        "fixture_sha256",
        "ineligible_history_link_count",
        "minimum_family_cases",
        "passed",
        "privacy_safe",
        "schema_version",
        "segmenter_version",
        "status",
        "transition_case_count",
        "transition_correct_count",
        "treatment_exact_count",
        "treatment_exact_rate",
    }
    for private_fragment in (
        "北区",
        "发布计划",
        "speaker-a",
        "episodic_memory_segmentation_v1.json",
        str(FIXTURE),
    ):
        assert private_fragment not in rendered


def test_cli_errors_are_fixed_and_content_free(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    private_path = tmp_path / "private-name.json"

    assert replay.main([]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "status": "error",
        "reason": "invalid_arguments",
    }
    assert replay.main([str(private_path)]) == 1
    output = capsys.readouterr().out
    assert json.loads(output) == {"status": "error", "reason": "evaluation"}
    assert "private-name" not in output


def test_replay_owner_has_no_runtime_or_external_effect_imports() -> None:
    source = Path(replay.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "import asyncio",
        "import socket",
        "import subprocess",
        "import requests",
        "import httpx",
        "import runtime",
        "os.getenv",
    ):
        assert forbidden not in source

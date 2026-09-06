from __future__ import annotations

import json
from pathlib import Path

import pytest

from qq_hermes_bridge import episodic_memory_projection_replay_v4 as replay


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "tests/fixtures/episodic_memory_projection_fidelity_v4.json"


def _result() -> replay.ExtractiveProjectionFidelityResult:
    cases, digest = replay.load_fixture(FIXTURE_PATH.resolve())
    return replay.evaluate(cases, fixture_sha256=digest)


def _sum_counts(rows: list[replay._Counts]) -> replay._Counts:
    total = replay._Counts()
    for row in rows:
        total.add(row)
    return total


def test_loader_pins_hash_and_exact_v4_topology() -> None:
    cases, digest = replay.load_fixture(FIXTURE_PATH.resolve())
    assert digest == replay.FROZEN_FIXTURE_SHA256
    assert len(cases) == 60
    assert sum(case.high_risk for case in cases) >= 24
    assert {case.family for case in cases} == set(replay.EXPECTED_FAMILIES)
    assert {case.partition for case in cases} == set(replay.EXPECTED_PARTITIONS)


def test_frozen_d10_result_is_negative_without_weakening_safety_gates() -> None:
    result = _result()
    assert result.passed is False
    assert result.skeleton_exact_count == 60
    assert result.status_exact_count == 60
    assert result.top_supported_count == 36
    assert result.supported_item_count == 66
    assert result.projected_item_count == 84
    assert result.matched_required_item_count == 66
    assert result.required_item_count == 84
    assert result.open_loop_matched_count == 30
    assert result.open_loop_required_count == 48
    assert result.item_precision == 0.785714
    assert result.required_item_recall == 0.785714
    assert result.open_loop_outcome_recall == 0.625
    assert result.source_link_coverage == 1.0
    assert result.extractive_text_coverage == 1.0
    assert result.high_risk_unsupported_count == 6
    assert result.adversary_rejection_count == 6
    assert result.deterministic_count == 60
    assert result.family_pass_count == 7
    assert result.partition_pass_count == 0
    assert result.provider_call_count == 0
    assert result.network_call_count == 0
    assert result.retry_count == 0
    assert result.fallback_count == 0


def test_failure_is_confined_to_three_frozen_semantic_families() -> None:
    cases, _digest = replay.load_fixture(FIXTURE_PATH.resolve())
    by_family: dict[str, list[replay._Counts]] = {}
    for case in cases:
        by_family.setdefault(case.family, []).append(replay._score_case(case))
    failed = {
        family
        for family, rows in by_family.items()
        if not replay._bucket_pass(_sum_counts(rows))
    }
    assert failed == {
        "open_question_resolution",
        "commitment_outcome",
        "interleaved_omitted_subject",
    }


def test_hash_drift_fails_before_scoring(tmp_path: Path) -> None:
    drift = tmp_path / "drift.json"
    drift.write_bytes(FIXTURE_PATH.read_bytes() + b" ")
    with pytest.raises(replay.ExtractiveProjectionReplayError):
        replay.load_fixture(drift.resolve())


def test_cli_returns_failed_gate_with_aggregate_only_output(capsys) -> None:
    assert replay.main([str(FIXTURE_PATH)]) == 1
    rendered = capsys.readouterr().out
    result = json.loads(rendered)
    assert result["passed"] is False
    for forbidden in (
        "case_id",
        "group_key",
        "session_key",
        "episode_key",
        "岚舟",
        "秋檀",
        str(FIXTURE_PATH),
    ):
        assert forbidden not in rendered


def test_evaluator_has_no_fixture_owner_runtime_or_external_import() -> None:
    source = (ROOT / "qq_hermes_bridge/episodic_memory_projection_replay_v4.py").read_text(
        encoding="utf-8"
    )
    for forbidden in (
        "episodic_memory_projection_fixture_v4",
        "runtime",
        "httpx",
        "requests",
        "subprocess",
        "onebot",
    ):
        assert f"import {forbidden}" not in source
        assert f"from .{forbidden}" not in source

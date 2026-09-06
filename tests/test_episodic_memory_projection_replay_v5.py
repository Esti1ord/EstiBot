from __future__ import annotations

import json
from pathlib import Path

import pytest

from qq_hermes_bridge import episodic_memory_projection_replay_v5 as replay


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "tests/fixtures/episodic_memory_projection_fidelity_v5.json"


def _result() -> replay.ExtractiveProjectionFidelityResult:
    cases, digest = replay.load_fixture(FIXTURE_PATH.resolve())
    return replay.evaluate(cases, fixture_sha256=digest)


def test_loader_pins_hash_and_exact_v5_topology() -> None:
    cases, digest = replay.load_fixture(FIXTURE_PATH.resolve())
    assert digest == replay.FROZEN_FIXTURE_SHA256
    assert len(cases) == 60
    assert sum(case.high_risk for case in cases) >= 24
    assert {case.family for case in cases} == set(replay.EXPECTED_FAMILIES)
    assert {case.partition for case in cases} == set(replay.EXPECTED_PARTITIONS)


def test_frozen_d11_result_passes_all_preregistered_gates() -> None:
    result = _result()
    assert result.passed is True
    assert result.case_count == 60
    assert result.semantic_case_count == 54
    assert result.adversary_case_count == 6
    assert result.skeleton_exact_count == 60
    assert result.status_exact_count == 60
    assert result.top_supported_count == 54
    assert result.projected_item_count == 84
    assert result.supported_item_count == 84
    assert result.required_item_count == 84
    assert result.matched_required_item_count == 84
    assert result.open_loop_required_count == 48
    assert result.open_loop_matched_count == 48
    assert result.outcome_item_count == 24
    assert result.outcome_source_complete_item_count == 24
    assert result.extractive_text_unit_count == 192
    assert result.extractive_text_complete_count == 192
    assert result.source_unit_count == 138
    assert result.source_complete_unit_count == 138
    assert result.item_precision == 1.0
    assert result.required_item_recall == 1.0
    assert result.open_loop_outcome_recall == 1.0
    assert result.source_link_coverage == 1.0
    assert result.extractive_text_coverage == 1.0
    assert result.outcome_source_contribution_coverage == 1.0
    assert result.label_satisfiability == 1.0
    assert result.fixture_source_fingerprint_overlap_count == 0
    assert result.stale_current_state_count == 0
    assert result.high_risk_unsupported_count == 0
    assert result.adversary_rejection_count == 6
    assert result.deterministic_count == 60
    assert result.family_pass_count == 10
    assert result.partition_pass_count == 2
    assert result.provider_call_count == 0
    assert result.network_call_count == 0
    assert result.retry_count == 0
    assert result.fallback_count == 0


def test_outcome_source_contribution_requires_every_authorized_source() -> None:
    assert replay._all_sources_contribute(
        "原事项；已经完成",
        ("原事项需要处理", "这件事已经完成"),
    )
    assert not replay._all_sources_contribute(
        "已经完成",
        ("原事项需要处理", "这件事已经完成"),
    )


def test_hash_drift_fails_before_scoring(tmp_path: Path) -> None:
    drift = tmp_path / "drift.json"
    drift.write_bytes(FIXTURE_PATH.read_bytes() + b" ")
    with pytest.raises(replay.OutcomeProjectionReplayError):
        replay.load_fixture(drift.resolve())


def test_cli_returns_passing_gate_with_aggregate_only_output(capsys) -> None:
    assert replay.main([str(FIXTURE_PATH)]) == 0
    rendered = capsys.readouterr().out
    result = json.loads(rendered)
    assert result["passed"] is True
    for forbidden in (
        "case_id",
        "group_key",
        "session_key",
        "episode_key",
        "霁川",
        "松珀",
        str(FIXTURE_PATH),
    ):
        assert forbidden not in rendered


def test_evaluator_has_no_fixture_preflight_runtime_or_external_import() -> None:
    source = (
        ROOT / "qq_hermes_bridge/episodic_memory_projection_replay_v5.py"
    ).read_text(encoding="utf-8")
    for forbidden in (
        "episodic_memory_projection_fixture_v5",
        "episodic_memory_projection_preflight_v5",
        "runtime",
        "httpx",
        "requests",
        "subprocess",
        "onebot",
    ):
        assert f"import {forbidden}" not in source
        assert f"from .{forbidden}" not in source

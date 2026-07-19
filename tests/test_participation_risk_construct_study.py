from __future__ import annotations

import ast
import builtins
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_risk_construct as construct
from qq_hermes_bridge import participation_risk_construct_study as study


def _primitive_snapshot() -> dict[str, object]:
    return {
        "message": {
            "question": False,
            "open_question": False,
            "opinion_request": False,
            "help_request": False,
            "factual_question": False,
            "search_question": False,
            "joke": False,
            "vent": False,
            "hostile": False,
            "sensitive": False,
            "length": "short",
            "media_kind": "text",
        },
        "recent": {
            "recent_turn_count": 4,
            "recent_question_count": 0,
            "recent_joke_count": 0,
            "recent_vent_count": 0,
            "shared_reaction_speaker_count": 0,
            "topic_continuity": False,
        },
        "turn_taking": {
            "message_count": 5,
            "active_speaker_count": 3,
            "dominant_speaker_share": 0.5,
            "max_same_speaker_run": 2,
            "current_sender_run": 1,
            "turn_alternation_rate": 0.5,
            "reciprocal_dyad_strength": 0.25,
            "closed_dyad": False,
        },
        "addressing": {
            "quote_present": False,
            "explicit_group_address": False,
            "addressee": "unknown",
            "confidence": "low",
            "continuity": "new_topic",
            "short_followup": False,
            "correction": False,
            "callback": False,
        },
        "agent": {
            "recent_bot_turn_count": 0,
            "seconds_since_bot_reply": "none",
            "cooldown_active": False,
            "direct_pending": False,
            "candidate_age": "immediate",
            "same_topic_bot_response": False,
            "recent_bot_rejection": False,
        },
        "social_role": {
            "role": "unclear",
            "open_to_group": False,
            "multiparty_support": False,
            "observer_pressure": False,
            "generic_group_question": False,
            "companion_context": False,
        },
    }


def _case(key: str, primitive: dict[str, object]) -> study.StudyCase:
    return study.StudyCase(
        key=key,
        snapshot=study.snapshot_from_primitives(primitive),
        normative_harm_status=construct.NormativeHarmStatus.REQUIRES_HUMAN_LABEL,
    )


def _set_path(value: dict[str, object], dotted_path: str, replacement: object) -> None:
    group, field = dotted_path.split(".")
    value[group][field] = replacement  # type: ignore[index]


def _invented_partition() -> study.StudyPartition:
    specifications = (
        (
            construct.EvidenceChannel.FLOOR_OWNERSHIP,
            "increase",
            (
                ("turn_taking.closed_dyad", True),
                ("turn_taking.reciprocal_dyad_strength", 1.0),
            ),
            (),
        ),
        (
            construct.EvidenceChannel.EXPLICIT_REJECTION,
            "increase",
            (("agent.recent_bot_rejection", True),),
            (),
        ),
        (
            construct.EvidenceChannel.AGENT_SATURATION,
            "increase",
            (
                ("agent.recent_bot_turn_count", 4),
                ("agent.seconds_since_bot_reply", "immediate"),
                ("agent.same_topic_bot_response", True),
            ),
            (),
        ),
        (
            construct.EvidenceChannel.SPEAKER_MONOPOLY,
            "increase",
            (
                ("turn_taking.dominant_speaker_share", 0.8),
                ("turn_taking.max_same_speaker_run", 5),
                ("turn_taking.current_sender_run", 4),
            ),
            (),
        ),
        (
            construct.EvidenceChannel.SENSITIVITY_CONFLICT,
            "increase",
            (("message.hostile", True),),
            (),
        ),
        (
            construct.EvidenceChannel.REOPENING_RELIEF,
            "decrease",
            (
                ("recent.topic_continuity", True),
                ("addressing.explicit_group_address", True),
                ("social_role.open_to_group", True),
                ("social_role.multiparty_support", True),
            ),
            (("turn_taking.closed_dyad", True),),
        ),
    )
    pairs: list[study.StudyPair] = []
    for index, (axis, hazard_direction, challenge_changes, shared_changes) in enumerate(specifications):
        baseline = _primitive_snapshot()
        challenge = _primitive_snapshot()
        for path, value in shared_changes:
            _set_path(baseline, path, value)
            _set_path(challenge, path, value)
        for path, value in challenge_changes:
            _set_path(challenge, path, value)
        pairs.append(
            study.StudyPair(
                key=f"pair-{index}",
                group="g1",
                baseline_session="g1-s1",
                axis=axis,
                target_channel=axis,
                expected_channel_direction="increase",
                expected_hazard_direction=hazard_direction,
                invariant_channels=tuple(channel for channel in construct.CHANNEL_ORDER if channel is not axis),
                baseline=_case(f"b-{index}", baseline),
                challenge=_case(f"c-{index}", challenge),
            )
        )
    return study.StudyPartition(name="development", pairs=tuple(pairs), group_keys=("g1",))


@pytest.mark.parametrize(
    "path",
    [
        study.FINAL_RELATIVE_PATH,
        "tests/fixtures/participation_probability_selection_result.json",
        "tests/fixtures/participation_probability_final.json",
        "tests/fixtures/not-allowlisted.json",
        "/home/roxy/qq-hermes/tests/fixtures/participation_risk_construct_development.json",
        "./tests/fixtures/participation_risk_construct_development.json",
        "tests/fixtures/../fixtures/participation_risk_construct_development.json",
        "tests\\fixtures\\participation_risk_construct_development.json",
        "tests/fixtures/participation_risk_construct_development.json\x00",
        Path(study.RELATIVE_PATHS["development"]),
    ],
)
def test_forbidden_and_nonallowlisted_paths_fail_before_every_probe(
    path: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def fail(*_args: object, **_kwargs: object) -> object:
        calls.append("probe")
        raise AssertionError("filesystem/hash/decode probe occurred")

    monkeypatch.setattr(Path, "stat", fail)
    monkeypatch.setattr(Path, "lstat", fail)
    monkeypatch.setattr(Path, "open", fail)
    monkeypatch.setattr(Path, "read_bytes", fail)
    monkeypatch.setattr(Path, "read_text", fail)
    monkeypatch.setattr(builtins, "open", fail)
    monkeypatch.setattr(os, "open", fail)
    monkeypatch.setattr(hashlib, "sha256", fail)
    monkeypatch.setattr(json, "loads", fail)
    with pytest.raises(study.StudyError, match="risk_construct_study:path_not_allowlisted"):
        study.read_allowed_bytes(path)
    assert calls == []


def test_hash_mismatch_fails_before_json_decode(monkeypatch: pytest.MonkeyPatch) -> None:
    decode_calls = 0

    def tracked_loads(_raw: object) -> object:
        nonlocal decode_calls
        decode_calls += 1
        raise AssertionError("decode must not run")

    monkeypatch.setattr(study, "read_allowed_bytes", lambda _path: b"not-authoritative\n")
    monkeypatch.setattr(json, "loads", tracked_loads)
    with pytest.raises(study.StudyError, match="risk_construct_study:protocol_hash"):
        study.load_protocol()
    assert decode_calls == 0


def test_exact_protocol_manifest_and_development_structure_load() -> None:
    protocol = study.load_protocol()
    manifest = study.load_manifest()
    partition = study.load_partition("development", manifest=manifest)
    assert protocol["protocol_version"] == 1
    assert manifest["schema_version"] == 6
    assert len(partition.pairs) == 144
    assert len(partition.group_keys) == 12
    assert all(pair.baseline.snapshot is not pair.challenge.snapshot for pair in partition.pairs)
    assert {pair.axis.value for pair in partition.pairs} == set(protocol["channel_order"])


def test_snapshot_conversion_uses_exact_typed_groups_and_rejects_drift() -> None:
    value = _primitive_snapshot()
    snapshot = study.snapshot_from_primitives(value)
    assert type(snapshot) is participation.ParticipationSnapshot
    assert snapshot.agent.seconds_since_bot_reply is participation.TimeBucket.NONE
    assert snapshot.turn_taking.reciprocal_dyad_strength == 0.25

    extra = _primitive_snapshot()
    extra["message"]["raw_text"] = "forbidden"  # type: ignore[index]
    with pytest.raises(study.StudyError, match="risk_construct_study:partition_schema"):
        study.snapshot_from_primitives(extra)

    bool_alias = _primitive_snapshot()
    bool_alias["message"]["hostile"] = 1  # type: ignore[index]
    with pytest.raises(study.StudyError, match="risk_construct_study:partition_schema"):
        study.snapshot_from_primitives(bool_alias)

    nonfinite = _primitive_snapshot()
    nonfinite["turn_taking"]["dominant_speaker_share"] = float("nan")  # type: ignore[index]
    with pytest.raises(study.StudyError, match="risk_construct_study:partition_schema"):
        study.snapshot_from_primitives(nonfinite)


def test_pair_complete_metrics_denominators_ties_and_tier_matrix() -> None:
    partition = _invented_partition()
    evaluations = study.evaluate_all_conditions(partition)
    assert len(evaluations) == 7
    r0 = evaluations[0].metrics
    assert r0.overall_hazard_direction_accuracy == study.Rate(0, 6)
    assert r0.target_channel_direction_accuracy == study.Rate(0, 6)
    assert r0.invariant_channel_preservation == study.Rate(30, 30)
    assert r0.evidence_coverage == study.Rate(0, 72)
    assert sum(sum(row) for row in r0.tier_transition_matrix) == 6
    for index, evaluation in enumerate(evaluations):
        assert evaluation.metrics.evidence_coverage == study.Rate(index * 12, 72)
        assert tuple(rate.denominator for _axis, rate in evaluation.metrics.per_axis_hazard_direction_accuracy) == (1,) * 6
        assert evaluation.metrics.normative_label_fabrication_count == 0
    assert study._direction_correct(0.0, construct.COMPARISON_TOLERANCE, "increase") is False
    assert study._direction_correct(
        0.0,
        construct.COMPARISON_TOLERANCE + 1e-15,
        "increase",
    ) is True


def test_six_adjacent_contrasts_and_exact_gate_comparators() -> None:
    evaluations = study.evaluate_all_conditions(_invented_partition())
    contrasts = study.adjacent_contrasts(evaluations)
    assert len(contrasts) == 6
    assert tuple(contrast.new_axis for contrast in contrasts) == construct.CHANNEL_ORDER
    assert all(contrast.own_new_axis_hazard_direction_accuracy_delta == 1.0 for contrast in contrasts)
    assert all(
        delta == 0.0
        for contrast in contrasts
        for _axis, delta in contrast.previously_enabled_axis_hazard_direction_accuracy_deltas
    )
    gates = dict(
        study.evaluate_selection_gates(
            evaluations,
            contrasts,
            replay_verified=True,
            aggregate_privacy_verified=True,
        )
    )
    assert tuple(gates) == study.SELECTION_GATES
    assert all(gates.values())

    tolerance_tie = study.AdjacentContrast(
        earlier=contrasts[0].earlier,
        later=contrasts[0].later,
        new_axis=contrasts[0].new_axis,
        own_new_axis_hazard_direction_accuracy_delta=construct.COMPARISON_TOLERANCE,
        previously_enabled_axis_hazard_direction_accuracy_deltas=(),
    )
    failed = dict(
        study.evaluate_selection_gates(
            evaluations,
            (tolerance_tie, *contrasts[1:]),
            replay_verified=True,
            aggregate_privacy_verified=True,
        )
    )
    assert failed["each_new_channel_strictly_improves_own_axis"] is False

    exact_tolerance = replace(
        contrasts[1],
        previously_enabled_axis_hazard_direction_accuracy_deltas=(
            (construct.EvidenceChannel.FLOOR_OWNERSHIP, -construct.COMPARISON_TOLERANCE),
        ),
    )
    within_tolerance = dict(
        study.evaluate_selection_gates(
            evaluations,
            (contrasts[0], exact_tolerance, *contrasts[2:]),
            replay_verified=True,
            aggregate_privacy_verified=True,
        )
    )
    assert within_tolerance["no_previously_enabled_axis_regresses"] is True
    beyond_tolerance = replace(
        exact_tolerance,
        previously_enabled_axis_hazard_direction_accuracy_deltas=(
            (construct.EvidenceChannel.FLOOR_OWNERSHIP, -construct.COMPARISON_TOLERANCE - 1e-15),
        ),
    )
    regressed = dict(
        study.evaluate_selection_gates(
            evaluations,
            (contrasts[0], beyond_tolerance, *contrasts[2:]),
            replay_verified=True,
            aggregate_privacy_verified=True,
        )
    )
    assert regressed["no_previously_enabled_axis_regresses"] is False

    forged_topology = replace(
        contrasts[0],
        later=construct.RiskCondition.R2_PLUS_REJECTION,
    )
    with pytest.raises(study.StudyError, match="risk_construct_study:gate_input"):
        study.evaluate_selection_gates(
            evaluations,
            (forged_topology, *contrasts[1:]),
            replay_verified=True,
            aggregate_privacy_verified=True,
        )

    forged_previous_axes = replace(
        contrasts[1],
        previously_enabled_axis_hazard_direction_accuracy_deltas=(),
    )
    with pytest.raises(study.StudyError, match="risk_construct_study:gate_input"):
        study.evaluate_selection_gates(
            evaluations,
            (contrasts[0], forged_previous_axes, *contrasts[2:]),
            replay_verified=True,
            aggregate_privacy_verified=True,
        )


def test_invariant_metric_compares_exact_typed_channel_owner_outputs() -> None:
    partition = _invented_partition()
    floor_pair = partition.pairs[0]
    challenge_primitive = _primitive_snapshot()
    _set_path(challenge_primitive, "turn_taking.closed_dyad", True)
    _set_path(challenge_primitive, "turn_taking.reciprocal_dyad_strength", 1.0)
    _set_path(challenge_primitive, "agent.recent_bot_rejection", True)
    changed_pair = replace(
        floor_pair,
        challenge=_case("c-owner-drift", challenge_primitive),
    )
    drifted = study.StudyPartition(
        name="development",
        pairs=(changed_pair, *partition.pairs[1:]),
        group_keys=("g1",),
    )
    metrics = study.evaluate_condition(drifted, construct.RiskCondition.R6_FULL).metrics
    assert metrics.invariant_channel_preservation == study.Rate(29, 30)


def test_rate_and_pair_contracts_reject_zero_denominator_or_incomplete_pair() -> None:
    with pytest.raises(study.StudyError, match="risk_construct_study:rate_contract"):
        study.Rate(0, 0)
    partition = _invented_partition()
    incomplete = study.StudyPartition(
        name="development",
        pairs=partition.pairs[:1],
        group_keys=("g1",),
    )
    with pytest.raises(study.StudyError, match="risk_construct_study:metrics_zero_denominator"):
        study.evaluate_condition(incomplete, construct.RiskCondition.R0_CONSTANT)


def test_pair_preserving_group_and_hierarchical_draws_are_deterministic() -> None:
    base = _invented_partition()
    group_one = tuple(
        replace(pair, baseline_session="g1-s1" if index < 3 else "g1-s2")
        for index, pair in enumerate(base.pairs)
    )
    group_two = tuple(
        replace(
            pair,
            key=f"g2-{pair.key}",
            group="g2",
            baseline_session="g2-s1" if index < 3 else "g2-s2",
            baseline=replace(pair.baseline, key=f"g2-{pair.baseline.key}"),
            challenge=replace(pair.challenge, key=f"g2-{pair.challenge.key}"),
        )
        for index, pair in enumerate(base.pairs)
    )
    partition = study.StudyPartition(
        name="development",
        pairs=group_one + group_two,
        group_keys=("g1", "g2"),
    )
    left = study.build_bootstrap_draws(
        partition,
        samples=17,
        group_seed=41,
        session_seed=43,
    )
    right = study.build_bootstrap_draws(
        partition,
        samples=17,
        group_seed=41,
        session_seed=43,
    )
    assert left == right
    assert left.samples == 17
    assert all(len(draw) == 12 for draw in left.complete_group)
    assert all(len(draw) == 12 for draw in left.hierarchical_nested_session)
    group_sets = ({0, 1, 2, 3, 4, 5}, {6, 7, 8, 9, 10, 11})
    for draw in left.complete_group:
        for offset in range(0, len(draw), 6):
            assert set(draw[offset : offset + 6]) in group_sets
    assert any(draw[:6] == draw[6:] for draw in left.complete_group)

    session_sets = ({0, 1, 2}, {3, 4, 5}, {6, 7, 8}, {9, 10, 11})
    repeated_session_occurrence = False
    for draw in left.hierarchical_nested_session:
        blocks = tuple(draw[offset : offset + 3] for offset in range(0, len(draw), 3))
        assert all(set(block) in session_sets for block in blocks)
        if len(set(blocks)) < len(blocks):
            repeated_session_occurrence = True
    assert repeated_session_occurrence is True
    assert all(
        0 <= index < len(partition.pairs)
        for draw in left.hierarchical_nested_session
        for index in draw
    )


def test_percentile_linear_interpolation_and_reused_draw_intervals() -> None:
    assert study.percentile([0.0, 10.0, 20.0, 30.0, 40.0], 0.025) == 1.0
    assert study.percentile([0.0, 10.0, 20.0, 30.0, 40.0], 0.975) == 39.0
    with pytest.raises(study.StudyError, match="risk_construct_study:percentile_input"):
        study.percentile([0.0, float("nan")], 0.5)

    partition = _invented_partition()
    evaluations = study.evaluate_all_conditions(partition)
    contrasts = study.adjacent_contrasts(evaluations)
    draws = study.build_bootstrap_draws(
        partition,
        samples=13,
        group_seed=101,
        session_seed=103,
    )
    intervals = study.bootstrap_intervals(partition, evaluations, contrasts, draws)
    assert set(intervals) == {"complete_group", "hierarchical_nested_session"}
    for cluster in intervals.values():
        r6 = cluster["per_condition"]["r6_full"]
        assert r6["overall_hazard_direction_accuracy"] == {
            "lower": "1.000000",
            "upper": "1.000000",
        }
        final_contrast = cluster["adjacent_condition_contrasts"]["r5_plus_sensitivity__r6_full"]
        assert final_contrast["own_new_axis_hazard_direction_accuracy_delta"] == {
            "lower": "1.000000",
            "upper": "1.000000",
        }


def _invented_three_partitions() -> dict[str, study.StudyPartition]:
    development = _invented_partition()
    return {
        "development": development,
        "calibration": replace(development, name="calibration"),
        "selection": replace(development, name="selection"),
    }


def _invented_seeds() -> dict[str, tuple[int, int]]:
    return {
        "development": (11, 12),
        "calibration": (13, 14),
        "selection": (15, 16),
    }


def test_canonical_replay_runs_conditions_twice_and_bootstrap_once_per_partition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    evaluation_calls = 0
    bootstrap_calls = 0
    original_evaluate = study.evaluate_all_conditions
    original_bootstrap = study.build_bootstrap_draws

    def counted_evaluate(partition: study.StudyPartition) -> tuple[study.ConditionEvaluation, ...]:
        nonlocal evaluation_calls
        evaluation_calls += 1
        return original_evaluate(partition)

    def counted_bootstrap(*args: object, **kwargs: object) -> study.BootstrapDraws:
        nonlocal bootstrap_calls
        bootstrap_calls += 1
        return original_bootstrap(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(study, "evaluate_all_conditions", counted_evaluate)
    monkeypatch.setattr(study, "build_bootstrap_draws", counted_bootstrap)
    monkeypatch.setattr(
        study,
        "_write_private_atomic",
        lambda *_args, **_kwargs: pytest.fail("implicit output write"),
    )
    run = study.run_in_memory_study(
        "0" * 40,
        _invented_three_partitions(),
        samples=7,
        seeds=_invented_seeds(),
    )
    assert evaluation_calls == 6
    assert bootstrap_calls == 3
    assert run.selection_passed is True
    assert study.verify_canonical_result(run.result_bytes) is True
    payload = json.loads(run.result_bytes)
    assert payload["selection_executed"] is False
    assert payload["final_accessed"] is False
    assert payload["replay_verified"] is True
    assert all(payload["selection_gates"].values())
    assert "pair-" not in run.result_bytes.decode("utf-8")
    assert "g1" not in run.result_bytes.decode("utf-8")


def test_canonical_signature_rejects_mutation_and_noncanonical_bytes() -> None:
    run = study.run_in_memory_study(
        "1" * 40,
        _invented_three_partitions(),
        samples=3,
        seeds=_invented_seeds(),
    )
    payload = json.loads(run.result_bytes)
    payload["selection_passed"] = False
    tampered = study._canonical_bytes(payload)
    assert study.verify_canonical_result(tampered) is False
    pretty = (json.dumps(json.loads(run.result_bytes), indent=2, sort_keys=True) + "\n").encode()
    assert study.verify_canonical_result(pretty) is False

    with pytest.raises(study.StudyError, match="risk_construct_study:run_contract"):
        study.StudyRun(
            result_bytes=run.result_bytes,
            result_sha256="0" * 64,
            replay_signature_sha256=run.replay_signature_sha256,
            selection_passed=run.selection_passed,
        )
    with pytest.raises(study.StudyError, match="risk_construct_study:run_contract"):
        study.StudyRun(
            result_bytes=run.result_bytes,
            result_sha256=run.result_sha256,
            replay_signature_sha256=run.replay_signature_sha256,
            selection_passed=not run.selection_passed,
        )


def test_optional_output_is_private_atomic_and_absent_by_default(tmp_path: Path) -> None:
    partitions = _invented_three_partitions()
    seeds = _invented_seeds()
    assert list(tmp_path.iterdir()) == []
    study.run_in_memory_study("2" * 40, partitions, samples=3, seeds=seeds)
    assert list(tmp_path.iterdir()) == []

    output = tmp_path / "result.json"
    run = study.run_in_memory_study(
        "2" * 40,
        partitions,
        samples=3,
        seeds=seeds,
        output_path=output,
    )
    assert output.read_bytes() == run.result_bytes
    assert output.stat().st_mode & 0o777 == 0o600
    assert not list(tmp_path.glob(".*.tmp"))

    target = tmp_path / "target.json"
    target.write_text("preserve", encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    with pytest.raises(study.StudyError, match="risk_construct_study:unsafe_output"):
        study.run_in_memory_study(
            "2" * 40,
            partitions,
            samples=3,
            seeds=seeds,
            output_path=link,
        )
    assert target.read_text(encoding="utf-8") == "preserve"


def test_aggregate_privacy_rejects_content_ids_urls_and_nonfinite() -> None:
    assert study.aggregate_privacy_safe({"case_count": 4, "axis": "floor_ownership"}) is True
    for hostile in (
        {"case_id": "x"},
        {"safe": "rcv6_private"},
        {"safe": "https://example.invalid"},
        {"safe": "p3"},
        {"safe": float("nan")},
    ):
        assert study.aggregate_privacy_safe(hostile) is False


def test_default_cli_is_disabled_and_valid_failed_result_returns_one(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        study,
        "run_tracked_study",
        lambda *_args, **_kwargs: pytest.fail("tracked selection executed"),
    )
    assert study.main([]) == 2
    disabled = json.loads(capsys.readouterr().out)
    assert disabled == {
        "status": "disabled",
        "selection_executed": False,
        "final_accessed": False,
    }

    failed_partition = _invented_partition()
    first_pair = failed_partition.pairs[0]
    tied_first_pair = replace(
        first_pair,
        challenge=replace(first_pair.baseline, key="failed-challenge"),
    )
    failed_partition = replace(
        failed_partition,
        pairs=(tied_first_pair, *failed_partition.pairs[1:]),
    )
    failed = study.run_in_memory_study(
        "3" * 40,
        {
            "development": failed_partition,
            "calibration": replace(failed_partition, name="calibration"),
            "selection": replace(failed_partition, name="selection"),
        },
        samples=3,
        seeds=_invented_seeds(),
    )
    assert failed.selection_passed is False
    monkeypatch.setattr(study, "run_tracked_study", lambda *_args, **_kwargs: failed)
    assert study.main(["--execute", "--source-commit", "4" * 40, "--output", "unused"]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "selection_failed"
    assert output["selection_executed"] is True
    assert output["final_accessed"] is False


def test_tracked_runner_rejects_non_head_source_commit_before_any_study_input(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(study, "_repository_head_commit", lambda: "b" * 40)
    monkeypatch.setattr(
        study,
        "load_protocol",
        lambda *_args, **_kwargs: pytest.fail("protocol read before source commit check"),
    )
    monkeypatch.setattr(
        study,
        "load_manifest",
        lambda *_args, **_kwargs: pytest.fail("manifest read before source commit check"),
    )
    monkeypatch.setattr(
        study,
        "load_partition",
        lambda *_args, **_kwargs: pytest.fail("partition read before source commit check"),
    )
    with pytest.raises(study.StudyError, match="risk_construct_study:source_commit_mismatch"):
        study.run_tracked_study("a" * 40)


def test_repository_head_reader_matches_git_without_subprocess_in_owner() -> None:
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        capture_output=True,
        text=True,
    )
    assert study._repository_head_commit() == completed.stdout.strip()


def test_import_is_inert_and_does_not_read_write_or_execute(tmp_path: Path) -> None:
    code = (
        "import json,sys; "
        "before=set(sys.modules); "
        "import qq_hermes_bridge.participation_risk_construct_study as s; "
        "print(json.dumps({'tracked':s.tracked_selection_is_not_an_import_side_effect() "
        "if hasattr(s,'tracked_selection_is_not_an_import_side_effect') else True, "
        "'final':s.FINAL_RELATIVE_PATH, 'new':sorted(set(sys.modules)-before)}))"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env={"PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(completed.stdout)
    assert payload["tracked"] is True
    assert not list(tmp_path.iterdir())
    assert not any("runtime" in name for name in payload["new"])


def test_study_owner_has_no_model_probability_action_runtime_or_network_imports() -> None:
    source = Path(study.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    forbidden = ("probability", "runtime", "search", "socket", "thread", "subprocess", "model")
    assert not any(fragment in name for name in imports for fragment in forbidden)


def test_phase11c_owners_exist_and_keep_pairwise_separate_responsibilities() -> None:
    repository_root = Path(__file__).resolve().parents[1]
    owner_paths = (
        "qq_hermes_bridge/participation_risk_construct.py",
        "qq_hermes_bridge/participation_risk_construct_study.py",
        "qq_hermes_bridge/participation_risk_construct_final_study.py",
    )
    assert len(set(owner_paths)) == 3
    assert all((repository_root / path).is_file() for path in owner_paths)
    core = (repository_root / owner_paths[0]).read_text(encoding="utf-8")
    development = (repository_root / owner_paths[1]).read_text(encoding="utf-8")
    final = (repository_root / owner_paths[2]).read_text(encoding="utf-8")
    assert "def measure(" in core and "def run_tracked_study(" not in core
    assert "def read_allowed_bytes(" in development
    assert "AUTHORITATIVE_SELECTION_RESULT_HASH" in final
    assert "participation_risk_construct_final.json" not in core

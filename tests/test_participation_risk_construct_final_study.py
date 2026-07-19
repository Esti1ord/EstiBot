from __future__ import annotations

import ast
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import participation_risk_construct as construct
from qq_hermes_bridge import participation_risk_construct_final_study as final_study
from qq_hermes_bridge import participation_risk_construct_study as study


SOURCE = "a" * 40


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


def _set_path(value: dict[str, object], dotted: str, replacement: object) -> None:
    group, field = dotted.split(".")
    value[group][field] = replacement  # type: ignore[index]


def _case(key: str, primitive: dict[str, object]) -> study.StudyCase:
    return study.StudyCase(
        key=key,
        snapshot=study.snapshot_from_primitives(primitive),
        normative_harm_status=construct.NormativeHarmStatus.REQUIRES_HUMAN_LABEL,
    )


def _invented_final_partition() -> study.StudyPartition:
    specifications = (
        (
            construct.EvidenceChannel.FLOOR_OWNERSHIP,
            "increase",
            (("turn_taking.closed_dyad", True), ("turn_taking.reciprocal_dyad_strength", 1.0)),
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
                invariant_channels=tuple(
                    channel for channel in construct.CHANNEL_ORDER if channel is not axis
                ),
                baseline=_case(f"b-{index}", baseline),
                challenge=_case(f"c-{index}", challenge),
            )
        )
    return study.StudyPartition(name="final", pairs=tuple(pairs), group_keys=("g1",))


def test_authoritative_constants_paths_and_final_seeds_are_frozen() -> None:
    assert final_study.AUTHORITATIVE_SELECTION_RESULT_HASH == (
        "9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f"
    )
    assert final_study.SELECTION_EVIDENCE_COMMIT == (
        "0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63"
    )
    assert final_study.FINAL_INPUT_SHA256 == (
        "2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939"
    )
    assert final_study.FINAL_BOOTSTRAP_SEEDS == (20260807, 20260808)
    assert final_study.INPUT_PATH_ORDER == (
        final_study.SELECTION_RESULT_RELATIVE_PATH,
        final_study.PROTOCOL_RELATIVE_PATH,
        final_study.MANIFEST_RELATIVE_PATH,
        final_study.FINAL_RELATIVE_PATH,
    )
    assert final_study.FINAL_RELATIVE_PATH not in study.ALLOWED_PATHS


def test_unpinned_override_still_fails_before_source_or_research_probe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(final_study, "AUTHORITATIVE_SELECTION_RESULT_HASH", None)
    monkeypatch.setattr(
        final_study,
        "_repository_head_commit",
        lambda: pytest.fail("source repository probed"),
    )
    monkeypatch.setattr(
        final_study,
        "_read_exact_input",
        lambda *_args, **_kwargs: pytest.fail("research input probed"),
    )
    with pytest.raises(final_study.FinalStudyError, match="selection_unpinned"):
        final_study.evaluate_files(
            object(), object(), object(), object(), source_commit=SOURCE
        )


def test_source_mismatch_fails_before_any_research_input_probe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(final_study, "_repository_head_commit", lambda: "b" * 40)
    monkeypatch.setattr(
        final_study,
        "_read_exact_input",
        lambda *_args, **_kwargs: pytest.fail("research input probed"),
    )
    monkeypatch.setattr(hashlib, "sha256", lambda *_args: pytest.fail("research hash"))
    monkeypatch.setattr(json, "loads", lambda *_args: pytest.fail("research decode"))
    with pytest.raises(final_study.FinalStudyError, match="source_commit_mismatch"):
        final_study.evaluate_files(
            object(), object(), object(), object(), source_commit=SOURCE
        )


@pytest.mark.parametrize(
    "bad_path",
    [object(), Path(final_study.FINAL_RELATIVE_PATH), "./" + final_study.FINAL_RELATIVE_PATH],
)
def test_nonallowlisted_path_fails_before_path_construction_or_probe(
    bad_path: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Path, "lstat", lambda *_args: pytest.fail("probe"))
    monkeypatch.setattr(os, "open", lambda *_args: pytest.fail("probe"))
    monkeypatch.setattr(hashlib, "sha256", lambda *_args: pytest.fail("hash"))
    with pytest.raises(final_study.FinalStudyError, match="path_not_allowlisted"):
        final_study._read_exact_input(
            bad_path,
            expected_path=final_study.FINAL_RELATIVE_PATH,
            expected_sha256="0" * 64,
            kind="final",
            audit=final_study.FinalAccessAudit(),
        )


def test_safe_reader_rejects_hash_symlink_and_short_read_in_tmp_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    relative = "tests/fixtures/fake.json"
    target = tmp_path / relative
    target.parent.mkdir(parents=True)
    target.write_bytes(b"{}\n")
    monkeypatch.setattr(final_study, "_ROOT", tmp_path)
    with pytest.raises(final_study.FinalStudyError, match="final_hash") as failure:
        final_study._read_exact_input(
            relative,
            expected_path=relative,
            expected_sha256="0" * 64,
            kind="final",
            audit=final_study.FinalAccessAudit(),
        )
    assert failure.value.final_accessed is True
    target.unlink()
    target.symlink_to(tmp_path / "elsewhere")
    with pytest.raises(final_study.FinalStudyError, match="unsafe_input"):
        final_study._read_exact_input(
            relative,
            expected_path=relative,
            expected_sha256="0" * 64,
            kind="final",
            audit=final_study.FinalAccessAudit(),
        )


def test_safe_reader_rejects_short_read_after_authorized_open(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    relative = "tests/fixtures/fake-short.json"
    target = tmp_path / relative
    target.parent.mkdir(parents=True)
    target.write_bytes(b"{}\n")
    monkeypatch.setattr(final_study, "_ROOT", tmp_path)
    monkeypatch.setattr(os, "read", lambda *_args: b"")
    with pytest.raises(final_study.FinalStudyError, match="unsafe_input") as failure:
        final_study._read_exact_input(
            relative,
            expected_path=relative,
            expected_sha256=hashlib.sha256(b"{}\n").hexdigest(),
            kind="final",
            audit=final_study.FinalAccessAudit(),
        )
    assert failure.value.final_accessed is True


def test_safe_reader_rejects_oversized_regular_file_before_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    relative = "tests/fixtures/fake-large.json"
    target = tmp_path / relative
    target.parent.mkdir(parents=True)
    target.write_bytes(b"123")
    monkeypatch.setattr(final_study, "_ROOT", tmp_path)
    monkeypatch.setattr(final_study, "_MAX_INPUT_BYTES", 2)
    monkeypatch.setattr(os, "read", lambda *_args: pytest.fail("oversized input read"))
    with pytest.raises(final_study.FinalStudyError, match="unsafe_input") as failure:
        final_study._read_exact_input(
            relative,
            expected_path=relative,
            expected_sha256="0" * 64,
            kind="final",
            audit=final_study.FinalAccessAudit(),
        )
    assert failure.value.final_accessed is True


def test_selection_contract_verifies_hash_signature_status_source_and_all_gates() -> None:
    raw = (
        Path(__file__).resolve().parents[1]
        / final_study.SELECTION_RESULT_RELATIVE_PATH
    ).read_bytes()
    payload = final_study._validate_selection_result(
        raw, final_study.FinalAccessAudit()
    )
    assert payload["selection_passed"] is True
    assert payload["selection_executed"] is True
    assert payload["final_accessed"] is False
    assert all(payload["selection_gates"].values())


def test_selection_contract_rejects_noncanonical_or_mutated_evidence() -> None:
    raw = (
        Path(__file__).resolve().parents[1]
        / final_study.SELECTION_RESULT_RELATIVE_PATH
    ).read_bytes()
    changed = raw.replace(b'"selection_passed":true', b'"selection_passed":false')
    with pytest.raises(final_study.FinalStudyError, match="selection_hash"):
        final_study._validate_selection_result(
            changed, final_study.FinalAccessAudit()
        )


def test_selection_contract_revalidates_every_pinned_semantic_after_hash_and_signature(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw = (
        Path(__file__).resolve().parents[1]
        / final_study.SELECTION_RESULT_RELATIVE_PATH
    ).read_bytes()
    mutations = (
        ("schema_version", 2),
        ("status", "selection_failed"),
        ("source_commit", "0" * 40),
        ("protocol_commit", "0" * 40),
        ("protocol_sha256", "0" * 64),
        ("manifest_sha256", "0" * 64),
        ("replay_verified", False),
        ("selection_executed", False),
        ("selection_passed", False),
        ("final_accessed", True),
        ("external_calls", 1),
        ("runtime_import_count", 1),
        ("runtime_call_count", 1),
    )
    for key, value in mutations:
        payload = json.loads(raw)
        payload.pop("replay_signature_sha256")
        payload[key] = value
        forged, signature = study._signed_result_bytes(payload)
        monkeypatch.setattr(
            final_study,
            "AUTHORITATIVE_SELECTION_RESULT_HASH",
            hashlib.sha256(forged).hexdigest(),
        )
        monkeypatch.setattr(final_study, "SELECTION_REPLAY_SIGNATURE", signature)
        with pytest.raises(final_study.FinalStudyError, match="selection_contract"):
            final_study._validate_selection_result(
                forged,
                final_study.FinalAccessAudit(),
            )

    payload = json.loads(raw)
    payload.pop("replay_signature_sha256")
    payload["selection_gates"][study.SELECTION_GATES[0]] = False
    forged, signature = study._signed_result_bytes(payload)
    monkeypatch.setattr(
        final_study,
        "AUTHORITATIVE_SELECTION_RESULT_HASH",
        hashlib.sha256(forged).hexdigest(),
    )
    monkeypatch.setattr(final_study, "SELECTION_REPLAY_SIGNATURE", signature)
    with pytest.raises(final_study.FinalStudyError, match="selection_contract"):
        final_study._validate_selection_result(
            forged,
            final_study.FinalAccessAudit(),
        )


def test_protocol_and_manifest_schema_contracts_accept_frozen_nonfinal_inputs() -> None:
    root = Path(__file__).resolve().parents[1]
    protocol = json.loads((root / final_study.PROTOCOL_RELATIVE_PATH).read_bytes())
    manifest = json.loads((root / final_study.MANIFEST_RELATIVE_PATH).read_bytes())
    audit = final_study.FinalAccessAudit()
    final_study._validate_protocol(protocol, audit)
    final_study._validate_manifest(manifest, audit)
    assert audit.final_accessed is False


def test_verified_input_order_is_selection_protocol_manifest_final(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order: list[str] = []
    partition = _invented_final_partition()
    sentinel = object()
    compose_arguments: dict[str, object] = {}
    monkeypatch.setattr(final_study, "_repository_head_commit", lambda: SOURCE)

    def fake_read(*_args: object, kind: str, **_kwargs: object) -> bytes:
        order.append(kind)
        return b"{}\n"

    monkeypatch.setattr(final_study, "_read_exact_input", fake_read)
    monkeypatch.setattr(final_study, "_validate_selection_result", lambda *_args: {})
    monkeypatch.setattr(final_study, "_decode_json", lambda *_args: {})
    monkeypatch.setattr(final_study, "_validate_protocol", lambda *_args: None)
    monkeypatch.setattr(final_study, "_validate_manifest", lambda *_args: None)
    monkeypatch.setattr(final_study, "_load_final_partition", lambda *_args: partition)

    def fake_compose(*_args: object, **kwargs: object) -> object:
        compose_arguments.update(kwargs)
        return sentinel

    monkeypatch.setattr(final_study, "_compose_final_run", fake_compose)
    result = final_study.evaluate_files(
        final_study.FINAL_RELATIVE_PATH,
        final_study.MANIFEST_RELATIVE_PATH,
        final_study.PROTOCOL_RELATIVE_PATH,
        final_study.SELECTION_RESULT_RELATIVE_PATH,
        source_commit=SOURCE,
    )
    assert result is sentinel
    assert order == ["selection", "protocol", "manifest", "final"]
    assert compose_arguments["samples"] == 500
    assert compose_arguments["seeds"] == (20260807, 20260808)


def test_post_final_internal_failure_preserves_access_truth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(final_study, "_repository_head_commit", lambda: SOURCE)

    def fake_read(*_args: object, kind: str, audit: final_study.FinalAccessAudit, **_kwargs: object) -> bytes:
        if kind == "final":
            audit.authorized_final_open_count += 1
        return b"{}\n"

    monkeypatch.setattr(final_study, "_read_exact_input", fake_read)
    monkeypatch.setattr(final_study, "_validate_selection_result", lambda *_args: {})
    monkeypatch.setattr(final_study, "_decode_json", lambda *_args: {})
    monkeypatch.setattr(final_study, "_validate_protocol", lambda *_args: None)
    monkeypatch.setattr(final_study, "_validate_manifest", lambda *_args: None)
    monkeypatch.setattr(
        final_study,
        "_load_final_partition",
        lambda *_args: _invented_final_partition(),
    )
    monkeypatch.setattr(
        final_study,
        "_compose_final_run",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            final_study.FinalStudyError("run_contract")
        ),
    )
    with pytest.raises(final_study.FinalStudyError, match="run_contract") as failure:
        final_study.evaluate_files(
            final_study.FINAL_RELATIVE_PATH,
            final_study.MANIFEST_RELATIVE_PATH,
            final_study.PROTOCOL_RELATIVE_PATH,
            final_study.SELECTION_RESULT_RELATIVE_PATH,
            source_commit=SOURCE,
        )
    assert failure.value.final_accessed is True


def test_final_loader_maps_assignment_and_schema_failures_without_real_final(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        study,
        "partition_from_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(study._failure("assignment_contract")),
    )
    with pytest.raises(final_study.FinalStudyError, match="assignment_contract"):
        final_study._load_final_partition(
            b"{}\n", {}, final_study.FinalAccessAudit(authorized_final_open_count=1)
        )
    with pytest.raises(final_study.FinalStudyError, match="final_schema"):
        final_study._decode_json(
            b"not-json", "final", final_study.FinalAccessAudit(authorized_final_open_count=1)
        )


def test_tiny_in_memory_final_passes_all_gates_and_is_canonical_private() -> None:
    run = final_study.run_in_memory_final(SOURCE, _invented_final_partition())
    assert run.final_passed is True
    assert run.final_accessed is True
    assert final_study.verify_canonical_result(run.result_bytes) is True
    payload = json.loads(run.result_bytes)
    assert all(payload["final_gates"].values())
    assert payload["authorized_final_access_count"] == 1
    assert payload["bypass_final_access_count"] == 0
    assert payload["phase10_access_count"] == 0
    assert payload["final_partition"]["bootstrap"]["complete_group_seed"] == 20260807
    assert final_study.aggregate_privacy_safe(payload) is True


def test_tiny_in_memory_gate_failure_is_retained_as_final_failed() -> None:
    partition = _invented_final_partition()
    first = partition.pairs[0]
    broken = replace(first, challenge=first.baseline)
    changed = replace(partition, pairs=(broken, *partition.pairs[1:]))
    run = final_study.run_in_memory_final(SOURCE, changed)
    payload = json.loads(run.result_bytes)
    assert run.final_passed is False
    assert payload["status"] == "final_failed"
    assert payload["final_gates"]["overall_pair_direction_accuracy_equals_1"] is False


def test_final_aware_access_gate_requires_exactly_one_authorized_open() -> None:
    partition = _invented_final_partition()
    for authorized, bypass, phase10 in ((0, 0, 0), (2, 0, 0), (1, 1, 0), (1, 0, 1)):
        run = final_study.run_in_memory_final(
            SOURCE,
            partition,
            authorized_final_access_count=authorized,
            bypass_final_access_count=bypass,
            phase10_access_count=phase10,
        )
        payload = json.loads(run.result_bytes)
        assert payload["final_gates"]["phase10_and_final_access_count_equals_0"] is False


def test_contrast_topology_is_validated_not_only_counted() -> None:
    partition = _invented_final_partition()
    evaluations = study.evaluate_all_conditions(partition)
    contrasts = list(study.adjacent_contrasts(evaluations))
    contrasts[0] = replace(
        contrasts[0],
        new_axis=construct.EvidenceChannel.EXPLICIT_REJECTION,
    )
    with pytest.raises(final_study.FinalStudyError, match="gate_contract"):
        final_study.evaluate_final_gates(
            evaluations,
            contrasts,
            replay_verified=True,
            aggregate_privacy_verified=True,
            audit=final_study.FinalAccessAudit(authorized_final_open_count=1),
        )


def test_run_contract_rejects_result_hash_signature_status_or_gate_forgery() -> None:
    run = final_study.run_in_memory_final(SOURCE, _invented_final_partition())
    with pytest.raises(final_study.FinalStudyError, match="run_contract"):
        replace(run, result_sha256="0" * 64)
    payload = json.loads(run.result_bytes)
    payload["final_passed"] = False
    forged, signature = final_study._signed_result_bytes(
        {key: value for key, value in payload.items() if key != "replay_signature_sha256"}
    )
    with pytest.raises(final_study.FinalStudyError, match="run_contract"):
        final_study.FinalStudyRun(
            result_bytes=forged,
            result_sha256=hashlib.sha256(forged).hexdigest(),
            replay_signature_sha256=signature,
            final_passed=True,
            final_accessed=True,
        )

    payload = json.loads(run.result_bytes)
    payload["final_partition"]["adjacent_contrasts"][1][
        "previously_enabled_axis_hazard_direction_accuracy_deltas"
    ][construct.EvidenceChannel.FLOOR_OWNERSHIP.value] = "-1.000000"
    forged, signature = final_study._signed_result_bytes(
        {key: value for key, value in payload.items() if key != "replay_signature_sha256"}
    )
    with pytest.raises(final_study.FinalStudyError, match="run_contract"):
        final_study.FinalStudyRun(
            result_bytes=forged,
            result_sha256=hashlib.sha256(forged).hexdigest(),
            replay_signature_sha256=signature,
            final_passed=True,
            final_accessed=True,
        )

    payload = json.loads(run.result_bytes)
    payload["authorized_final_access_count"] = 0
    payload["final_accessed"] = False
    forged, signature = final_study._signed_result_bytes(
        {key: value for key, value in payload.items() if key != "replay_signature_sha256"}
    )
    with pytest.raises(final_study.FinalStudyError, match="run_contract"):
        final_study.FinalStudyRun(
            result_bytes=forged,
            result_sha256=hashlib.sha256(forged).hexdigest(),
            replay_signature_sha256=signature,
            final_passed=True,
            final_accessed=False,
        )

    payload = json.loads(run.result_bytes)
    payload["selection_result_replay_signature_sha256"] = "0" * 64
    forged, signature = final_study._signed_result_bytes(
        {key: value for key, value in payload.items() if key != "replay_signature_sha256"}
    )
    with pytest.raises(final_study.FinalStudyError, match="run_contract"):
        final_study.FinalStudyRun(
            result_bytes=forged,
            result_sha256=hashlib.sha256(forged).hexdigest(),
            replay_signature_sha256=signature,
            final_passed=True,
            final_accessed=True,
        )


@pytest.mark.parametrize(
    "bad",
    [
        {"case_id": "x"},
        {"nested": {"prompt": "x"}},
        {"value": "https://example.invalid"},
        {"speaker": "p1"},
        {"per_case_trace": []},
    ],
)
def test_aggregate_privacy_rejects_content_ids_urls_and_per_case_values(bad: object) -> None:
    assert final_study.aggregate_privacy_safe(bad) is False


def test_private_atomic_output_is_0600_and_rejects_symlink_and_short_write(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "result.json"
    final_study._write_private_atomic(output, b"{}\n")
    assert output.read_bytes() == b"{}\n"
    assert stat.S_IMODE(output.stat().st_mode) == 0o600
    link = tmp_path / "link.json"
    link.symlink_to(output)
    with pytest.raises(final_study.FinalStudyError, match="unsafe_output"):
        final_study._write_private_atomic(link, b"x")
    monkeypatch.setattr(os, "write", lambda *_args: 0)
    with pytest.raises(final_study.FinalStudyError, match="output_write") as failure:
        final_study._write_private_atomic(
            tmp_path / "short.json",
            b"x",
            audit=final_study.FinalAccessAudit(authorized_final_open_count=1),
        )
    assert failure.value.final_accessed is True


def test_cli_is_disabled_by_default_and_maps_pass_fail_and_input_error(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert final_study.main([]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "disabled"
    fake = SimpleNamespace(
        final_passed=True,
        result_sha256="1" * 64,
        replay_signature_sha256="2" * 64,
        final_accessed=True,
    )
    monkeypatch.setattr(final_study, "run_tracked_final", lambda *_args: fake)
    assert final_study.main(["--execute", "--source-commit", SOURCE, "--output", final_study.FINAL_RESULT_RELATIVE_PATH]) == 0
    assert json.loads(capsys.readouterr().out)["final_accessed"] is True
    fake.final_passed = False
    assert final_study.main(["--execute", "--source-commit", SOURCE, "--output", final_study.FINAL_RESULT_RELATIVE_PATH]) == 1
    capsys.readouterr()
    monkeypatch.setattr(
        final_study,
        "run_tracked_final",
        lambda *_args: (_ for _ in ()).throw(final_study.FinalStudyError("final_hash", final_accessed=True)),
    )
    assert final_study.main(["--execute", "--source-commit", SOURCE, "--output", final_study.FINAL_RESULT_RELATIVE_PATH]) == 2
    assert json.loads(capsys.readouterr().out)["final_accessed"] is True


def test_import_is_inert_and_owner_has_no_runtime_model_provider_or_network_imports(
    tmp_path: Path,
) -> None:
    code = (
        "import json,sys; before=set(sys.modules); "
        "import qq_hermes_bridge.participation_risk_construct_final_study as s; "
        "print(json.dumps({'inert':s.tracked_final_is_not_an_import_side_effect(),"
        "'accessed':s.FINAL_ACCESSED,'new':sorted(set(sys.modules)-before)}))"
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
    assert payload["inert"] is True
    assert payload["accessed"] is False
    assert not list(tmp_path.iterdir())
    source = Path(final_study.__file__).read_text(encoding="utf-8")
    imports: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    forbidden = ("runtime", "search", "socket", "thread", "subprocess", "provider", "model", "probability")
    assert not any(fragment in name for name in imports for fragment in forbidden)

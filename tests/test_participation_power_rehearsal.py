from __future__ import annotations

import json
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import participation_power as power
from qq_hermes_bridge import participation_power_rehearsal as rehearsal


SOURCE = "a" * 40


def fake_canonical_nested_run() -> tuple[power.PowerPlanningRun, dict[str, object]]:
    protocol = power.PowerProtocol()
    conditions: list[dict[str, object]] = []
    for scenario in power.CANONICAL_SCENARIOS:
        rows: list[dict[str, object]] = []
        for group_count in protocol.group_counts:
            rows.append(
                {
                    "group_count": group_count,
                    "sessions_per_group": protocol.sessions_per_group,
                    "windows_per_session": protocol.windows_per_session,
                    "planned_window_count": group_count
                    * protocol.sessions_per_group
                    * protocol.windows_per_session,
                    "replicate_count": protocol.simulation_replicates,
                    "bootstrap_draws_per_replicate": protocol.bootstrap_draws,
                    "mean_metrics": {
                        name: None for name in power._MEAN_METRIC_NAMES
                    },
                    "defined_metric_counts": {
                        name: 0 for name in power._MEAN_METRIC_NAMES
                    },
                    "undefined_metric_count": protocol.simulation_replicates
                    * len(power._MEAN_METRIC_NAMES),
                    "gate_pass_counts": {
                        name: 0 for name in power.REPLICATE_GATE_ORDER
                    },
                    "gate_pass_rates": {
                        name: 0.0 for name in power.REPLICATE_GATE_ORDER
                    },
                    "joint_advancement_count": 0,
                    "joint_advancement_power": 0.0,
                    "monte_carlo_standard_error": 0.0,
                }
            )
        conditions.append(
            {
                "condition_id": scenario.condition_id,
                "assumptions": power._scenario_payload(scenario),
                "group_results": rows,
                "recommendation": {"status": "not_reached", "group_count": None},
            }
        )
    gates = power._mechanical_gates(protocol, conditions)
    payload: dict[str, object] = {
        "schema_version": 1,
        "status": "invented_power_rehearsal_failed",
        "evidence_kind": "invented_cluster_power_planning_only",
        "condition_order": list(power.CONDITION_ORDER),
        "gate_order": list(power.GATE_ORDER),
        "protocol": power._protocol_payload(protocol),
        "conditions": conditions,
        "mechanical_gates": gates,
        "mechanical_gates_passed": False,
        "canonical_configuration": True,
        "development_override": False,
        "tracked_execution": False,
        "real_pilot_parameters_available": False,
        "human_evidence_available": False,
        "human_study_authorized": False,
        "runtime_integration": False,
        "aggregate_privacy_verified": True,
        "exact_replay_verified": True,
        **{name: 0 for name in power.ZERO_FIELDS},
    }
    payload["replay_signature_sha256"] = power._replay_signature(payload)
    result_bytes = power._canonical_bytes(payload)
    run = power.PowerPlanningRun(
        result_bytes=result_bytes,
        result_sha256=power.hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=str(payload["replay_signature_sha256"]),
        mechanical_gates_passed=False,
    )
    return run, payload


@pytest.fixture
def fake_nested(monkeypatch):
    run, payload = fake_canonical_nested_run()
    monkeypatch.setattr(
        rehearsal, "_canonical_nested_evidence", lambda: (run, payload)
    )
    return run, payload


def test_frozen_commits_orders_and_output_are_exact() -> None:
    assert rehearsal.PHASE14A_PROTOCOL_COMMIT == "91be4be6bc00ce021831cd45d5912a21806187b8"
    assert rehearsal.PHASE14B_IMPLEMENTATION_COMMIT == "e197963b9e471cc70779c1d6f89eafb831b53868"
    assert rehearsal.PHASE14C_PROTOCOL_COMMIT == "72342149534308d9e276f1de117a68f73512afce"
    assert rehearsal.PHASE14D_IMPLEMENTATION_COMMIT == "9d4ce6299d0dd79910085f94addebf44da86025f"
    assert rehearsal.CONDITION_ORDER == ("P0", "P1", "P2", "P3", "P4", "P5", "P6")
    assert rehearsal.GROUP_COUNTS == (4, 6, 8, 10, 12, 16, 20)
    assert rehearsal.TRACKED_RESULT_RELATIVE_PATH == (
        "tests/fixtures/participation_power_invented_rehearsal_result.json"
    )


def test_untracked_outer_composition_binds_complete_nested(fake_nested) -> None:
    nested_run, nested_payload = fake_nested
    run = rehearsal.compose_power_rehearsal(SOURCE)
    payload = json.loads(run.result_bytes)
    assert payload["tracked_rehearsal_executed"] is False
    assert payload["nested_aggregate"] == nested_payload
    assert payload["nested_result_sha256"] == nested_run.result_sha256
    assert payload["nested_replay_signature_sha256"] == nested_run.replay_signature_sha256
    assert payload["recommendations"] == [
        {"condition_id": condition_id, "status": "not_reached", "group_count": None}
        for condition_id in rehearsal.CONDITION_ORDER
    ]
    assert run.mechanical_gates_passed is False
    assert power.aggregate_privacy_safe(payload)


def test_outer_contract_rejects_resigned_recommendation_mismatch(fake_nested) -> None:
    run = rehearsal.compose_power_rehearsal(SOURCE)
    payload = json.loads(run.result_bytes)
    payload["recommendations"][0]["group_count"] = 4
    payload["replay_signature_sha256"] = rehearsal._outer_signature(payload)
    forged = rehearsal._canonical_bytes(payload)
    with pytest.raises(rehearsal.ParticipationPowerRehearsalError):
        rehearsal.PowerTrackedRun(
            forged,
            power.hashlib.sha256(forged).hexdigest(),
            str(payload["replay_signature_sha256"]),
            SOURCE,
            False,
            False,
        )


def test_outer_contract_binds_nested_gate_and_exact_replay(fake_nested) -> None:
    run = rehearsal.compose_power_rehearsal(SOURCE)
    payload = json.loads(run.result_bytes)
    payload["mechanical_gates_passed"] = True
    payload["status"] = "tracked_invented_power_rehearsal_passed"
    payload["replay_signature_sha256"] = rehearsal._outer_signature(payload)
    forged = rehearsal._canonical_bytes(payload)
    with pytest.raises(rehearsal.ParticipationPowerRehearsalError):
        rehearsal.PowerTrackedRun(
            forged,
            power.hashlib.sha256(forged).hexdigest(),
            str(payload["replay_signature_sha256"]),
            SOURCE,
            False,
            True,
        )

    nested = json.loads(run.result_bytes)["nested_aggregate"]
    nested["exact_replay_verified"] = False
    nested["replay_signature_sha256"] = power._replay_signature(nested)
    nested_bytes = power._canonical_bytes(nested)
    with pytest.raises(rehearsal.ParticipationPowerRehearsalError):
        rehearsal._validate_nested(
            nested,
            result_sha256=power.hashlib.sha256(nested_bytes).hexdigest(),
            replay_signature=nested["replay_signature_sha256"],
            byte_count=len(nested_bytes),
        )


def test_composition_invokes_nested_owner_exactly_once(monkeypatch) -> None:
    nested_run, nested_payload = fake_canonical_nested_run()
    calls = 0

    def canonical_once():
        nonlocal calls
        calls += 1
        return nested_run, nested_payload

    monkeypatch.setattr(rehearsal, "_canonical_nested_evidence", canonical_once)
    rehearsal.compose_power_rehearsal(SOURCE)
    assert calls == 1


def test_source_mismatch_fails_before_nested_or_output_probe(monkeypatch) -> None:
    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: "b" * 40)
    monkeypatch.setattr(
        rehearsal,
        "_canonical_nested_evidence",
        lambda: (_ for _ in ()).throw(AssertionError("nested must not run")),
    )
    monkeypatch.setattr(
        power,
        "_write_private_atomic",
        lambda *_args: (_ for _ in ()).throw(AssertionError("output must not run")),
    )
    with pytest.raises(
        rehearsal.ParticipationPowerRehearsalError,
        match="source_commit_mismatch",
    ):
        rehearsal.run_tracked_power_rehearsal(SOURCE)


def test_unpinned_wrapper_fails_before_output_and_nested(monkeypatch) -> None:
    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: SOURCE)
    monkeypatch.setattr(rehearsal, "PHASE14D_IMPLEMENTATION_COMMIT", "0" * 40)
    monkeypatch.setattr(
        rehearsal,
        "_canonical_nested_evidence",
        lambda: (_ for _ in ()).throw(AssertionError("nested must not run")),
    )
    with pytest.raises(
        rehearsal.ParticipationPowerRehearsalError,
        match="wrapper_unpinned",
    ):
        rehearsal.run_tracked_power_rehearsal(SOURCE)


def test_dirty_source_fails_before_output_and_nested(monkeypatch) -> None:
    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: SOURCE)
    monkeypatch.setattr(rehearsal, "PHASE14D_IMPLEMENTATION_COMMIT", "d" * 40)
    monkeypatch.setattr(rehearsal, "_repository_commit_anchors_are_ancestors", lambda: True)
    monkeypatch.setattr(rehearsal, "_repository_source_is_clean", lambda: False)
    monkeypatch.setattr(
        rehearsal,
        "_canonical_nested_evidence",
        lambda: (_ for _ in ()).throw(AssertionError("nested must not run")),
    )
    monkeypatch.setattr(
        power,
        "_write_private_atomic",
        lambda *_args: (_ for _ in ()).throw(AssertionError("output must not run")),
    )
    with pytest.raises(
        rehearsal.ParticipationPowerRehearsalError,
        match="source_worktree_dirty",
    ):
        rehearsal.run_tracked_power_rehearsal(SOURCE)


def test_commit_anchor_mismatch_fails_before_output_and_nested(monkeypatch) -> None:
    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: SOURCE)
    monkeypatch.setattr(rehearsal, "PHASE14D_IMPLEMENTATION_COMMIT", "d" * 40)
    monkeypatch.setattr(rehearsal, "_repository_commit_anchors_are_ancestors", lambda: False)
    monkeypatch.setattr(
        rehearsal,
        "_canonical_nested_evidence",
        lambda: (_ for _ in ()).throw(AssertionError("nested must not run")),
    )
    with pytest.raises(
        rehearsal.ParticipationPowerRehearsalError,
        match="commit_anchor_mismatch",
    ):
        rehearsal.run_tracked_power_rehearsal(SOURCE)


def test_pinned_tracked_path_writes_only_fixed_private_output(
    monkeypatch, tmp_path: Path, fake_nested
) -> None:
    (tmp_path / "tests" / "fixtures").mkdir(parents=True)
    monkeypatch.setattr(rehearsal, "_ROOT", tmp_path)
    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: SOURCE)
    monkeypatch.setattr(rehearsal, "PHASE14D_IMPLEMENTATION_COMMIT", "d" * 40)
    monkeypatch.setattr(rehearsal, "_repository_commit_anchors_are_ancestors", lambda: True)
    monkeypatch.setattr(rehearsal, "_repository_source_is_clean", lambda: True)
    run = rehearsal.run_tracked_power_rehearsal(SOURCE)
    target = tmp_path / rehearsal.TRACKED_RESULT_RELATIVE_PATH
    assert target.read_bytes() == run.result_bytes
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    assert target.stat().st_nlink == 1
    assert json.loads(run.result_bytes)["tracked_rehearsal_executed"] is True


def test_existing_result_refuses_overwrite(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / rehearsal.TRACKED_RESULT_RELATIVE_PATH
    target.parent.mkdir(parents=True)
    target.write_text("retained")
    monkeypatch.setattr(rehearsal, "_ROOT", tmp_path)
    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: SOURCE)
    monkeypatch.setattr(rehearsal, "PHASE14D_IMPLEMENTATION_COMMIT", "d" * 40)
    monkeypatch.setattr(rehearsal, "_repository_commit_anchors_are_ancestors", lambda: True)
    monkeypatch.setattr(rehearsal, "_repository_source_is_clean", lambda: True)
    with pytest.raises(rehearsal.ParticipationPowerRehearsalError, match="result_exists"):
        rehearsal.run_tracked_power_rehearsal(SOURCE)
    assert target.read_text() == "retained"


@pytest.mark.parametrize("kind", ("symlink", "hardlink"))
def test_unsafe_existing_result_shape_refuses_before_nested(
    monkeypatch, tmp_path: Path, kind: str
) -> None:
    target = tmp_path / rehearsal.TRACKED_RESULT_RELATIVE_PATH
    target.parent.mkdir(parents=True)
    backing = tmp_path / "backing.json"
    backing.write_text("retained")
    if kind == "symlink":
        target.symlink_to(backing)
    else:
        target.hardlink_to(backing)
    monkeypatch.setattr(rehearsal, "_ROOT", tmp_path)
    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: SOURCE)
    monkeypatch.setattr(rehearsal, "PHASE14D_IMPLEMENTATION_COMMIT", "d" * 40)
    monkeypatch.setattr(rehearsal, "_repository_commit_anchors_are_ancestors", lambda: True)
    monkeypatch.setattr(rehearsal, "_repository_source_is_clean", lambda: True)
    monkeypatch.setattr(
        rehearsal,
        "_canonical_nested_evidence",
        lambda: (_ for _ in ()).throw(AssertionError("nested must not run")),
    )
    with pytest.raises(rehearsal.ParticipationPowerRehearsalError, match="result_exists"):
        rehearsal.run_tracked_power_rehearsal(SOURCE)
    assert backing.read_text() == "retained"


def test_private_writer_rejects_short_write(monkeypatch, tmp_path: Path) -> None:
    real_fdopen = power.os.fdopen

    class ShortWriter:
        def __init__(self, descriptor: int):
            self.descriptor = descriptor

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            power.os.close(self.descriptor)

        def write(self, data: bytes) -> int:
            return len(data) - 1

        def flush(self) -> None:
            raise AssertionError("flush must not follow a short write")

    def short_fdopen(descriptor, *_args, **_kwargs):
        return ShortWriter(descriptor)

    monkeypatch.setattr(power.os, "fdopen", short_fdopen)
    target = tmp_path / "result.json"
    with pytest.raises(power.ParticipationPowerError, match="output_write"):
        power._write_private_atomic(target, b"{}\n")
    assert not target.exists()
    assert not tuple(tmp_path.glob(".*.tmp"))
    monkeypatch.setattr(power.os, "fdopen", real_fdopen)


def test_private_writer_rejects_symlinked_parent(tmp_path: Path) -> None:
    real_parent = tmp_path / "real"
    real_parent.mkdir()
    linked_parent = tmp_path / "linked"
    linked_parent.symlink_to(real_parent, target_is_directory=True)
    with pytest.raises(power.ParticipationPowerError, match="output_parent"):
        power._write_private_atomic(linked_parent / "result.json", b"{}\n")
    assert not (real_parent / "result.json").exists()


def test_default_and_unpinned_cli_are_inert(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        rehearsal,
        "run_tracked_power_rehearsal",
        lambda *_args: (_ for _ in ()).throw(AssertionError("must not run")),
    )
    assert rehearsal.main([]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "disabled"
    assert rehearsal.main(["--execute"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "invalid_arguments"


def test_import_and_default_cli_do_not_mutate_retained_result(capsys) -> None:
    result = Path(__file__).resolve().parent.parent / rehearsal.TRACKED_RESULT_RELATIVE_PATH
    before = result.read_bytes() if result.exists() else None
    assert rehearsal.main([]) == 2
    capsys.readouterr()
    after = result.read_bytes() if result.exists() else None
    assert after == before


def test_wrapper_has_no_runtime_or_external_owner_imports() -> None:
    source = Path(rehearsal.__file__).read_text().lower()
    for forbidden in (
        "qq_hermes_bridge.runtime",
        "requests",
        "httpx",
        "tavily",
        "anysearch",
        "onebot",
    ):
        assert forbidden not in source

from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import human_annotation_governance_rehearsal as rehearsal
from qq_hermes_bridge import human_annotation_governance_study as study


ROOT = Path(__file__).resolve().parents[1]
RESULT_PATH = ROOT / rehearsal.TRACKED_RESULT_RELATIVE_PATH


def test_exact_phase_commits_source_and_outer_nested_contract() -> None:
    source = "0" * 40
    run = rehearsal.compose_governance_rehearsal(source)
    payload = json.loads(run.result_bytes)
    nested = study.run_in_memory_governance_rehearsal()
    nested_payload = json.loads(nested.result_bytes)

    assert rehearsal.PHASE13A_PROTOCOL_COMMIT == "51b09a835b875f787c1a7aef119bb60c5ef5f571"
    assert rehearsal.PHASE13B_IMPLEMENTATION_COMMIT == "d1bc7dbf43838e5ed618919d2d7206f7328a5d56"
    assert rehearsal.PHASE13B_ANCHOR_COMMIT == "8b772266aa15b3eb486acec348a44b523c672028"
    assert rehearsal.PHASE13C_PROTOCOL_COMMIT == "45d33386c3f6954df500cdceca445aa585ea1163"
    assert rehearsal.TRACKED_RESULT_RELATIVE_PATH == (
        "tests/fixtures/human_annotation_governance_mechanical_rehearsal_result.json"
    )
    assert payload["source_commit"] == source
    assert payload["phase13a_protocol_commit"] == rehearsal.PHASE13A_PROTOCOL_COMMIT
    assert payload["phase13b_implementation_commit"] == rehearsal.PHASE13B_IMPLEMENTATION_COMMIT
    assert payload["phase13b_anchor_commit"] == rehearsal.PHASE13B_ANCHOR_COMMIT
    assert payload["phase13c_protocol_commit"] == rehearsal.PHASE13C_PROTOCOL_COMMIT
    assert payload["nested_result_sha256"] == nested.result_sha256
    assert payload["nested_replay_signature_sha256"] == nested.replay_signature_sha256
    assert payload["nested_result_byte_count"] == len(nested.result_bytes)
    assert payload["nested_aggregate"] == nested_payload
    assert study._canonical_bytes(payload["nested_aggregate"]) == nested.result_bytes
    assert run.result_sha256 == hashlib.sha256(run.result_bytes).hexdigest()
    assert study.verify_canonical_result(run.result_bytes)
    assert run.tracked_rehearsal_executed is False
    with pytest.raises(TypeError):
        rehearsal.compose_governance_rehearsal(  # type: ignore[call-arg]
            source,
            tracked_rehearsal_executed=True,
        )


def test_exact_scenario_gate_order_human_false_and_zero_calls() -> None:
    run = rehearsal.compose_governance_rehearsal("1" * 40)
    payload = json.loads(run.result_bytes)
    nested = payload["nested_aggregate"]

    assert payload["schema_version"] == 1
    assert payload["status"] == "mechanical_governance_rehearsal_passed"
    assert payload["evidence_kind"] == "invented_governance_mechanics_only"
    assert payload["scenario_order"] == list(rehearsal.SCENARIO_ORDER)
    assert payload["gate_order"] == list(rehearsal.GATE_ORDER)
    assert len(payload["scenario_order"]) == 10
    assert len(payload["gate_order"]) == 12
    assert nested["scenarios"] == {name: True for name in rehearsal.SCENARIO_ORDER}
    assert set(nested["gates"]) == set(rehearsal.GATE_ORDER)
    assert all(nested["gates"].values())
    assert payload["mechanical_gates_passed"] is True
    assert payload["exact_nested_replay_verified"] is True
    assert payload["exact_outer_replay_verified"] is True
    assert payload["aggregate_privacy_verified"] is True
    for name in (
        "real_consent_collected",
        "human_study_authorized",
        "human_study_executed",
        "pilot_advancement_authorized",
        "physical_deletion_executed",
    ):
        assert payload[name] is False
    for name in (
        "filesystem_input_count",
        "external_call_count",
        "runtime_import_count",
        "runtime_call_count",
        "network_call_count",
        "model_call_count",
        "search_call_count",
        "qq_call_count",
    ):
        assert type(payload[name]) is int
        assert payload[name] == 0


def test_in_memory_outer_reproducible_and_has_no_filesystem_input(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = rehearsal.compose_governance_rehearsal("2" * 40)
    second = rehearsal.compose_governance_rehearsal("2" * 40)
    assert first == second

    def fail(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("filesystem probe during in-memory composition")

    with monkeypatch.context() as scoped:
        scoped.setattr(Path, "open", fail)
        scoped.setattr(Path, "read_bytes", fail)
        scoped.setattr(Path, "read_text", fail)
        scoped.setattr(Path, "stat", fail)
        scoped.setattr(Path, "lstat", fail)
        scoped.setattr(Path, "exists", fail)
        scoped.setattr(Path, "is_file", fail)
        scoped.setattr(Path, "is_dir", fail)
        run = rehearsal.compose_governance_rehearsal("3" * 40)
    assert run.mechanical_gates_passed is True
    assert json.loads(run.result_bytes)["filesystem_input_count"] == 0


@pytest.mark.parametrize(
    "mutation",
    (
        "nested_scenario",
        "nested_zero_count",
        "nested_extra_field",
        "phase_commit",
        "human_authorization",
        "outer_schema_type",
    ),
)
def test_outer_run_rejects_synchronously_resigned_forgery(mutation: str) -> None:
    run = rehearsal.compose_governance_rehearsal("4" * 40)
    payload = json.loads(run.result_bytes)
    payload.pop("replay_signature_sha256")

    if mutation.startswith("nested_"):
        nested = payload["nested_aggregate"]
        nested.pop("replay_signature_sha256")
        if mutation == "nested_scenario":
            nested["scenarios"]["G3"] = False
            nested["scenario_pass_count"] = 9
            nested["gates"]["all_mechanical_scenarios_passed"] = False
            nested["mechanical_gates_passed"] = False
            nested["status"] = "mechanical_governance_failed"
        elif mutation == "nested_zero_count":
            nested["external_call_count"] = 1
        else:
            nested["apparently_safe"] = True
        nested_bytes, nested_signature = study._signed_result_bytes(nested)
        payload["nested_aggregate"] = json.loads(nested_bytes)
        payload["nested_result_sha256"] = hashlib.sha256(nested_bytes).hexdigest()
        payload["nested_replay_signature_sha256"] = nested_signature
        payload["nested_result_byte_count"] = len(nested_bytes)
    elif mutation == "phase_commit":
        payload["phase13b_anchor_commit"] = "f" * 40
    elif mutation == "outer_schema_type":
        payload["schema_version"] = True
    else:
        payload["human_study_authorized"] = True

    forged, signature = study._signed_result_bytes(payload)
    assert study.verify_canonical_result(forged)
    with pytest.raises(
        rehearsal.GovernanceRehearsalError,
        match="human_annotation_governance_rehearsal:run_contract",
    ):
        rehearsal.GovernanceTrackedRun(
            result_bytes=forged,
            result_sha256=hashlib.sha256(forged).hexdigest(),
            replay_signature_sha256=signature,
            source_commit=run.source_commit,
            tracked_rehearsal_executed=False,
            mechanical_gates_passed=True,
        )


def test_unexpected_nested_and_writer_failures_are_content_free(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_with_private_detail(*_args: object, **_kwargs: object) -> object:
        raise RuntimeError("must-not-cross-boundary")

    with monkeypatch.context() as scoped:
        scoped.setattr(study, "run_in_memory_governance_rehearsal", fail_with_private_detail)
        with pytest.raises(
            rehearsal.GovernanceRehearsalError,
            match="^human_annotation_governance_rehearsal:nested_contract$",
        ) as nested_error:
            rehearsal.compose_governance_rehearsal("5" * 40)
    assert "must-not-cross-boundary" not in str(nested_error.value)

    monkeypatch.setattr(study, "_write_private_atomic", fail_with_private_detail)
    with pytest.raises(
        rehearsal.GovernanceRehearsalError,
        match="^human_annotation_governance_rehearsal:output_write$",
    ) as output_error:
        rehearsal._write_private_atomic(Path("unused.json"), b"aggregate\n")
    assert "must-not-cross-boundary" not in str(output_error.value)


def test_source_mismatch_and_output_path_reject_before_composition_or_write(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    class OutputProbeTrap:
        def __fspath__(self) -> str:
            calls.append("fspath")
            raise AssertionError("output path decoded before source binding")

        def __str__(self) -> str:
            calls.append("str")
            raise AssertionError("output path rendered before source binding")

    def fail(*_args: object, **_kwargs: object) -> object:
        calls.append("probe")
        raise AssertionError("composition/output probe occurred")

    monkeypatch.setattr(rehearsal, "_repository_head_commit", lambda: "1" * 40)
    monkeypatch.setattr(rehearsal, "_compose_governance_rehearsal", fail)
    monkeypatch.setattr(rehearsal, "_write_private_atomic", fail)
    with pytest.raises(
        rehearsal.GovernanceRehearsalError,
        match="human_annotation_governance_rehearsal:source_commit_mismatch",
    ):
        rehearsal.run_tracked_governance_rehearsal(
            "0" * 40,
            OutputProbeTrap(),
        )
    assert calls == []

    with pytest.raises(
        rehearsal.GovernanceRehearsalError,
        match="human_annotation_governance_rehearsal:unsafe_output",
    ):
        rehearsal.run_tracked_governance_rehearsal("1" * 40, "result.json")
    assert calls == []


def test_default_cli_argument_errors_and_exit_mapping_do_not_execute(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert rehearsal.main([]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "human_study_authorized": False,
        "real_consent_collected": False,
        "status": "disabled",
        "tracked_rehearsal_executed": False,
    }
    assert rehearsal.main(["--execute"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "invalid_arguments"

    monkeypatch.setattr(
        rehearsal,
        "run_tracked_governance_rehearsal",
        lambda *_args: SimpleNamespace(
            mechanical_gates_passed=True,
            result_sha256="5" * 64,
        ),
    )
    assert rehearsal.main(
        [
            "--execute",
            "--source-commit",
            "1" * 40,
            "--output",
            rehearsal.TRACKED_RESULT_RELATIVE_PATH,
        ]
    ) == 0
    assert json.loads(capsys.readouterr().out)["status"] == (
        "mechanical_governance_rehearsal_passed"
    )
    monkeypatch.setattr(
        rehearsal,
        "run_tracked_governance_rehearsal",
        lambda *_args: SimpleNamespace(
            mechanical_gates_passed=False,
            result_sha256="6" * 64,
        ),
    )
    assert rehearsal.main(
        [
            "--execute",
            "--source-commit",
            "1" * 40,
            "--output",
            rehearsal.TRACKED_RESULT_RELATIVE_PATH,
        ]
    ) == 1
    assert json.loads(capsys.readouterr().out)["status"] == (
        "mechanical_governance_rehearsal_failed"
    )


def test_private_atomic_output_is_0600_symlink_and_short_write_safe(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "aggregate.json"
    rehearsal._write_private_atomic(output, b"invented governance aggregate only\n")
    assert output.read_bytes() == b"invented governance aggregate only\n"
    assert stat.S_IMODE(output.stat().st_mode) == 0o600

    target = tmp_path / "target.json"
    target.write_text("preserve", encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    with pytest.raises(
        rehearsal.GovernanceRehearsalError,
        match="human_annotation_governance_rehearsal:unsafe_output",
    ):
        rehearsal._write_private_atomic(link, b"replacement\n")
    assert target.read_text(encoding="utf-8") == "preserve"

    preserved = tmp_path / "preserved.json"
    preserved.write_text("previous", encoding="utf-8")
    monkeypatch.setattr(os, "write", lambda *_args, **_kwargs: 0)
    with pytest.raises(
        rehearsal.GovernanceRehearsalError,
        match="human_annotation_governance_rehearsal:output_write",
    ):
        rehearsal._write_private_atomic(preserved, b"replacement\n")
    assert preserved.read_text(encoding="utf-8") == "previous"
    assert not list(tmp_path.glob(".*.tmp"))


def test_import_is_inert_and_has_no_forbidden_dependencies() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "import qq_hermes_bridge.human_annotation_governance_rehearsal",
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    assert completed.stdout == ""
    assert completed.stderr == ""

    source = ROOT / "qq_hermes_bridge" / "human_annotation_governance_rehearsal.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imports = {
        node.module or ""
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    } | {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    forbidden = (
        "runtime",
        "search",
        "provider",
        "onebot",
        "sqlite",
        "participation_risk_construct",
        "human_participation_annotation",
        "requests",
        "httpx",
        "socket",
        "subprocess",
    )
    assert not any(
        fragment in imported.casefold()
        for imported in imports
        for fragment in forbidden
        if imported != "qq_hermes_bridge"
    )


@pytest.mark.parametrize("execute", (False, True))
def test_phase13b_human_study_cli_remains_unauthorized(execute: bool) -> None:
    command = [
        sys.executable,
        "-m",
        "qq_hermes_bridge.human_annotation_governance_study",
        "--input",
        "missing-private-input.json",
        "--output",
        "must-not-exist.json",
    ]
    if execute:
        command.append("--execute")
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 2
    assert completed.stderr == ""
    assert json.loads(completed.stdout) == {
        "human_study_authorized": False,
        "human_study_executed": False,
        "real_consent_collected": False,
        "status": "human_study_not_authorized",
    }
    assert not (ROOT / "missing-private-input.json").exists()
    assert not (ROOT / "must-not-exist.json").exists()


def test_tracked_governance_result_remains_byte_identical() -> None:
    assert RESULT_PATH == (
        ROOT
        / "tests"
        / "fixtures"
        / "human_annotation_governance_mechanical_rehearsal_result.json"
    )
    retained = RESULT_PATH.read_bytes()
    assert hashlib.sha256(retained).hexdigest() == (
        "9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2"
    )
    assert RESULT_PATH.read_bytes() == retained

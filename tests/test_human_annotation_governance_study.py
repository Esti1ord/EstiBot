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

import pytest

from qq_hermes_bridge import human_annotation_governance_study as study
from qq_hermes_bridge import human_annotation_governance as governance


ROOT = Path(__file__).resolve().parents[1]


def test_invented_g0_g9_mechanical_rehearsal_exact_schema_and_gates() -> None:
    run = study.run_in_memory_governance_rehearsal()
    payload = json.loads(run.result_bytes)
    assert tuple(study.SCENARIO_ORDER) == tuple(f"G{index}" for index in range(10))
    assert set(payload) == {
        "schema_version", "status", "evidence_kind", "scenario_count",
        "scenario_pass_count", "scenarios", "gates", "mechanical_gates_passed",
        "real_consent_collected", "human_study_authorized",
        "human_study_executed", "pilot_advancement_authorized",
        "filesystem_input_count", "external_call_count", "runtime_import_count",
        "runtime_call_count", "model_call_count", "search_call_count",
        "qq_call_count", "aggregate_privacy_verified", "replay_verified",
        "replay_signature_sha256",
    }
    assert payload["schema_version"] == 1
    assert payload["status"] == "mechanical_governance_passed"
    assert payload["evidence_kind"] == "invented_in_memory_governance_only"
    assert payload["scenario_count"] == 10
    assert payload["scenario_pass_count"] == 10
    assert payload["scenarios"] == {name: True for name in study.SCENARIO_ORDER}
    assert set(payload["gates"]) == set(study.GATE_ORDER)
    assert all(payload["gates"].values())
    assert payload["mechanical_gates_passed"] is True
    assert payload["real_consent_collected"] is False
    assert payload["human_study_authorized"] is False
    assert payload["human_study_executed"] is False
    assert payload["pilot_advancement_authorized"] is False
    for name in (
        "filesystem_input_count", "external_call_count", "runtime_import_count",
        "runtime_call_count", "model_call_count", "search_call_count", "qq_call_count",
    ):
        assert payload[name] == 0
    assert run.mechanical_gates_passed
    assert run.result_sha256 == hashlib.sha256(run.result_bytes).hexdigest()


def test_canonical_replay_and_deep_self_check_reject_resigned_forgery() -> None:
    run = study.run_in_memory_governance_rehearsal()
    assert study.verify_canonical_result(run.result_bytes)
    payload = json.loads(run.result_bytes)
    payload["scenarios"]["G3"] = False
    payload["scenario_pass_count"] = 9
    payload["gates"]["all_mechanical_scenarios_passed"] = False
    payload["mechanical_gates_passed"] = False
    payload["status"] = "mechanical_governance_failed"
    payload.pop("replay_signature_sha256")
    unsigned = study._canonical_bytes(payload)
    signature = hashlib.sha256(unsigned).hexdigest()
    forged = study._canonical_bytes({**payload, "replay_signature_sha256": signature})
    assert study.verify_canonical_result(forged)
    with pytest.raises(
        study.GovernanceStudyError,
        match="human_annotation_governance_study:run_contract",
    ):
        study.GovernanceStudyRun(
            forged,
            hashlib.sha256(forged).hexdigest(),
            signature,
            False,
        )
    with pytest.raises(study.GovernanceStudyError, match="run_contract"):
        replace(run, result_sha256="0" * 64)


def test_g0_g9_and_gates_are_derived_from_canonical_mechanics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        governance,
        "retention_disposition",
        lambda _record, _policy, _at_tick: governance.RetentionDisposition.RETAIN,
    )
    scenarios = study._scenario_results()
    assert scenarios["G6"] is False
    assert any(scenarios[name] for name in study.SCENARIO_ORDER if name != "G6")
    with pytest.raises(study.GovernanceStudyError, match="run_contract"):
        study.run_in_memory_governance_rehearsal()


def test_aggregate_result_contains_no_opaque_tokens_content_or_per_unit_trace() -> None:
    run = study.run_in_memory_governance_rehearsal()
    payload = json.loads(run.result_bytes)
    assert study.aggregate_privacy_safe(payload)
    lowered = run.result_bytes.decode("utf-8").lower()
    for fragment in (
        "participant_token", "group_token", "window_token", "unit_token",
        "actor_token", "record_token", "job_token", "proof_token",
        "message", "content", "prompt", "reply", "url", "path", "http://",
        "https://", "qq_id",
    ):
        assert fragment not in lowered


def test_private_atomic_output_is_optional_0600_and_symlink_safe(tmp_path: Path) -> None:
    output = tmp_path / "governance.json"
    run = study.run_in_memory_governance_rehearsal(output_path=output)
    assert output.read_bytes() == run.result_bytes
    assert stat.S_IMODE(output.stat().st_mode) == 0o600
    second = study.run_in_memory_governance_rehearsal(output_path=output)
    assert output.read_bytes() == second.result_bytes
    assert not tuple(tmp_path.glob(".*.tmp"))

    target = tmp_path / "target.json"
    target.write_text("unchanged", encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    with pytest.raises(study.GovernanceStudyError, match="unsafe_output"):
        study.run_in_memory_governance_rehearsal(output_path=link)
    assert target.read_text(encoding="utf-8") == "unchanged"


def test_short_write_failure_leaves_no_trusted_partial_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "governance.json"
    original_write = os.write
    calls = 0

    def short_write(descriptor: int, data: object) -> int:
        nonlocal calls
        calls += 1
        if calls == 1:
            return original_write(descriptor, memoryview(data)[:8])  # type: ignore[arg-type]
        return 0

    monkeypatch.setattr(os, "write", short_write)
    with pytest.raises(study.GovernanceStudyError, match="output_write"):
        study.run_in_memory_governance_rehearsal(output_path=output)
    assert not output.exists()
    assert not tuple(tmp_path.iterdir())


@pytest.mark.parametrize("execute", (False, True))
def test_cli_always_denies_before_any_input_or_output_probe(
    tmp_path: Path, execute: bool
) -> None:
    input_path = tmp_path / "missing-input.json"
    output_path = tmp_path / "must-not-exist.json"
    command = [
        sys.executable,
        "-m",
        "qq_hermes_bridge.human_annotation_governance_study",
        "--input",
        str(input_path),
        "--output",
        str(output_path),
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
    payload = json.loads(completed.stdout)
    assert payload == {
        "human_study_authorized": False,
        "human_study_executed": False,
        "real_consent_collected": False,
        "status": "human_study_not_authorized",
    }
    assert not input_path.exists()
    assert not output_path.exists()


def test_import_is_inert_and_modules_have_no_forbidden_runtime_dependencies() -> None:
    command = (
        "import json,sys; "
        "before=set(sys.modules); "
        "import qq_hermes_bridge.human_annotation_governance_study; "
        "after=set(sys.modules)-before; "
        "print(json.dumps(sorted(after)))"
    )
    completed = subprocess.run(
        [sys.executable, "-c", command],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    imported = set(json.loads(completed.stdout))
    forbidden_roots = {
        "bridge", "fastapi", "httpx", "requests", "socket", "sqlite3",
        "subprocess", "qq_hermes_bridge.runtime",
        "qq_hermes_bridge.participation_risk_construct_final_study",
        "qq_hermes_bridge.human_participation_annotation_study",
        "qq_hermes_bridge.search.runtime",
    }
    assert imported.isdisjoint(forbidden_roots)

    for relative in (
        "qq_hermes_bridge/human_annotation_governance.py",
        "qq_hermes_bridge/human_annotation_governance_study.py",
    ):
        source = (ROOT / relative).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_names.add(node.module)
        assert not any(
            name == blocked or name.startswith(blocked + ".")
            for name in imported_names
            for blocked in (
                "bridge", "qq_hermes_bridge.runtime", "qq_hermes_bridge.search",
                "requests", "httpx", "socket", "sqlite3",
                "human_participation_annotation",
            )
        )


def test_phase11_and_phase12_aggregate_evidence_remains_byte_identical() -> None:
    expected = {
        "tests/fixtures/participation_risk_construct_final_result.json":
            "5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73",
        "tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json":
            "1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc",
    }
    for relative, digest in expected.items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == digest


def test_phase13_tracked_aggregate_evidence_remains_byte_identical() -> None:
    result = (
        ROOT
        / "tests"
        / "fixtures"
        / "human_annotation_governance_mechanical_rehearsal_result.json"
    )
    assert hashlib.sha256(result.read_bytes()).hexdigest() == (
        "9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2"
    )

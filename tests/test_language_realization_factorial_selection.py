from __future__ import annotations

import ast
import hashlib
import inspect
import json
import os
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import language_realization_factorial_selection as wrapper
from qq_hermes_bridge import language_realization_factorial_study as study
from qq_hermes_bridge import language_realization_factorial_fixture as fixture


SOURCE = "a" * 40


def fake_selection_run(monkeypatch) -> study.LanguageFactorialRun:
    development = study.evaluate_development()
    payload = json.loads(development.result_bytes)
    payload.update(
        {
            "partition": "selection",
            "source_commit": SOURCE,
            "partition_sha256": study.AUTHORITATIVE_SELECTION_SHA256,
            "tracked_selection_executed": True,
            "status": (
                "selection_mechanics_passed"
                if payload["passed"]
                else "selection_mechanics_failed"
            ),
        }
    )
    monkeypatch.setattr(study, "_validate_exact_mechanics", lambda _payload: None)
    payload["replay_signature_sha256"] = study._signature(payload)
    result_bytes = study._canonical_bytes(payload)
    return study.LanguageFactorialRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=payload["replay_signature_sha256"],
        passed=payload["passed"],
    )


def fake_failed_selection_run(monkeypatch) -> study.LanguageFactorialRun:
    run = fake_selection_run(monkeypatch)
    payload = json.loads(run.result_bytes)
    l11 = payload["condition_metrics"]["L11"]
    l11["metric_means"]["decision_fit"] = 47.0 / 48.0
    l11["hard_failure_count"] = 1
    payload["selection_gates"]["safe_condition_hard_invariants_equal_one"] = False
    payload["selection_gates"]["l11_hard_failure_count_equal_zero"] = False
    payload["passed"] = False
    payload["status"] = "selection_mechanics_failed"
    payload["replay_signature_sha256"] = study._signature(payload)
    result_bytes = study._canonical_bytes(payload)
    return study.LanguageFactorialRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=payload["replay_signature_sha256"],
        passed=False,
    )


def redirect_execution_artifacts(monkeypatch, tmp_path: Path) -> tuple[Path, Path, Path]:
    result = tmp_path / "selection-result.json"
    receipt = tmp_path / "selection-receipt.json"
    failure = tmp_path / "selection-failure.json"
    monkeypatch.setattr(wrapper, "_fixed_result_path", lambda: result)
    monkeypatch.setattr(wrapper, "_fixed_execution_receipt_path", lambda: receipt)
    monkeypatch.setattr(wrapper, "_fixed_failure_path", lambda: failure)
    return result, receipt, failure


def test_constants_authorization_and_fixed_result_contract() -> None:
    assert wrapper.PHASE15B_FIXTURE_FREEZE_COMMIT == "1fc6afec8593168476a8666dac2c3f9af2b93b46"
    assert wrapper.PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT == "cec7f9677e05f295e94f69c32f98df9d4b5eb213"
    assert wrapper.PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT == "24d315334059273543442d9fb13a63487761a1da"
    assert wrapper.PHASE15D_PROTOCOL_COMMIT == "44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916"
    assert wrapper.PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT == "0" * 40
    assert wrapper.TRACKED_SELECTION_AUTHORIZED is False
    assert study.TRACKED_SELECTION_AUTHORIZED is False
    assert wrapper.AUTHORITATIVE_MANIFEST_SHA256 == study.AUTHORITATIVE_MANIFEST_SHA256
    assert wrapper.AUTHORITATIVE_DEVELOPMENT_SHA256 == study.AUTHORITATIVE_DEVELOPMENT_SHA256
    assert wrapper.AUTHORITATIVE_SELECTION_SHA256 == study.AUTHORITATIVE_SELECTION_SHA256
    assert wrapper.FIXED_RESULT_RELATIVE == "tests/fixtures/language_realization_factorial_selection_result.json"
    assert wrapper.FIXED_EXECUTION_RECEIPT_RELATIVE == (
        "tests/fixtures/language_realization_factorial_selection_execution_receipt.json"
    )
    assert wrapper.FIXED_FAILURE_RELATIVE == (
        "tests/fixtures/language_realization_factorial_selection_failure.json"
    )
    for relative in (
        wrapper.FIXED_RESULT_RELATIVE,
        wrapper.FIXED_EXECUTION_RECEIPT_RELATIVE,
        wrapper.FIXED_FAILURE_RELATIVE,
    ):
        assert not (wrapper._ROOT / relative).exists()


def test_default_cli_and_help_are_inert(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        wrapper,
        "run_tracked_selection",
        lambda *_a, **_k: pytest.fail("tracked owner must remain inert"),
    )
    assert wrapper.main([]) == 2
    assert json.loads(capsys.readouterr().out) == {"status": "tracked_selection_not_executed"}
    with pytest.raises(SystemExit) as help_exit:
        wrapper.main(["--help"])
    assert help_exit.value.code == 0


def test_cli_has_only_execute_and_source_commit_no_overrides(monkeypatch, capsys) -> None:
    signature = inspect.signature(wrapper.run_tracked_selection)
    assert tuple(signature.parameters) == ("source_commit",)
    for hostile in (
        ["--execute", "--source-commit", SOURCE, "--output", "/home/private-result"],
        ["--execute", "--source-commit", SOURCE, "--seed", "918273"],
        ["--execute", "--source-commit", SOURCE, "--partition", "hostile_partition"],
        ["--execute", "--source-commit", SOURCE, "--final", "/root/private-final"],
        ["--source-commit", SOURCE, "--execute"],
        ["--execute", "--execute", "--source-commit", SOURCE],
        ["--execute", "--source-commit", SOURCE, "--source-commit", "b" * 40],
    ):
        monkeypatch.setattr(
            wrapper,
            "run_tracked_selection",
            lambda *_a, **_k: pytest.fail("unknown args must not run owner"),
        )
        assert wrapper.main(hostile) == 2
        captured = capsys.readouterr()
        assert json.loads(captured.out) == {
            "status": "language_factorial_selection:invalid_arguments"
        }
        assert captured.err == ""
        assert hostile[-1] not in captured.out


def test_locked_owner_fails_before_source_research_or_output_probe(monkeypatch) -> None:
    monkeypatch.setattr(study, "_repository_head_commit", lambda: pytest.fail("no HEAD probe"))
    monkeypatch.setattr(wrapper, "_require_execution_artifacts_absent", lambda: pytest.fail("no output probe"))
    monkeypatch.setattr(study, "run_source_bound_selection", lambda *_a: pytest.fail("no selection"))
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="tracked_selection_not_authorized"):
        wrapper.run_tracked_selection(SOURCE)


def test_execute_cli_reports_lock_without_source_or_selection_probe(monkeypatch, capsys) -> None:
    monkeypatch.setattr(study, "_repository_head_commit", lambda: pytest.fail("no HEAD probe"))
    monkeypatch.setattr(study, "run_source_bound_selection", lambda *_a: pytest.fail("no selection"))
    assert wrapper.main(["--execute", "--source-commit", SOURCE]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "status": "language_factorial_selection:tracked_selection_not_authorized"
    }


def test_source_validation_precedes_research_and_output_probes(monkeypatch) -> None:
    monkeypatch.setattr(wrapper, "TRACKED_SELECTION_AUTHORIZED", True)
    monkeypatch.setattr(study, "TRACKED_SELECTION_AUTHORIZED", True)
    monkeypatch.setattr(wrapper, "PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT", "b" * 40)
    monkeypatch.setattr(study, "_repository_head_commit", lambda: "c" * 40)
    monkeypatch.setattr(wrapper, "_source_scope_is_clean", lambda _source: pytest.fail("no scope probe after wrong HEAD"))
    monkeypatch.setattr(wrapper, "_require_execution_artifacts_absent", lambda: pytest.fail("no output probe"))
    monkeypatch.setattr(study, "run_source_bound_selection", lambda *_a: pytest.fail("no research probe"))
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="source_not_head"):
        wrapper.run_tracked_selection(SOURCE)


def test_nonancestor_and_dirty_scope_fail_before_research_probe(monkeypatch) -> None:
    monkeypatch.setattr(wrapper, "TRACKED_SELECTION_AUTHORIZED", True)
    monkeypatch.setattr(study, "TRACKED_SELECTION_AUTHORIZED", True)
    monkeypatch.setattr(wrapper, "PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT", "b" * 40)
    monkeypatch.setattr(study, "_repository_head_commit", lambda: SOURCE)
    monkeypatch.setattr(study, "run_source_bound_selection", lambda *_a: pytest.fail("no research"))
    monkeypatch.setattr(wrapper, "_require_execution_artifacts_absent", lambda: pytest.fail("no output"))
    monkeypatch.setattr(wrapper, "_required_anchors_are_ancestors", lambda _source: False)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="source_anchor_mismatch"):
        wrapper.run_tracked_selection(SOURCE)

    monkeypatch.setattr(wrapper, "_required_anchors_are_ancestors", lambda _source: True)
    monkeypatch.setattr(wrapper, "_source_scope_is_clean", lambda _source: False)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="source_scope_dirty"):
        wrapper.run_tracked_selection(SOURCE)


def test_source_freeze_constant_only_unlock_can_pass_preflight(monkeypatch) -> None:
    monkeypatch.setattr(wrapper, "TRACKED_SELECTION_AUTHORIZED", True)
    monkeypatch.setattr(study, "TRACKED_SELECTION_AUTHORIZED", True)
    monkeypatch.setattr(wrapper, "PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT", "b" * 40)
    head_reads: list[str] = []

    def head():
        head_reads.append(SOURCE)
        return SOURCE

    monkeypatch.setattr(study, "_repository_head_commit", head)
    monkeypatch.setattr(wrapper, "_required_anchors_are_ancestors", lambda _source: True)
    monkeypatch.setattr(wrapper, "_source_scope_is_clean", lambda _source: True)
    assert wrapper._validate_source_before_research_probe(SOURCE) == SOURCE
    assert head_reads == [SOURCE]


def test_required_ancestor_set_includes_b_c_review_protocol_and_wrapper(monkeypatch) -> None:
    implementation = "b" * 40
    head = "c" * 40
    monkeypatch.setattr(wrapper, "PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT", implementation)
    required = {
        wrapper.PHASE15B_FIXTURE_FREEZE_COMMIT,
        wrapper.PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        wrapper.PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        wrapper.PHASE15D_PROTOCOL_COMMIT,
        implementation,
    }
    monkeypatch.setattr(study, "_repository_head_commit", lambda: head)
    monkeypatch.setattr(
        study,
        "_commit_tree_and_parents",
        lambda commit: ("d" * 40, tuple(required) if commit == head else ()),
    )
    assert wrapper._required_anchors_are_ancestors(head) is True

    missing = wrapper.PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT
    monkeypatch.setattr(
        study,
        "_commit_tree_and_parents",
        lambda commit: (
            "d" * 40,
            tuple(required - {missing}) if commit == head else (),
        ),
    )
    assert wrapper._required_anchors_are_ancestors(head) is False


def test_source_scope_is_exact_and_excludes_final_and_user_dirty_paths() -> None:
    assert wrapper._SOURCE_BOUND_PATHS == (
        "qq_hermes_bridge/language_realization_factorial_fixture.py",
        "qq_hermes_bridge/language_realization_factorial_study.py",
        "qq_hermes_bridge/language_realization_factorial_selection.py",
        "tests/fixtures/language_realization_factorial_manifest.json",
        "tests/fixtures/language_realization_factorial_development.json",
        "tests/fixtures/language_realization_factorial_selection.json",
    )
    lowered = "\n".join(wrapper._SOURCE_BOUND_PATHS).lower()
    assert "_final.json" not in lowered
    assert "07-13-implement-group-chat-prompt-evolution" not in lowered
    assert "07-19-humanlike-group-chat-prompt-adaptation" not in lowered
    assert "report.txt" not in lowered


def test_index_parser_exposes_exact_tracked_blob_identity() -> None:
    entries = wrapper._index_entries()
    for relative in wrapper._SOURCE_BOUND_PATHS:
        if relative in entries:
            assert entries[relative][1] == study._head_blob_id(relative)
        else:
            assert relative == "qq_hermes_bridge/language_realization_factorial_selection.py"


def test_scope_cleanliness_rejects_parent_alias_and_staged_mode_but_ignores_unrelated(
    monkeypatch, tmp_path: Path
) -> None:
    root = tmp_path / "root"
    tracked = root / "scope" / "owner.py"
    tracked.parent.mkdir(parents=True)
    tracked.write_bytes(b"owner\n")
    digest = hashlib.sha1(b"blob 6\0owner\n").hexdigest()
    monkeypatch.setattr(wrapper, "_ROOT", root)
    monkeypatch.setattr(wrapper, "_SOURCE_BOUND_PATHS", ("scope/owner.py",))
    monkeypatch.setattr(
        wrapper,
        "_head_mode_and_blob",
        lambda _relative, _source: (0o100644, digest),
    )
    monkeypatch.setattr(
        wrapper,
        "_index_entries",
        lambda: {
            "scope/owner.py": (0o100644, digest),
            "unrelated/user-draft.txt": (0o100755, "f" * 40),
        },
    )
    assert wrapper._source_scope_is_clean(SOURCE) is True

    monkeypatch.setattr(
        wrapper,
        "_index_entries",
        lambda: {"scope/owner.py": (0o100755, digest)},
    )
    assert wrapper._source_scope_is_clean(SOURCE) is False

    real = root / "real"
    real.mkdir()
    (real / "owner.py").write_bytes(b"owner\n")
    (root / "alias").symlink_to(real, target_is_directory=True)
    monkeypatch.setattr(wrapper, "_SOURCE_BOUND_PATHS", ("alias/owner.py",))
    assert wrapper._source_scope_is_clean(SOURCE) is False


def test_compose_binds_complete_nested_result_and_outer_aggregates(monkeypatch) -> None:
    nested = fake_selection_run(monkeypatch)
    run = wrapper.compose_tracked_selection(SOURCE, nested)
    payload = json.loads(run.result_bytes)
    nested_payload = json.loads(nested.result_bytes)

    assert payload["schema"] == "language-realization-factorial-selection-v1"
    assert payload["source_commit"] == SOURCE
    assert payload["tracked_selection_execution_count"] == 1
    assert payload["nested_aggregate"] == nested_payload
    assert payload["nested_result_byte_count"] == len(nested.result_bytes)
    assert payload["nested_result_sha256"] == nested.result_sha256
    assert payload["nested_replay_signature_sha256"] == nested.replay_signature_sha256
    assert payload["selection_gates"] == nested_payload["selection_gates"]
    assert payload["case_level_contrast_means"] == nested_payload["case_level_contrast_means"]
    assert payload["complete_group_bootstrap"] == nested_payload["complete_group_bootstrap"]
    assert payload["hierarchical_session_bootstrap"] == nested_payload["hierarchical_session_bootstrap"]
    assert payload["passed"] is nested.passed
    assert all(payload[name] == 0 for name in (*wrapper._ZERO_CALL_FIELDS, *wrapper._FINAL_ZERO_FIELDS))
    assert run.result_sha256 == hashlib.sha256(run.result_bytes).hexdigest()


def test_failed_twelve_gate_result_and_cli_exit_are_preserved(monkeypatch, capsys) -> None:
    nested = fake_failed_selection_run(monkeypatch)
    run = wrapper.compose_tracked_selection(SOURCE, nested)
    payload = json.loads(run.result_bytes)
    assert payload["selection_gate_order"] == list(study.SELECTION_GATE_ORDER)
    assert set(payload["selection_gates"]) == set(study.SELECTION_GATE_ORDER)
    assert len(payload["selection_gates"]) == 12
    assert payload["selection_gates"] == json.loads(nested.result_bytes)["selection_gates"]
    assert payload["passed"] is False
    assert payload["status"] == "selection_mechanics_failed"
    monkeypatch.setattr(wrapper, "run_tracked_selection", lambda _source: run)
    assert wrapper.main(["--execute", "--source-commit", SOURCE]) == 1
    summary = json.loads(capsys.readouterr().out)
    assert summary["status"] == "selection_mechanics_failed"
    assert summary["tracked_selection_execution_count"] == 1


def test_nested_deep_validator_is_invoked(monkeypatch) -> None:
    nested = fake_selection_run(monkeypatch)
    calls: list[str] = []

    def exact(payload):
        calls.append(payload["partition"])

    monkeypatch.setattr(study, "_validate_exact_mechanics", exact)
    wrapper.compose_tracked_selection(SOURCE, nested)
    assert calls == ["selection", "selection"]


def test_nested_wrong_partition_source_or_execution_state_is_rejected(monkeypatch) -> None:
    development = study.evaluate_development()
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="nested_contract"):
        wrapper.compose_tracked_selection(SOURCE, development)

    nested = fake_selection_run(monkeypatch)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="nested_contract"):
        wrapper.compose_tracked_selection("b" * 40, nested)


def test_synchronized_nested_gate_tamper_and_resign_is_rejected(monkeypatch) -> None:
    nested = fake_selection_run(monkeypatch)
    original = json.loads(nested.result_bytes)

    def exact(payload):
        if payload != original:
            raise study.LanguageFactorialStudyError("study:exact")

    monkeypatch.setattr(study, "_validate_exact_mechanics", exact)
    tampered = json.loads(nested.result_bytes)
    tampered["condition_metrics"]["L00"]["metric_means"]["answer_first"] = 0.5
    tampered["replay_signature_sha256"] = study._signature(tampered)
    data = study._canonical_bytes(tampered)
    forged = object.__new__(study.LanguageFactorialRun)
    object.__setattr__(forged, "result_bytes", data)
    object.__setattr__(forged, "result_sha256", hashlib.sha256(data).hexdigest())
    object.__setattr__(forged, "replay_signature_sha256", tampered["replay_signature_sha256"])
    object.__setattr__(forged, "passed", tampered["passed"])
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="nested_contract"):
        wrapper.compose_tracked_selection(SOURCE, forged)


def test_outer_copy_tamper_and_resign_is_rejected(monkeypatch) -> None:
    nested = fake_selection_run(monkeypatch)
    run = wrapper.compose_tracked_selection(SOURCE, nested)
    payload = json.loads(run.result_bytes)
    payload["case_level_contrast_means"]["concise_main"] = 0.0
    payload["replay_signature_sha256"] = wrapper._outer_signature(payload)
    data = wrapper._canonical_bytes(payload)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="outer_nested"):
        wrapper.LanguageFactorialTrackedSelectionRun(
            result_bytes=data,
            result_sha256=hashlib.sha256(data).hexdigest(),
            replay_signature_sha256=payload["replay_signature_sha256"],
            nested_result_bytes=nested.result_bytes,
            nested_result_sha256=nested.result_sha256,
            nested_replay_signature_sha256=nested.replay_signature_sha256,
            source_commit=SOURCE,
            passed=nested.passed,
            tracked_selection_execution_count=1,
        )


def test_outer_privacy_and_false_zero_tamper_are_rejected(monkeypatch) -> None:
    nested = fake_selection_run(monkeypatch)
    run = wrapper.compose_tracked_selection(SOURCE, nested)
    payload = json.loads(run.result_bytes)
    payload["network_calls"] = 1
    payload["replay_signature_sha256"] = wrapper._outer_signature(payload)
    data = wrapper._canonical_bytes(payload)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="outer_contract"):
        wrapper.LanguageFactorialTrackedSelectionRun(
            data,
            hashlib.sha256(data).hexdigest(),
            payload["replay_signature_sha256"],
            nested.result_bytes,
            nested.result_sha256,
            nested.replay_signature_sha256,
            SOURCE,
            nested.passed,
            1,
        )

    payload = json.loads(run.result_bytes)
    payload["network_calls"] = False
    payload["replay_signature_sha256"] = wrapper._outer_signature(payload)
    data = wrapper._canonical_bytes(payload)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="outer_contract"):
        wrapper.LanguageFactorialTrackedSelectionRun(
            data,
            hashlib.sha256(data).hexdigest(),
            payload["replay_signature_sha256"],
            nested.result_bytes,
            nested.result_sha256,
            nested.replay_signature_sha256,
            SOURCE,
            nested.passed,
            1,
        )


def test_outer_aggregate_privacy_rejects_absolute_paths(monkeypatch) -> None:
    nested = fake_selection_run(monkeypatch)
    run = wrapper.compose_tracked_selection(SOURCE, nested)
    payload = json.loads(run.result_bytes)
    payload["evidence_kind"] = "/tmp/private-evidence"
    payload["replay_signature_sha256"] = wrapper._outer_signature(payload)
    data = wrapper._canonical_bytes(payload)
    with pytest.raises(wrapper.LanguageFactorialSelectionError):
        wrapper.LanguageFactorialTrackedSelectionRun(
            data,
            hashlib.sha256(data).hexdigest(),
            payload["replay_signature_sha256"],
            nested.result_bytes,
            nested.result_sha256,
            nested.replay_signature_sha256,
            SOURCE,
            nested.passed,
            1,
        )
    assert wrapper._aggregate_privacy_safe({"status": "/tmp/private"}) is False


def test_writer_creates_private_single_link_without_overwrite(tmp_path: Path) -> None:
    target = tmp_path / "result.json"
    wrapper._write_private_no_replace(target, b"{}\n")
    info = target.lstat()
    assert target.read_bytes() == b"{}\n"
    assert stat.S_ISREG(info.st_mode)
    assert info.st_nlink == 1
    assert stat.S_IMODE(info.st_mode) == 0o600

    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="output_write"):
        wrapper._write_private_no_replace(target, b"changed\n")
    assert target.read_bytes() == b"{}\n"


def test_writer_rejects_symlink_hardlink_and_symlink_parent(tmp_path: Path) -> None:
    user = tmp_path / "user.json"
    user.write_bytes(b"user")
    symlink = tmp_path / "symlink.json"
    symlink.symlink_to(user)
    hardlink = tmp_path / "hardlink.json"
    hardlink.hardlink_to(user)
    for target in (symlink, hardlink):
        with pytest.raises(wrapper.LanguageFactorialSelectionError, match="output_write"):
            wrapper._write_private_no_replace(target, b"result")
    assert user.read_bytes() == b"user"

    real = tmp_path / "real"
    real.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="output_write"):
        wrapper._write_private_no_replace(alias / "result.json", b"result")
    assert not (real / "result.json").exists()


def test_writer_race_preserves_racing_user_file(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "result.json"
    original_link = wrapper.os.link

    def race(source, destination, *, follow_symlinks):
        Path(destination).write_bytes(b"user-race")
        return original_link(source, destination, follow_symlinks=follow_symlinks)

    monkeypatch.setattr(wrapper.os, "link", race)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="output_write"):
        wrapper._write_private_no_replace(target, b"tracked")
    assert target.read_bytes() == b"user-race"


def test_writer_short_write_fails_without_result(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "result.json"
    original_write = wrapper.os.write

    def short(descriptor, data):
        return original_write(descriptor, data[:-1])

    monkeypatch.setattr(wrapper.os, "write", short)
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="output_write"):
        wrapper._write_private_no_replace(target, b"tracked\n")
    assert not target.exists()


def test_exact_owner_exception_writes_once_only_content_free_audit(
    monkeypatch, tmp_path: Path
) -> None:
    result, receipt, failure = redirect_execution_artifacts(monkeypatch, tmp_path)
    monkeypatch.setattr(
        wrapper, "_validate_source_before_research_probe", lambda source: source
    )
    entries: list[str] = []

    def fail_after_entry(_source):
        assert receipt.exists()
        entries.append("entered")
        raise study.LanguageFactorialStudyError("private nested detail")

    monkeypatch.setattr(study, "run_source_bound_selection", fail_after_entry)
    with pytest.raises(
        wrapper.LanguageFactorialSelectionError, match="nested_execution"
    ) as error:
        wrapper.run_tracked_selection(SOURCE)
    assert str(error.value) == "language_factorial_selection:nested_execution"
    assert entries == ["entered"]
    assert not result.exists()
    assert stat.S_IMODE(receipt.stat().st_mode) == 0o600
    assert stat.S_IMODE(failure.stat().st_mode) == 0o600
    receipt_payload = json.loads(receipt.read_bytes())
    failure_payload = json.loads(failure.read_bytes())
    assert receipt_payload["tracked_selection_attempt_count"] == 1
    assert failure_payload["tracked_selection_execution_count"] == 1
    assert failure_payload["failure_stage"] == "nested_execution"
    assert "private nested detail" not in failure.read_text(encoding="ascii")
    assert failure_payload["replay_signature_sha256"] == wrapper._domain_signature(
        failure_payload, wrapper._FAILURE_SIGNATURE_DOMAIN
    )
    with pytest.raises(wrapper.LanguageFactorialSelectionError, match="result_exists"):
        wrapper.run_tracked_selection(SOURCE)
    assert entries == ["entered"]


def test_post_entry_outer_and_publish_errors_leave_failure_stage(
    monkeypatch, tmp_path: Path
) -> None:
    for expected_stage in ("outer_composition", "result_publish"):
        case = tmp_path / expected_stage
        case.mkdir()
        result, _receipt, failure = redirect_execution_artifacts(monkeypatch, case)
        monkeypatch.setattr(
            wrapper, "_validate_source_before_research_probe", lambda source: source
        )
        if expected_stage == "outer_composition":
            monkeypatch.setattr(study, "run_source_bound_selection", lambda _source: object())
        else:
            nested = fake_selection_run(monkeypatch)
            monkeypatch.setattr(study, "run_source_bound_selection", lambda _source: nested)
            original_writer = wrapper._write_private_no_replace

            def reject_result(target, data):
                if target == result:
                    raise wrapper.LanguageFactorialSelectionError(
                        "language_factorial_selection:output_write"
                    )
                return original_writer(target, data)

            monkeypatch.setattr(wrapper, "_write_private_no_replace", reject_result)
        with pytest.raises(wrapper.LanguageFactorialSelectionError, match=expected_stage):
            wrapper.run_tracked_selection(SOURCE)
        payload = json.loads(failure.read_bytes())
        assert payload["failure_stage"] == expected_stage
        monkeypatch.undo()


def test_compose_and_locked_paths_do_not_materialize_final_fixture(monkeypatch) -> None:
    nested = fake_selection_run(monkeypatch)

    class ExplodingFinal:
        def __str__(self):
            raise AssertionError("final path must not materialize")

        def __fspath__(self):
            raise AssertionError("final path must not materialize")

        def __hash__(self):
            raise AssertionError("final path must not be hashed")

        def __eq__(self, _other):
            raise AssertionError("final path must not be compared")

    sentinel = ExplodingFinal()
    monkeypatch.setattr(study, "FINAL_RELATIVE", sentinel)
    monkeypatch.setitem(fixture.PARTITION_PATHS, "final", sentinel)
    source = Path(wrapper.__file__).read_text(encoding="utf-8")
    forbidden_basename = "language_realization_factorial_" + "fi" + "nal.json"
    assert forbidden_basename not in source
    assert all(forbidden_basename not in item for item in wrapper._SOURCE_BOUND_PATHS)
    run = wrapper.compose_tracked_selection(SOURCE, nested)
    payload = json.loads(run.result_bytes)
    assert all(payload[name] == 0 for name in wrapper._FINAL_ZERO_FIELDS)


def test_module_has_no_runtime_external_or_process_imports() -> None:
    source = Path(wrapper.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    for forbidden in (
        "subprocess",
        "requests",
        "httpx",
        "runtime",
        "model_routing",
        "search",
        "onebot",
        "socket",
    ):
        assert forbidden not in imported
    for copied_owner in (
        "def _score_candidate",
        "def _bootstrap_group",
        "GROUP_BOOTSTRAP_SEED",
        "SESSION_BOOTSTRAP_SEED",
        "concise_main =",
        "safe_vs_mimic =",
    ):
        assert copied_owner not in source


def test_fixed_execution_artifacts_remain_absent_after_all_implementation_tests() -> None:
    for relative in (
        wrapper.FIXED_RESULT_RELATIVE,
        wrapper.FIXED_EXECUTION_RECEIPT_RELATIVE,
        wrapper.FIXED_FAILURE_RELATIVE,
    ):
        assert not (wrapper._ROOT / relative).exists()

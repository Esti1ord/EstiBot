from __future__ import annotations

from dataclasses import FrozenInstanceError, fields
import inspect
import os
from pathlib import Path

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v4_development_publication as publication
from qq_hermes_bridge import language_mechanics_v4_study as study


_PUBLISHER_IDENTITY_NAMES = (
    "PUBLISHER_IMPLEMENTATION_COMMIT",
    "PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB",
    "PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB",
    "PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT",
)
_PENDING_PUBLISHER_IDENTITIES = ("0" * 40, "0" * 40, "0" * 40, "0" * 40)
_FROZEN_PUBLISHER_IDENTITIES = ("1" * 40, "2" * 40, "3" * 40, "4" * 40)


def _install_publisher_lifecycle(
    monkeypatch: pytest.MonkeyPatch,
    identities: tuple[object, object, object, object],
) -> None:
    for name, value in zip(_PUBLISHER_IDENTITY_NAMES, identities, strict=True):
        monkeypatch.setattr(publication, name, value)
    monkeypatch.setattr(publication, "FIXED_DEVELOPMENT_AUTHORIZED", False)


def _invented_inputs(directory: Path) -> tuple[bytes, bytes, dict[str, object]]:
    manifest = canonical.signed_payload(study.MANIFEST_DOMAIN, {
        "schema": study.MANIFEST_SCHEMA, "schema_version": 1, "invented": "manifest",
    })
    development = canonical.signed_payload(study.PARTITION_DOMAIN, {
        "schema": study.PARTITION_SCHEMA, "schema_version": 1, "invented": "development",
    })
    manifest_bytes = canonical.canonical_bytes(manifest)
    development_bytes = canonical.canonical_bytes(development)
    manifest_path = directory / publication.MANIFEST_NAME
    development_path = directory / publication.DEVELOPMENT_NAME
    manifest_path.write_bytes(manifest_bytes)
    development_path.write_bytes(development_bytes)
    manifest_path.chmod(0o644)
    development_path.chmod(0o644)
    identities = {
        "manifest": publication._input_identity(manifest_bytes, study.MANIFEST_SCHEMA),
        "development": publication._input_identity(development_bytes, study.PARTITION_SCHEMA),
    }
    return manifest_bytes, development_bytes, identities


def _invented_result(input_identities: dict[str, object]) -> bytes:
    gates = {name: True for name in study.DEVELOPMENT_GATE_ORDER}
    payload = {
        "schema": study.STUDY_RESULT_SCHEMA,
        "schema_version": 1,
        "binding": study.DEVELOPMENT_BINDING,
        "source_commit": publication.EVALUATOR_SOURCE_FREEZE_COMMIT,
        "input_identities": input_identities,
        "development_gate_order": list(study.DEVELOPMENT_GATE_ORDER),
        "development_gates": gates,
        "development_advancement_passed": True,
        "zero_counts": {key: 0 for key in study.ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in study.FALSE_CLAIM_KEYS},
    }
    return canonical.canonical_bytes(canonical.signed_payload(study.RESULT_SIGNATURE_DOMAIN, payload))


def _install_invented_evaluator(
    monkeypatch: pytest.MonkeyPatch,
    manifest_bytes: bytes,
    development_bytes: bytes,
    result_bytes: bytes,
) -> list[tuple[object, object, object, object]]:
    calls: list[tuple[object, object, object, object]] = []
    gates = tuple((name, True) for name in study.DEVELOPMENT_GATE_ORDER)
    mechanics = {
        "development_gate_order": list(study.DEVELOPMENT_GATE_ORDER),
        "development_gates": dict(gates),
        "development_advancement_passed": True,
    }
    evaluation = study.DevelopmentEvaluation(
        True,
        canonical.canonical_bytes(mechanics),
        result_bytes,
        study.DEVELOPMENT_GATE_ORDER,
        gates,
        True,
        2,
    )

    def evaluate(
        actual_manifest: object,
        actual_development: object,
        *,
        binding: object,
        source_commit: object,
    ) -> study.DevelopmentEvaluation:
        calls.append((actual_manifest, actual_development, binding, source_commit))
        assert actual_manifest == manifest_bytes
        assert actual_development == development_bytes
        assert binding == study.DEVELOPMENT_BINDING
        assert source_commit == publication.EVALUATOR_SOURCE_FREEZE_COMMIT
        return evaluation

    monkeypatch.setattr(study, "evaluate_development_bytes", evaluate)

    def validate(
        actual_result: object,
        *,
        manifest_bytes: object,
        development_bytes: object,
        binding: object,
        source_commit: object,
    ) -> dict[str, object]:
        assert actual_result == result_bytes
        assert manifest_bytes == manifest_bytes_expected
        assert development_bytes == development_bytes_expected
        assert binding == study.DEVELOPMENT_BINDING
        assert source_commit == publication.EVALUATOR_SOURCE_FREEZE_COMMIT
        return canonical.validate_canonical_bytes(result_bytes)

    manifest_bytes_expected = manifest_bytes
    development_bytes_expected = development_bytes
    monkeypatch.setattr(study, "validate_result_bytes", validate)
    return calls


def _successful_transaction(
    directory: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    fault: publication._FaultPlan | None = None,
) -> tuple[publication.DevelopmentPublicationOutcome, list[tuple[object, object, object, object]]]:
    manifest_bytes, development_bytes, identities = _invented_inputs(directory)
    result_bytes = _invented_result(identities)
    calls = _install_invented_evaluator(monkeypatch, manifest_bytes, development_bytes, result_bytes)
    outcome = publication._publish_in_directory(
        directory,
        source_commit="b" * 40,
        fault_plan=fault,
    )
    return outcome, calls


def _rebuild_receipt(events: tuple[dict[str, object], ...], source: str) -> bytes:
    result = b""
    for sequence, event in enumerate(events):
        line = publication._event_bytes(
            sequence,
            event["event"],
            source,
            publication._sha256(result.splitlines(keepends=True)[-1]) if result else "0" * 64,
            event["details"],
        )
        result += line
    return result


def test_exact_public_surface_signatures_and_python_binding_boundary() -> None:
    assert publication.__all__ == (
        "LanguageMechanicsV4DevelopmentPublicationError",
        "DevelopmentPublicationOutcome",
        "validate_receipt_bytes",
        "validate_failure_bytes",
        "publish_fixed_development",
        "main",
    )
    outcome_signature = inspect.signature(publication.DevelopmentPublicationOutcome)
    assert list(outcome_signature.parameters) == [
        "status", "source_commit", "receipt_event_count", "receipt_bytes", "result_bytes", "failure_bytes",
    ]
    assert outcome_signature.parameters["result_bytes"].default is None
    assert outcome_signature.parameters["failure_bytes"].default is None
    receipt_signature = inspect.signature(publication.validate_receipt_bytes)
    assert list(receipt_signature.parameters) == ["receipt_bytes", "source_commit", "result_bytes", "failure_bytes"]
    assert receipt_signature.parameters["source_commit"].kind is inspect.Parameter.KEYWORD_ONLY
    assert receipt_signature.parameters["result_bytes"].default is None
    failure_signature = inspect.signature(publication.validate_failure_bytes)
    assert failure_signature.parameters["receipt_bytes"].kind is inspect.Parameter.KEYWORD_ONLY
    assert failure_signature.parameters["source_commit"].default is inspect.Parameter.empty
    assert inspect.signature(publication.publish_fixed_development).parameters["source_commit"].kind is inspect.Parameter.KEYWORD_ONLY
    assert inspect.signature(publication.main).parameters["argv"].default is None
    with pytest.raises(TypeError):
        publication.publish_fixed_development(source_commit="a" * 40, invented_path="x")  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        publication.validate_receipt_bytes(b"x")


def test_identity_maps_are_exact_non_circular_and_subclasses_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    assert tuple(publication._protocol_identities()) == publication.PUBLISHER_PROTOCOL_IDENTITY_KEYS
    assert len(publication.PUBLISHER_PROTOCOL_IDENTITIES) == 14
    assert publication.PUBLISHER_PROTOCOL_IDENTITIES["phase17g_publisher_api_correction_commit"] == "24eabd518a0af31092ae9fb628c14d979f9ef18e"
    assert publication.PUBLISHER_PROTOCOL_IDENTITIES["phase17g_publisher_api_correction_git_blob"] == "76fd072cd0d6ff445c9c6bcde1a66e5c632eafee"
    assert publication.PUBLISHER_PROTOCOL_IDENTITIES["phase17g_publisher_api_correction_check_commit"] == "8fb01ab57cbc576bdec757561d570e18c750bb38"
    assert publication.PUBLISHER_PROTOCOL_IDENTITIES["phase17g_publisher_api_correction_check_git_blob"] == "162c08d7c565825244ea83ff677a249965cbd1ac"
    assert publication.PUBLISHER_PROTOCOL_IDENTITIES["phase17g_publisher_api_correction_anchor_commit"] == "598f62122caa4239c1caf304fe2643f68af8fab5"
    assert publication.PUBLISHER_PROTOCOL_IDENTITIES["phase17g_publisher_api_correction_anchor_git_blob"] == "27c32c6f758bf3f55e2b8797079e49df5a0fbc53"
    assert tuple(publication._evaluator_identities()) == publication.PUBLISHER_EVALUATOR_IDENTITY_KEYS
    assert len(publication.PUBLISHER_EVALUATOR_IDENTITIES) == 7
    assert publication.EVALUATOR_SOURCE_FREEZE_COMMIT == "8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd"

    class ForgedMap(dict):
        pass

    monkeypatch.setattr(publication, "PUBLISHER_PROTOCOL_IDENTITIES", ForgedMap(publication._EXPECTED_PROTOCOL_IDENTITIES))
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:source$"):
        publication._protocol_identities()

    mutations: list[dict[str, str]] = []
    missing = dict(publication._EXPECTED_PROTOCOL_IDENTITIES)
    missing.pop("phase17g_publisher_api_correction_commit")
    mutations.append(missing)
    extra = dict(publication._EXPECTED_PROTOCOL_IDENTITIES)
    extra["invented_extra"] = "a" * 40
    mutations.append(extra)
    swapped = dict(publication._EXPECTED_PROTOCOL_IDENTITIES)
    swapped["phase17g_publisher_api_correction_commit"], swapped["phase17g_publisher_api_correction_git_blob"] = (
        swapped["phase17g_publisher_api_correction_git_blob"], swapped["phase17g_publisher_api_correction_commit"],
    )
    mutations.append(swapped)
    for key, value in (
        ("phase17g_publisher_api_correction_git_blob", "a" * 40),
        ("phase17g_publisher_api_correction_check_git_blob", "b" * 40),
        ("phase17g_publisher_api_correction_anchor_git_blob", "C" * 40),
    ):
        mutation = dict(publication._EXPECTED_PROTOCOL_IDENTITIES)
        mutation[key] = value
        mutations.append(mutation)
    for mutation in mutations:
        with monkeypatch.context() as current:
            current.setattr(publication, "PUBLISHER_PROTOCOL_IDENTITIES", mutation)
            with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:source$"):
                publication._protocol_identities()


def test_pending_mixed_malformed_source_states_stop_before_path_or_evaluator(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden_path(*args: object, **kwargs: object) -> object:
        raise AssertionError("path constructed")

    monkeypatch.setattr(publication, "Path", forbidden_path)
    monkeypatch.setattr(study, "evaluate_development_bytes", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("called")))
    states = (
        ("0" * 40, "0" * 40, "0" * 40, "0" * 40),
        ("1" * 40, "0" * 40, "0" * 40, "0" * 40),
        ("1" * 40, "2" * 40, "3" * 40, "Z" * 40),
    )
    for state in states:
        with monkeypatch.context() as current:
            current.setattr(publication, "Path", forbidden_path)
            current.setattr(study, "evaluate_development_bytes", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("called")))
            _install_publisher_lifecycle(current, state)
            with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:source$"):
                publication.publish_fixed_development(source_commit="a" * 40)
    with monkeypatch.context() as current:
        _install_publisher_lifecycle(current, _FROZEN_PUBLISHER_IDENTITIES)
        assert publication._publisher_ready() is True


def test_cli_streams_shape_help_and_pending_inertness(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert publication.main([]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "study_v4_publication:cli\n"
    assert publication.main(["--help"]) == 0
    captured = capsys.readouterr()
    assert captured.out == publication._USAGE
    assert captured.err == ""
    assert publication.main(["--execute", "--source-commit", "A" * 40]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "study_v4_publication:source\n"
    with monkeypatch.context() as current:
        _install_publisher_lifecycle(current, _PENDING_PUBLISHER_IDENTITIES)
        current.setattr(publication, "Path", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("fixed Path constructed")))
        current.setattr(study, "evaluate_development_bytes", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("evaluator called")))
        assert publication.main(["--execute", "--source-commit", "a" * 40]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "study_v4_publication:source\n"

    class SequenceSubclass(list[str]):
        pass

    assert publication.main(SequenceSubclass(["--help"])) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "study_v4_publication:cli\n"


def test_cli_success_and_failure_status_streams(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    class Outcome:
        def __init__(self, status: str) -> None:
            self.status = status

    _install_publisher_lifecycle(monkeypatch, _FROZEN_PUBLISHER_IDENTITIES)
    monkeypatch.setattr(publication, "publish_fixed_development", lambda *, source_commit: Outcome("development_publication_passed"))
    assert publication.main(["--execute", "--source-commit", "a" * 40]) == 0
    captured = capsys.readouterr()
    assert captured.out == "development_publication_passed\n" and captured.err == ""
    monkeypatch.setattr(publication, "publish_fixed_development", lambda *, source_commit: Outcome("development_publication_failed_receipt_incomplete"))
    assert publication.main(["--execute", "--source-commit", "a" * 40]) == 2
    captured = capsys.readouterr()
    assert captured.out == "development_publication_failed_receipt_incomplete\n" and captured.err == ""


def test_success_receipt_actual_result_binding_outcome_repr_and_second_call(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    outcome, calls = _successful_transaction(tmp_path, monkeypatch)
    assert outcome.status == "development_publication_passed"
    assert outcome.receipt_event_count == 4
    assert len(calls) == 1
    assert [event["event"] for event in publication.validate_receipt_bytes(outcome.receipt_bytes, source_commit="b" * 40, result_bytes=outcome.result_bytes)] == list(publication.EVENT_SUCCESS_ORDER)
    assert [item.name for item in fields(outcome)] == ["status", "source_commit", "receipt_event_count", "receipt_bytes", "result_bytes", "failure_bytes"]
    rendered = repr(outcome)
    assert "receipt_bytes" not in rendered and "result_bytes" not in rendered and "failure_bytes" not in rendered
    with pytest.raises(FrozenInstanceError):
        outcome.status = "x"  # type: ignore[misc]
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
        publication.validate_receipt_bytes(outcome.receipt_bytes, source_commit="b" * 40)
    different = _invented_result({"manifest": {}, "development": {}})
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
        publication.validate_receipt_bytes(outcome.receipt_bytes, source_commit="b" * 40, result_bytes=different)
    lines = outcome.receipt_bytes.splitlines(keepends=True)
    for malformed in (b"".join(lines[:-1]), outcome.receipt_bytes + lines[0], b"".join((lines[0], lines[2], lines[1], lines[3]))):
        with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
            publication.validate_receipt_bytes(malformed, source_commit="b" * 40, result_bytes=outcome.result_bytes)

    monkeypatch.setattr(study, "evaluate_development_bytes", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("second call evaluated")))
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:output$"):
        publication._publish_in_directory(tmp_path, source_commit="b" * 40)


def test_coherently_resigned_receipt_governance_mutation_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    outcome, _ = _successful_transaction(tmp_path, monkeypatch)
    events = publication.validate_receipt_bytes(outcome.receipt_bytes, source_commit="b" * 40, result_bytes=outcome.result_bytes)
    mutated = [dict(event) for event in events]
    first_details = dict(mutated[0]["details"])
    first_details["protocol_identities_sha256"] = "0" * 64
    mutated[0]["details"] = first_details
    rebuilt = _rebuild_receipt(tuple(mutated), "b" * 40)
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
        publication.validate_receipt_bytes(rebuilt, source_commit="b" * 40, result_bytes=outcome.result_bytes)


@pytest.mark.parametrize("event_index", (1, 2))
def test_success_prefix_cannot_pre_report_result_operations(
    event_index: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outcome, _ = _successful_transaction(tmp_path, monkeypatch)
    events = list(publication.validate_receipt_bytes(
        outcome.receipt_bytes,
        source_commit="b" * 40,
        result_bytes=outcome.result_bytes,
    ))
    mutated = [dict(event) for event in events]
    for index in range(event_index, 3):
        details = dict(mutated[index]["details"])
        counts = dict(details["operation_counts"])
        counts["result_create_calls"] = 1
        details["operation_counts"] = counts
        mutated[index]["details"] = details
    rebuilt = _rebuild_receipt(tuple(mutated), "b" * 40)
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
        publication.validate_receipt_bytes(rebuilt, source_commit="b" * 40, result_bytes=outcome.result_bytes)


def test_publisher_calls_full_evaluator_result_replay_validation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest_bytes, development_bytes, identities = _invented_inputs(tmp_path)
    result_bytes = _invented_result(identities)
    _install_invented_evaluator(monkeypatch, manifest_bytes, development_bytes, result_bytes)
    calls: list[tuple[object, object, object, object, object]] = []

    def reject(
        actual_result: object,
        *,
        manifest_bytes: object,
        development_bytes: object,
        binding: object,
        source_commit: object,
    ) -> dict[str, object]:
        calls.append((actual_result, manifest_bytes, development_bytes, binding, source_commit))
        raise study.LanguageMechanicsV4StudyError("study_v4:result_schema")

    monkeypatch.setattr(study, "validate_result_bytes", reject)
    outcome = publication._publish_in_directory(tmp_path, source_commit="b" * 40)
    assert len(calls) == 1
    assert outcome.status == "development_publication_failed"
    assert outcome.failure_bytes is not None


def test_input_identity_fault_records_exact_stage_and_counts(tmp_path: Path) -> None:
    _invented_inputs(tmp_path)
    outcome = publication._publish_in_directory(
        tmp_path,
        source_commit="a" * 40,
        fault_plan=publication._FaultPlan("input_identity"),
    )
    assert outcome.failure_bytes is not None
    failure = publication.validate_failure_bytes(
        outcome.failure_bytes,
        receipt_bytes=outcome.receipt_bytes,
        source_commit="a" * 40,
    )
    assert failure["failure_stage"] == "input_identity"
    counts = failure["operation_counts"]
    assert counts["manifest_decode_calls"] == 0
    assert counts["development_decode_calls"] == 0


def test_parent_directory_open_is_bound_to_lstat_inode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    intended = tmp_path / "intended"
    alternate = tmp_path / "alternate"
    intended.mkdir()
    alternate.mkdir()
    _invented_inputs(intended)
    _invented_inputs(alternate)
    original_open = publication.os.open
    redirected = False

    def opened(path: object, flags: int, *args: object, **kwargs: object) -> int:
        nonlocal redirected
        if not redirected and path == intended:
            redirected = True
            return original_open(alternate, flags, *args, **kwargs)
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(publication.os, "open", opened)
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:output$"):
        publication._publish_in_directory(intended, source_commit="a" * 40)
    assert not (alternate / publication.RECEIPT_NAME).exists()


def test_receipt_readback_is_bound_to_writer_inode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _invented_inputs(tmp_path)
    original_read = publication._read_regular
    replaced = False

    def read(parent_fd: int, name: str, maximum: int) -> tuple[bytes, os.stat_result]:
        nonlocal replaced
        if name == publication.RECEIPT_NAME and not replaced:
            replaced = True
            receipt_path = tmp_path / publication.RECEIPT_NAME
            data = receipt_path.read_bytes()
            receipt_path.unlink()
            receipt_path.write_bytes(data)
            receipt_path.chmod(0o644)
        return original_read(parent_fd, name, maximum)

    monkeypatch.setattr(publication, "_read_regular", read)
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
        publication._publish_in_directory(tmp_path, source_commit="a" * 40)
    assert not (tmp_path / publication.FAILURE_NAME).exists()


def test_failure_append_reopen_is_bound_to_original_receipt_inode(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _invented_inputs(tmp_path)
    monkeypatch.setattr(
        study,
        "evaluate_development_bytes",
        lambda *args, **kwargs: (_ for _ in ()).throw(study.LanguageMechanicsV4StudyError("study_v4:type")),
    )
    original_open = publication.os.open
    original_close = publication.os.close
    receipt_opens = 0
    held_fds: list[int] = []

    def opened(path: object, flags: int, *args: object, **kwargs: object) -> int:
        nonlocal receipt_opens
        if path == publication.RECEIPT_NAME:
            receipt_opens += 1
            if flags & os.O_APPEND and not flags & os.O_CREAT:
                receipt_path = tmp_path / publication.RECEIPT_NAME
                data = receipt_path.read_bytes()
                held_fds.append(original_open(receipt_path, os.O_RDONLY))
                receipt_path.unlink()
                receipt_path.write_bytes(data)
                receipt_path.chmod(0o644)
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(publication.os, "open", opened)
    try:
        outcome = publication._publish_in_directory(tmp_path, source_commit="a" * 40)
    finally:
        for fd in held_fds:
            original_close(fd)
    assert outcome.status == "development_publication_failed_receipt_incomplete"
    assert outcome.receipt_event_count == 1
    assert outcome.failure_bytes is not None
    assert len((tmp_path / publication.RECEIPT_NAME).read_bytes().splitlines()) == 1


def test_result_commit_append_has_explicit_fault_seam(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    original_create = publication._create_file

    def create(
        parent_fd: int,
        name: str,
        data: bytes,
        role: str,
        fault: publication._FaultPlan | None,
        counts: dict[str, int] | None = None,
    ) -> tuple[bytes, os.stat_result]:
        if role == "failure":
            raise OSError
        return original_create(parent_fd, name, data, role, fault, counts)

    monkeypatch.setattr(publication, "_create_file", create)
    outcome, _ = _successful_transaction(
        tmp_path,
        monkeypatch,
        fault=publication._FaultPlan("result_receipt_append"),
    )
    assert outcome.status == "development_publication_failed_receipt_incomplete"
    assert outcome.receipt_event_count == 3
    assert outcome.result_bytes is not None


def test_post_terminal_close_error_does_not_reverse_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    original_open = publication.os.open
    original_close = publication.os.close
    receipt_fd: int | None = None
    injected = False

    def opened(path: object, flags: int, *args: object, **kwargs: object) -> int:
        nonlocal receipt_fd
        fd = original_open(path, flags, *args, **kwargs)
        if path == publication.RECEIPT_NAME and flags & os.O_CREAT:
            receipt_fd = fd
        return fd

    def closed(fd: int) -> None:
        nonlocal injected
        if fd == receipt_fd and not injected:
            receipt_path = tmp_path / publication.RECEIPT_NAME
            if receipt_path.exists() and len(receipt_path.read_bytes().splitlines()) == 4:
                injected = True
                original_close(fd)
                raise OSError
        original_close(fd)

    monkeypatch.setattr(publication.os, "open", opened)
    monkeypatch.setattr(publication.os, "close", closed)
    outcome, _ = _successful_transaction(tmp_path, monkeypatch)
    assert injected is True
    assert outcome.status == "development_publication_passed"


def test_terminal_failure_binds_actual_failure_and_prefix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _invented_inputs(tmp_path)

    def fail(*args: object, **kwargs: object) -> object:
        raise study.LanguageMechanicsV4StudyError("study_v4:type")

    monkeypatch.setattr(study, "evaluate_development_bytes", fail)
    outcome = publication._publish_in_directory(tmp_path, source_commit="c" * 40)
    assert outcome.status == "development_publication_failed"
    assert outcome.result_bytes is None and outcome.failure_bytes is not None
    events = publication.validate_receipt_bytes(outcome.receipt_bytes, source_commit="c" * 40, failure_bytes=outcome.failure_bytes)
    assert [event["event"] for event in events] == ["attempt_started", "failure_committed"]
    failure = publication.validate_failure_bytes(outcome.failure_bytes, receipt_bytes=outcome.receipt_bytes, source_commit="c" * 40)
    assert failure["failure_stage"] == "evaluation"
    mutated = bytearray(outcome.failure_bytes)
    mutated[-2] = ord(" ")
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:failure$"):
        publication.validate_failure_bytes(bytes(mutated), receipt_bytes=outcome.receipt_bytes, source_commit="c" * 40)


def test_terminal_failure_cannot_coherently_claim_unperformed_result_operation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _invented_inputs(tmp_path)
    monkeypatch.setattr(
        study,
        "evaluate_development_bytes",
        lambda *args, **kwargs: (_ for _ in ()).throw(study.LanguageMechanicsV4StudyError("study_v4:type")),
    )
    outcome = publication._publish_in_directory(tmp_path, source_commit="c" * 40)
    assert outcome.failure_bytes is not None
    failure = canonical.validate_canonical_bytes(outcome.failure_bytes)
    failure_unsigned = {key: value for key, value in failure.items() if key != canonical.SIGNATURE_FIELD}
    failure_counts = dict(failure_unsigned["operation_counts"])
    failure_counts["result_create_calls"] = 1
    failure_unsigned["operation_counts"] = failure_counts
    forged_failure = canonical.canonical_bytes(canonical.signed_payload(publication.FAILURE_SIGNATURE_DOMAIN, failure_unsigned))
    events = list(publication._parse_receipt(
        outcome.receipt_bytes,
        "c" * 40,
        require_terminal=True,
        error_code="study_v4_publication:receipt",
    ))
    terminal = dict(events[-1])
    details = dict(terminal["details"])
    details["operation_counts"] = failure_counts
    details["failure_identity"] = publication._artifact_identity(forged_failure, result=False)
    terminal["details"] = details
    events[-1] = terminal
    forged_receipt = _rebuild_receipt(tuple(events), "c" * 40)
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:failure$"):
        publication.validate_failure_bytes(
            forged_failure,
            receipt_bytes=forged_receipt,
            source_commit="c" * 40,
        )


def test_failed_input_open_does_not_pre_report_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _invented_inputs(tmp_path)
    original_open = publication.os.open

    def opened(path: object, flags: int, *args: object, **kwargs: object) -> int:
        if path == publication.MANIFEST_NAME:
            raise OSError
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(publication.os, "open", opened)
    outcome = publication._publish_in_directory(tmp_path, source_commit="c" * 40)
    assert outcome.failure_bytes is not None
    failure = publication.validate_failure_bytes(
        outcome.failure_bytes,
        receipt_bytes=outcome.receipt_bytes,
        source_commit="c" * 40,
    )
    counts = failure["operation_counts"]
    assert counts["manifest_open_calls"] == 0
    assert counts["manifest_read_calls"] == 0
    assert counts["development_open_calls"] == 0


def test_receipt_incomplete_preserves_actual_prefix_and_failure_bytes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _invented_inputs(tmp_path)
    monkeypatch.setattr(study, "evaluate_development_bytes", lambda *args, **kwargs: (_ for _ in ()).throw(study.LanguageMechanicsV4StudyError("study_v4:type")))
    outcome = publication._publish_in_directory(
        tmp_path,
        source_commit="d" * 40,
        fault_plan=publication._FaultPlan("failure_receipt_append"),
    )
    assert outcome.status == "development_publication_failed_receipt_incomplete"
    assert outcome.receipt_event_count == 1
    assert outcome.failure_bytes is not None
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
        publication.validate_receipt_bytes(outcome.receipt_bytes, source_commit="d" * 40, failure_bytes=outcome.failure_bytes)


def test_incomplete_result_requires_actual_identity_binding(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    outcome, _ = _successful_transaction(tmp_path, monkeypatch)
    prefix = b"".join(outcome.receipt_bytes.splitlines(keepends=True)[:3])
    retained = publication.DevelopmentPublicationOutcome(
        "development_publication_failed_receipt_incomplete", "b" * 40, 3, prefix, outcome.result_bytes,
    )
    assert retained.result_bytes == outcome.result_bytes
    different = _invented_result({"manifest": {}, "development": {}})
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
        publication.DevelopmentPublicationOutcome(
            "development_publication_failed_receipt_incomplete", "b" * 40, 3, prefix, different,
        )


def test_partial_result_is_not_exposed_when_failure_preservation_stops(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_create = publication._create_file

    def create(
        parent_fd: int,
        name: str,
        data: bytes,
        role: str,
        fault: publication._FaultPlan | None,
        counts: dict[str, int] | None = None,
    ) -> tuple[bytes, os.stat_result]:
        if role == "failure":
            raise OSError
        return original_create(parent_fd, name, data, role, fault, counts)

    monkeypatch.setattr(publication, "_create_file", create)
    outcome, _ = _successful_transaction(
        tmp_path,
        monkeypatch,
        fault=publication._FaultPlan("result_write", "zero"),
    )
    assert outcome.status == "development_publication_failed_receipt_incomplete"
    assert outcome.result_bytes is None
    assert outcome.failure_bytes is None


def test_verified_result_is_exposed_only_after_target_validation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_append = publication._append_event
    original_create = publication._create_file

    def append(
        parent_fd: int,
        receipt_fd: int,
        prefix: bytes,
        source: str,
        event: str,
        details: dict[str, object],
        fault: publication._FaultPlan | None,
    ) -> bytes:
        if event == "result_committed":
            raise OSError
        return original_append(parent_fd, receipt_fd, prefix, source, event, details, fault)

    def create(
        parent_fd: int,
        name: str,
        data: bytes,
        role: str,
        fault: publication._FaultPlan | None,
        counts: dict[str, int] | None = None,
    ) -> tuple[bytes, os.stat_result]:
        if role == "failure":
            raise OSError
        return original_create(parent_fd, name, data, role, fault, counts)

    monkeypatch.setattr(publication, "_append_event", append)
    monkeypatch.setattr(publication, "_create_file", create)
    outcome, _ = _successful_transaction(tmp_path, monkeypatch)
    assert outcome.status == "development_publication_failed_receipt_incomplete"
    assert outcome.receipt_event_count == 3
    assert outcome.result_bytes is not None
    assert outcome.failure_bytes is None


@pytest.mark.parametrize("stage", ("result_create", "result_write", "result_fsync", "result_readback", "result_validation"))
def test_result_failure_stages_are_retained(stage: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    outcome, calls = _successful_transaction(tmp_path, monkeypatch, fault=publication._FaultPlan(stage))
    assert len(calls) == 1
    assert outcome.status in ("development_publication_failed", "development_publication_failed_receipt_incomplete")
    if outcome.status == "development_publication_failed":
        assert outcome.failure_bytes is not None
        failure = publication.validate_failure_bytes(outcome.failure_bytes, receipt_bytes=outcome.receipt_bytes, source_commit="b" * 40)
        expected = "result_readback" if stage == "result_readback" else stage
        assert failure["failure_stage"] == expected


@pytest.mark.parametrize("behavior", ("short_once", "eintr_once"))
def test_exact_writer_handles_short_and_interrupted_writes(behavior: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    outcome, _ = _successful_transaction(tmp_path, monkeypatch, fault=publication._FaultPlan("result_write", behavior))
    assert outcome.status == "development_publication_passed"


def test_zero_write_fails_without_retrying_transaction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    outcome, _ = _successful_transaction(tmp_path, monkeypatch, fault=publication._FaultPlan("result_write", "zero"))
    assert outcome.status in ("development_publication_failed", "development_publication_failed_receipt_incomplete")


def test_receipt_create_failure_has_no_incomplete_outcome(tmp_path: Path) -> None:
    _invented_inputs(tmp_path)
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:receipt$"):
        publication._publish_in_directory(
            tmp_path,
            source_commit="f" * 40,
            fault_plan=publication._FaultPlan("receipt_create"),
        )
    assert not (tmp_path / publication.RESULT_NAME).exists()
    assert not (tmp_path / publication.FAILURE_NAME).exists()


def test_output_symlink_and_hardlink_inputs_fail_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target, target_is_directory=True)
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:output$"):
        publication._publish_in_directory(link, source_commit="e" * 40)

    manifest_bytes, _, _ = _invented_inputs(target)
    duplicate = target / "invented_duplicate"
    os.link(target / publication.MANIFEST_NAME, duplicate)
    assert manifest_bytes
    outcome = publication._publish_in_directory(target, source_commit="e" * 40)
    assert outcome.status == "development_publication_failed"
    assert outcome.failure_bytes is not None
    failure = publication.validate_failure_bytes(outcome.failure_bytes, receipt_bytes=outcome.receipt_bytes, source_commit="e" * 40)
    assert failure["failure_stage"] == "input_read"


def test_source_first_validator_and_outcome_errors_hide_bytes() -> None:
    class SourceSubclass(str):
        pass

    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:source$"):
        publication.validate_receipt_bytes(object(), source_commit=SourceSubclass("a" * 40), result_bytes=object())
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:source$"):
        publication.validate_failure_bytes(object(), receipt_bytes=object(), source_commit="A" * 40)
    with pytest.raises(publication.LanguageMechanicsV4DevelopmentPublicationError, match=r"^study_v4_publication:source$") as captured:
        publication.DevelopmentPublicationOutcome("invented", "A" * 40, 0, b"invented sensitive bytes")
    assert "invented sensitive bytes" not in str(captured.value)

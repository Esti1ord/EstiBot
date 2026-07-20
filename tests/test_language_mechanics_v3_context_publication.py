from __future__ import annotations

from copy import deepcopy
import inspect
import os
from pathlib import Path

import pytest

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v3_context_publication as publication
from qq_hermes_bridge import language_mechanics_v3_context_study as study


SOURCE = "3" * 40
RESULT_BYTES = b'{"invented":true}\n'


def _install_result_validator(monkeypatch: pytest.MonkeyPatch, *, source: str = SOURCE) -> None:
    def validate(
        data: object,
        *,
        expected_binding: object | None = None,
        expected_canonical_bytes: object | None = None,
    ) -> dict[str, object]:
        if data != RESULT_BYTES:
            raise study.LanguageMechanicsV3ContextStudyError("study_v3_context:result_schema")
        if expected_binding not in {None, study.DEVELOPMENT_BINDING}:
            raise study.LanguageMechanicsV3ContextStudyError("study_v3_context:binding")
        if expected_canonical_bytes is not None and expected_canonical_bytes != RESULT_BYTES:
            raise study.LanguageMechanicsV3ContextStudyError("study_v3_context:result_replay")
        return {
            "source_commit": source,
            canonical.SIGNATURE_FIELD: "4" * 64,
            "development_gates": {name: True for name in study.DEVELOPMENT_GATE_ORDER},
        }

    monkeypatch.setattr(study, "validate_result_bytes", validate)


def _publish(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    fault_stage: str | None = None,
    factory=None,
) -> publication.PublicationOutcome:
    _install_result_validator(monkeypatch)
    return publication._publish_in_directory(
        tmp_path,
        source_commit=SOURCE,
        result_source_commit=SOURCE,
        result_factory=(lambda _parent_fd: RESULT_BYTES) if factory is None else factory,
        fault_stage=fault_stage,
    )


def test_protocol_constants_public_api_and_fixed_entry_locked() -> None:
    assert publication.PHASE17D_PUBLICATION_PROTOCOL_COMMIT == "8159d2269dc6625384a19b1d8af90219e1609ab9"
    assert publication.PHASE17D_PUBLICATION_PROTOCOL_GIT_BLOB == "358a38f84aa2c5486889221c138a5444c7582f93"
    assert publication.PHASE17D_PUBLICATION_PROTOCOL_ANCHOR_COMMIT == "99aa95173360ee7fb32af2eb2374c92b546854aa"
    assert publication.PHASE17D_PURE_EVALUATOR_FREEZE_COMMIT == "7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954"
    assert publication.PHASE17D_SPENT_EVALUATOR_SOURCE_COMMIT == "b445b1b2665f7b6d28c924e8bf47b585490ead39"
    assert publication._implementation_ready() is False
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="anchor_unpinned"):
        publication.publish_fixed_development(source_commit=SOURCE)


def test_temporary_success_is_exact_four_event_no_replace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outcome = _publish(tmp_path, monkeypatch)
    assert outcome.status == "development_publication_passed"
    assert outcome.source_commit == SOURCE
    assert outcome.receipt_event_count == 4
    assert outcome.result_bytes == RESULT_BYTES
    assert outcome.failure_bytes is None
    receipt = (tmp_path / publication.RECEIPT_NAME).read_bytes()
    result = (tmp_path / publication.RESULT_NAME).read_bytes()
    assert receipt == outcome.receipt_bytes
    assert result == RESULT_BYTES
    assert not (tmp_path / publication.FAILURE_NAME).exists()
    events = publication.validate_receipt_bytes(receipt)
    assert [event["event"] for event in events] == list(publication.EVENT_ORDER)
    assert all(event["source_commit"] == SOURCE for event in events)
    assert events[-1]["details"]["observed_mode"] == 0o644
    assert events[-1]["details"]["observed_link_count"] == 1
    operation_counts = events[1]["details"]["operation_counts"]
    assert operation_counts["evaluation_count"] == 1
    assert operation_counts["internal_core_evaluation_count"] == 2

    calls: list[int] = []
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="output_state"):
        publication._publish_in_directory(
            tmp_path,
            source_commit=SOURCE,
            result_source_commit=SOURCE,
            result_factory=lambda _parent_fd: calls.append(1) or RESULT_BYTES,
        )
    assert calls == []


def test_attempt_receipt_is_durable_before_result_factory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_result_validator(monkeypatch)
    observed: list[str] = []

    def factory(_parent_fd: int) -> bytes:
        receipt = (tmp_path / publication.RECEIPT_NAME).read_bytes()
        events = publication._validate_receipt_bytes(receipt, require_terminal=False)
        observed.extend(event["event"] for event in events)
        assert not (tmp_path / publication.RESULT_NAME).exists()
        assert not (tmp_path / publication.FAILURE_NAME).exists()
        return RESULT_BYTES

    outcome = publication._publish_in_directory(
        tmp_path,
        source_commit=SOURCE,
        result_source_commit=SOURCE,
        result_factory=factory,
    )
    assert outcome.status == "development_publication_passed"
    assert observed == ["attempt_started"]


def test_evaluation_failure_retains_failure_terminal(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(_parent_fd: int) -> bytes:
        raise RuntimeError("private detail")

    outcome = _publish(tmp_path, monkeypatch, factory=broken)
    assert outcome.status == "development_publication_failed"
    assert outcome.result_bytes is None
    assert outcome.failure_bytes is not None
    assert not (tmp_path / publication.RESULT_NAME).exists()
    failure = publication.validate_failure_bytes((tmp_path / publication.FAILURE_NAME).read_bytes())
    assert failure["failure_stage"] == "evaluation"
    assert "private detail" not in outcome.failure_bytes.decode("utf-8")
    events = publication.validate_receipt_bytes((tmp_path / publication.RECEIPT_NAME).read_bytes())
    assert [event["event"] for event in events] == ["attempt_started", "failure_committed"]


@pytest.mark.parametrize("fault_stage", ("result_create", "result_write", "result_fsync", "result_readback", "result_validation"))
def test_result_faults_are_retained_without_cleanup(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault_stage: str,
) -> None:
    outcome = _publish(tmp_path, monkeypatch, fault_stage=fault_stage)
    assert outcome.status == "development_publication_failed"
    assert (tmp_path / publication.RECEIPT_NAME).exists()
    assert (tmp_path / publication.FAILURE_NAME).exists()
    failure = publication.validate_failure_bytes((tmp_path / publication.FAILURE_NAME).read_bytes())
    assert failure["failure_stage"] == fault_stage
    result_exists = (tmp_path / publication.RESULT_NAME).exists()
    if fault_stage == "result_create":
        assert result_exists is False
        assert failure["result_target_state"] == "absent"
    else:
        assert result_exists is True
        assert failure["result_target_state"] in {"partial", "committed_without_receipt"}
    assert publication.validate_receipt_bytes((tmp_path / publication.RECEIPT_NAME).read_bytes())[-1]["event"] == "failure_committed"


@pytest.mark.parametrize("fault_stage", ("receipt_append_1", "receipt_fsync_1", "receipt_append_2", "receipt_fsync_2"))
def test_receipt_faults_preserve_attempt_and_failure_artifact(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault_stage: str,
) -> None:
    outcome = _publish(tmp_path, monkeypatch, fault_stage=fault_stage)
    expected_status = (
        "development_publication_failed_receipt_incomplete"
        if "fsync" in fault_stage
        else "development_publication_failed"
    )
    assert outcome.status == expected_status
    assert (tmp_path / publication.FAILURE_NAME).exists()
    receipt = (tmp_path / publication.RECEIPT_NAME).read_bytes()
    if "fsync" in fault_stage:
        with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="receipt"):
            publication.validate_receipt_bytes(receipt)
    else:
        events = publication.validate_receipt_bytes(receipt)
        assert events[0]["event"] == "attempt_started"
        assert events[-1]["event"] == "failure_committed"


def test_receipt_create_fault_starts_no_attempt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_result_validator(monkeypatch)
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError):
        publication._publish_in_directory(
            tmp_path,
            source_commit=SOURCE,
            result_source_commit=SOURCE,
            result_factory=lambda _parent_fd: RESULT_BYTES,
            fault_stage="receipt_create",
        )
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("name", (publication.RECEIPT_NAME, publication.RESULT_NAME, publication.FAILURE_NAME))
def test_preexisting_target_blocks_before_evaluation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
) -> None:
    (tmp_path / name).write_bytes(b"occupied")
    calls: list[int] = []
    _install_result_validator(monkeypatch)
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="output_state"):
        publication._publish_in_directory(
            tmp_path,
            source_commit=SOURCE,
            result_source_commit=SOURCE,
            result_factory=lambda _parent_fd: calls.append(1) or RESULT_BYTES,
        )
    assert calls == []


def test_failure_create_and_failure_receipt_faults_remain_visible(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outcome = _publish(tmp_path, monkeypatch, fault_stage="failure_create", factory=lambda _parent_fd: (_ for _ in ()).throw(RuntimeError()))
    assert outcome.status == "development_publication_failed"
    assert outcome.failure_bytes is None
    assert not (tmp_path / publication.FAILURE_NAME).exists()
    prefix = (tmp_path / publication.RECEIPT_NAME).read_bytes()
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="receipt"):
        publication.validate_receipt_bytes(prefix)

    other = tmp_path / "other"
    other.mkdir()
    outcome = _publish(other, monkeypatch, fault_stage="failure_receipt_append", factory=lambda _parent_fd: (_ for _ in ()).throw(RuntimeError()))
    assert outcome.status == "development_publication_failed_receipt_incomplete"
    assert (other / publication.FAILURE_NAME).exists()
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="receipt"):
        publication.validate_receipt_bytes((other / publication.RECEIPT_NAME).read_bytes())


def _resign_event(event: dict[str, object]) -> bytes:
    unsigned = {key: value for key, value in event.items() if key not in {"event_sha256", "event_signature"}}
    with_hash = {**unsigned, "event_sha256": publication._sha256(canonical.canonical_bytes(unsigned))}
    return canonical.canonical_bytes(
        canonical.signed_payload(
            publication.RECEIPT_SIGNATURE_DOMAIN,
            with_hash,
            signature_field="event_signature",
        )
    )


def test_receipt_mutation_truncation_reorder_and_post_terminal_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outcome = _publish(tmp_path, monkeypatch)
    lines = outcome.receipt_bytes.splitlines(keepends=True)
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="receipt"):
        publication.validate_receipt_bytes(b"".join(lines[:-1]))
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="receipt"):
        publication.validate_receipt_bytes(b"".join((lines[0], lines[2], lines[1], lines[3])))
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="receipt"):
        publication.validate_receipt_bytes(outcome.receipt_bytes + lines[-1])

    first = publication._parse_event(lines[0])
    mutated = deepcopy(first)
    mutated["details"]["target_absence"]["result"] = False
    bad_first = _resign_event(mutated)
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="receipt"):
        publication._validate_receipt_bytes(bad_first, require_terminal=False)


def test_failure_mutation_and_source_labels_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outcome = _publish(tmp_path, monkeypatch, factory=lambda _parent_fd: (_ for _ in ()).throw(RuntimeError()))
    assert outcome.failure_bytes is not None
    failure = publication.validate_failure_bytes(outcome.failure_bytes)
    mutated = deepcopy(failure)
    mutated["operation_counts"]["selection_operation_count"] = 1
    resigned = canonical.canonical_bytes(canonical.signed_payload(publication.FAILURE_SIGNATURE_DOMAIN, mutated))
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="failure"):
        publication.validate_failure_bytes(resigned)

    class Text(str):
        pass

    for invalid in ("A" * 40, "3" * 39, "g" * 40, Text(SOURCE), None):
        with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="source_identity"):
            publication._source_commit(invalid)


def test_output_directory_symlink_and_invalid_callback_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target, target_is_directory=True)
    _install_result_validator(monkeypatch)
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="filesystem"):
        publication._publish_in_directory(
            link,
            source_commit=SOURCE,
            result_source_commit=SOURCE,
            result_factory=lambda _parent_fd: RESULT_BYTES,
        )
    with pytest.raises(publication.LanguageMechanicsV3ContextPublicationError, match="type"):
        publication._publish_in_directory(
            target,
            source_commit=SOURCE,
            result_source_commit=SOURCE,
            result_factory=object(),
        )


def test_static_public_owner_has_no_future_runtime_or_path_override() -> None:
    source = inspect.getsource(publication)
    forbidden = (
        "language_mechanics_v3_selection.json",
        "language_mechanics_v3_final.json",
        "subprocess",
        "requests",
        "httpx",
        "qq_hermes_bridge.runtime",
        "qq_hermes_bridge.search",
        "study.load_development_bytes",
        "study.evaluate_development_files",
        "--output",
        "--retry",
        "--force",
        "--fault",
    )
    assert all(item not in source for item in forbidden)
    assert publication.main([]) == 2
    assert publication.main(["--execute", "--source-commit", SOURCE]) == 2

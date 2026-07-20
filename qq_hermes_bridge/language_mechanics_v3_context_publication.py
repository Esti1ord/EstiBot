"""Exact-once Phase-17D fixed development publication owner.

The public fixed entry is provenance-locked until a later constants-only
freeze and preflight.  Private temporary-directory seams exist only for
invented hostile publication tests.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import stat
from typing import Callable, Sequence

from . import language_mechanics_v2_canonical as canonical
from . import language_mechanics_v3_context_study as study


RECEIPT_EVENT_SCHEMA = "language-mechanics-v3-context-development-receipt-event-v1"
FAILURE_SCHEMA = "language-mechanics-v3-context-development-failure-v1"
RECEIPT_SIGNATURE_DOMAIN = "language-mechanics-v3:context-development-receipt-event:v1"
FAILURE_SIGNATURE_DOMAIN = "language-mechanics-v3:context-development-failure:v1"

RECEIPT_NAME = "language_mechanics_v3_context_development_receipt.jsonl"
RESULT_NAME = "language_mechanics_v3_context_development_mechanics.json"
FAILURE_NAME = "language_mechanics_v3_context_development_failure.json"
FIXED_MANIFEST_NAME = "language_mechanics_v3_manifest.json"
FIXED_DEVELOPMENT_NAME = "language_mechanics_v3_development.json"
TARGET_ORDER = ("receipt", "result", "failure")

PHASE17D_PUBLICATION_PROTOCOL_COMMIT = "8159d2269dc6625384a19b1d8af90219e1609ab9"
PHASE17D_PUBLICATION_PROTOCOL_GIT_BLOB = "358a38f84aa2c5486889221c138a5444c7582f93"
PHASE17D_PUBLICATION_PROTOCOL_ANCHOR_COMMIT = "99aa95173360ee7fb32af2eb2374c92b546854aa"
PHASE17D_PURE_EVALUATOR_FREEZE_COMMIT = "7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954"
PHASE17D_PURE_EVALUATOR_FREEZE_OWNER_GIT_BLOB = "ba480fe6654636f0ffc81edc33f20399164ed127"
PHASE17D_PURE_EVALUATOR_FROZEN_TEST_GIT_BLOB = "8ace4210c775b18e6f98b724d74d0c5282b90c8f"
PHASE17D_UNAUTHORIZED_FIXED_READ_FAILURE_COMMIT = "14eddbd1f7ea4458b099016adbca99eeb3955acf"
PHASE17D_SPENT_EVALUATOR_SOURCE_COMMIT = "b445b1b2665f7b6d28c924e8bf47b585490ead39"

# Replaced only by the later publisher provenance freeze.
PHASE17D_PUBLISHER_IMPLEMENTATION_COMMIT = "2d9bc4899428cbac0f7f02d37954f5efce86baa5"
PHASE17D_PUBLISHER_OWNER_GIT_BLOB = "8d0af7aec34b21edddf4fd196eecd7539794eb64"
PHASE17D_PUBLISHER_TEST_GIT_BLOB = "ef183da8d3514272f528f52f3f211218384d4f6c"
PHASE17D_PUBLISHER_DOCUMENTATION_ANCHOR_COMMIT = "e13997d0aaa6ffb467a0bf0a2f5d3d321e9d98f7"

EVENT_ORDER = (
    "attempt_started",
    "evaluation_completed",
    "result_intent",
    "result_committed",
)
TERMINAL_EVENTS = ("result_committed", "failure_committed")
FAILURE_STAGE_ORDER = (
    "receipt_create",
    "receipt_append",
    "evaluation",
    "result_intent",
    "result_create",
    "result_write",
    "result_fsync",
    "result_readback",
    "result_validation",
    "failure_create",
    "failure_receipt_append",
)
FAULT_STAGE_ORDER = (
    "receipt_create",
    "receipt_append_0",
    "receipt_fsync_0",
    "evaluation",
    "receipt_append_1",
    "receipt_fsync_1",
    "receipt_append_2",
    "receipt_fsync_2",
    "result_create",
    "result_write",
    "result_fsync",
    "result_readback",
    "result_validation",
    "receipt_append_3",
    "receipt_fsync_3",
    "failure_create",
    "failure_receipt_append",
)

ERROR_CODE_ORDER = (
    "context_publication:type",
    "context_publication:source_identity",
    "context_publication:anchor_unpinned",
    "context_publication:output_state",
    "context_publication:filesystem",
    "context_publication:receipt",
    "context_publication:evaluation",
    "context_publication:result",
    "context_publication:failure",
    "context_publication:invalid_arguments",
)

OPERATION_COUNT_KEYS = (
    "attempt_count",
    "execution_count",
    "manifest_open_count",
    "manifest_read_count",
    "manifest_decode_count",
    "development_open_count",
    "development_read_count",
    "development_decode_count",
    "evaluation_count",
    "internal_core_evaluation_count",
    "result_create_count",
    "result_write_count",
    "result_readback_count",
    "failure_create_count",
    "receipt_event_count",
    "selection_operation_count",
    "final_operation_count",
)


class LanguageMechanicsV3ContextPublicationError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "context_publication:type"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV3ContextPublicationError:
    return LanguageMechanicsV3ContextPublicationError(code)


@dataclass(frozen=True, slots=True)
class PublicationOutcome:
    status: str
    source_commit: str
    receipt_event_count: int
    receipt_bytes: bytes = field(repr=False)
    result_bytes: bytes | None = field(default=None, repr=False)
    failure_bytes: bytes | None = field(default=None, repr=False)


def _implementation_ready() -> bool:
    values = (
        PHASE17D_PUBLISHER_IMPLEMENTATION_COMMIT,
        PHASE17D_PUBLISHER_OWNER_GIT_BLOB,
        PHASE17D_PUBLISHER_TEST_GIT_BLOB,
        PHASE17D_PUBLISHER_DOCUMENTATION_ANCHOR_COMMIT,
    )
    return all(type(value) is str and len(value) == 40 and set(value) != {"0"} for value in values)


def _source_commit(value: object) -> str:
    try:
        return study._source_commit(value)
    except study.LanguageMechanicsV3ContextStudyError:
        raise _fail("context_publication:source_identity") from None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def _result_identity(data: bytes) -> dict[str, object]:
    try:
        payload = study.validate_result_bytes(data, expected_binding=study.DEVELOPMENT_BINDING)
    except study.LanguageMechanicsV3ContextStudyError:
        raise _fail("context_publication:result") from None
    signature = payload.get(canonical.SIGNATURE_FIELD)
    if type(signature) is not str or len(signature) != 64:
        raise _fail("context_publication:result")
    return {
        "byte_count": len(data),
        "sha256": _sha256(data),
        "git_blob": _git_blob(data),
        "replay_signature": signature,
    }


def _hex(value: object, length: int) -> bool:
    return type(value) is str and len(value) == length and all(character in "0123456789abcdef" for character in value)


def _validate_result_identity_record(value: object) -> dict[str, object]:
    if type(value) is not dict or set(value) != {"byte_count", "sha256", "git_blob", "replay_signature"}:
        raise _fail("context_publication:receipt")
    if type(value["byte_count"]) is not int or value["byte_count"] < 1:
        raise _fail("context_publication:receipt")
    if not _hex(value["sha256"], 64) or not _hex(value["git_blob"], 40) or not _hex(value["replay_signature"], 64):
        raise _fail("context_publication:receipt")
    return value


def _validate_operation_counts(value: object, *, receipt_error: bool = True) -> dict[str, int]:
    code = "context_publication:receipt" if receipt_error else "context_publication:failure"
    if type(value) is not dict or set(value) != set(OPERATION_COUNT_KEYS):
        raise _fail(code)
    if any(type(item) is not int or item < 0 for item in value.values()):
        raise _fail(code)
    return value


def _validate_event_details(event: str, details: dict[str, object]) -> None:
    if event == "attempt_started":
        if set(details) != {
            "attempt_count",
            "execution_count",
            "target_absence",
            "requested_mode",
            "requested_flags",
            "publisher_identities",
            "expected_inputs",
            "zero_counts",
        }:
            raise _fail("context_publication:receipt")
        if details["attempt_count"] != 1 or details["execution_count"] != 1:
            raise _fail("context_publication:receipt")
        if details["target_absence"] != {role: True for role in TARGET_ORDER}:
            raise _fail("context_publication:receipt")
        if details["requested_mode"] != {role: 0o644 for role in TARGET_ORDER}:
            raise _fail("context_publication:receipt")
        expected_flags = {
            "receipt": {"create": True, "exclusive": True, "no_follow": True, "no_replace": True, "append": True},
            "result": {"create": True, "exclusive": True, "no_follow": True, "no_replace": True, "append": False},
            "failure": {"create": True, "exclusive": True, "no_follow": True, "no_replace": True, "append": False},
        }
        if details["requested_flags"] != expected_flags or details["publisher_identities"] != _publisher_identities():
            raise _fail("context_publication:receipt")
        expected_inputs = {
            "manifest": study.base.FIXED_ARTIFACT_IDENTITIES["manifest"],
            "development": study.base.FIXED_ARTIFACT_IDENTITIES["development"],
        }
        if details["expected_inputs"] != expected_inputs:
            raise _fail("context_publication:receipt")
        if details["zero_counts"] != {key: 0 for key in study.ZERO_COUNT_KEYS}:
            raise _fail("context_publication:receipt")
        return
    if event == "evaluation_completed":
        if set(details) != {
            "operation_counts",
            "result_identity",
            "result_source_commit",
            "development_gate_count",
            "development_gate_pass_count",
            "development_all_gates_pass",
            "selection_operation_count",
            "final_operation_count",
        }:
            raise _fail("context_publication:receipt")
        counts = _validate_operation_counts(details["operation_counts"])
        if (
            counts["attempt_count"] != 1
            or counts["execution_count"] != 1
            or counts["selection_operation_count"] != 0
            or counts["final_operation_count"] != 0
        ):
            raise _fail("context_publication:receipt")
        _validate_result_identity_record(details["result_identity"])
        _source_commit(details["result_source_commit"])
        gate_count = details["development_gate_count"]
        gate_pass = details["development_gate_pass_count"]
        if type(gate_count) is not int or type(gate_pass) is not int or not 0 <= gate_pass <= gate_count:
            raise _fail("context_publication:receipt")
        if type(details["development_all_gates_pass"]) is not bool:
            raise _fail("context_publication:receipt")
        if details["development_all_gates_pass"] is not (gate_count == gate_pass):
            raise _fail("context_publication:receipt")
        if details["selection_operation_count"] != 0 or details["final_operation_count"] != 0:
            raise _fail("context_publication:receipt")
        return
    if event == "result_intent":
        if set(details) != {"result_identity", "receipt_prefix_sha256", "result_pre_state_absent", "failure_absent"}:
            raise _fail("context_publication:receipt")
        _validate_result_identity_record(details["result_identity"])
        if not _hex(details["receipt_prefix_sha256"], 64):
            raise _fail("context_publication:receipt")
        if details["result_pre_state_absent"] is not True or details["failure_absent"] is not True:
            raise _fail("context_publication:receipt")
        return
    if event == "result_committed":
        if set(details) != {
            "result_identity",
            "observed_mode",
            "observed_link_count",
            "readback_sha256",
            "fsync_succeeded",
        }:
            raise _fail("context_publication:receipt")
        identity = _validate_result_identity_record(details["result_identity"])
        if (
            details["observed_mode"] != 0o644
            or details["observed_link_count"] != 1
            or details["readback_sha256"] != identity["sha256"]
            or details["fsync_succeeded"] is not True
        ):
            raise _fail("context_publication:receipt")
        return
    if event == "failure_committed":
        if set(details) != {"failure_stage", "failure_sha256", "failure_git_blob", "result_target_state"}:
            raise _fail("context_publication:receipt")
        if details["failure_stage"] not in FAILURE_STAGE_ORDER:
            raise _fail("context_publication:receipt")
        if not _hex(details["failure_sha256"], 64) or not _hex(details["failure_git_blob"], 40):
            raise _fail("context_publication:receipt")
        if details["result_target_state"] not in {"absent", "partial", "committed_without_receipt"}:
            raise _fail("context_publication:receipt")
        return
    raise _fail("context_publication:receipt")


def _event_bytes(
    *,
    sequence: int,
    event: str,
    source_commit: str,
    previous_line_sha256: str,
    details: dict[str, object],
) -> bytes:
    unsigned = {
        "schema": RECEIPT_EVENT_SCHEMA,
        "schema_version": 1,
        "sequence": sequence,
        "event": event,
        "source_commit": source_commit,
        "previous_line_sha256": previous_line_sha256,
        "details": details,
    }
    event_hash = _sha256(canonical.canonical_bytes(unsigned))
    with_hash = {**unsigned, "event_sha256": event_hash}
    try:
        signed = canonical.signed_payload(
            RECEIPT_SIGNATURE_DOMAIN,
            with_hash,
            signature_field="event_signature",
        )
        return canonical.canonical_bytes(signed)
    except canonical.CanonicalError:
        raise _fail("context_publication:receipt") from None


def _parse_event(line: bytes) -> dict[str, object]:
    try:
        payload = canonical.validate_canonical_bytes(line)
    except canonical.CanonicalError:
        raise _fail("context_publication:receipt") from None
    if type(payload) is not dict or set(payload) != {
        "schema",
        "schema_version",
        "sequence",
        "event",
        "source_commit",
        "previous_line_sha256",
        "details",
        "event_sha256",
        "event_signature",
    }:
        raise _fail("context_publication:receipt")
    if payload["schema"] != RECEIPT_EVENT_SCHEMA or payload["schema_version"] != 1:
        raise _fail("context_publication:receipt")
    if type(payload["sequence"]) is not int or payload["sequence"] < 0:
        raise _fail("context_publication:receipt")
    _source_commit(payload["source_commit"])
    if type(payload["event"]) is not str or payload["event"] not in (*EVENT_ORDER, "failure_committed"):
        raise _fail("context_publication:receipt")
    if type(payload["details"]) is not dict:
        raise _fail("context_publication:receipt")
    previous = payload["previous_line_sha256"]
    event_hash = payload["event_sha256"]
    if type(previous) is not str or len(previous) != 64 or type(event_hash) is not str or len(event_hash) != 64:
        raise _fail("context_publication:receipt")
    unsigned = {key: value for key, value in payload.items() if key not in {"event_sha256", "event_signature"}}
    if _sha256(canonical.canonical_bytes(unsigned)) != event_hash:
        raise _fail("context_publication:receipt")
    if not canonical.verify_domain_signature(
        RECEIPT_SIGNATURE_DOMAIN,
        payload,
        signature_field="event_signature",
    ):
        raise _fail("context_publication:receipt")
    _validate_event_details(payload["event"], payload["details"])
    return payload


def _validate_receipt_bytes(data: object, *, require_terminal: bool) -> tuple[dict[str, object], ...]:
    if type(data) is not bytes or not data or not data.endswith(b"\n"):
        raise _fail("context_publication:receipt")
    lines = data.splitlines(keepends=True)
    if not lines or any(not line.endswith(b"\n") for line in lines):
        raise _fail("context_publication:receipt")
    events: list[dict[str, object]] = []
    source: str | None = None
    previous = "0" * 64
    terminal = False
    result_identity: dict[str, object] | None = None
    for sequence, line in enumerate(lines):
        if terminal:
            raise _fail("context_publication:receipt")
        event = _parse_event(line)
        if event["sequence"] != sequence or event["previous_line_sha256"] != previous:
            raise _fail("context_publication:receipt")
        if source is None:
            source = event["source_commit"]
        elif event["source_commit"] != source:
            raise _fail("context_publication:receipt")
        name = event["event"]
        if sequence == 0 and name != "attempt_started":
            raise _fail("context_publication:receipt")
        if name == "failure_committed":
            terminal = True
        else:
            expected_index = EVENT_ORDER.index(name)
            if expected_index != sequence:
                raise _fail("context_publication:receipt")
            terminal = name == "result_committed"
        details = event["details"]
        if name == "evaluation_completed":
            result_identity = details["result_identity"]
        elif name == "result_intent":
            if result_identity is None or details["result_identity"] != result_identity:
                raise _fail("context_publication:receipt")
            if details["receipt_prefix_sha256"] != _sha256(b"".join(lines[:sequence])):
                raise _fail("context_publication:receipt")
        elif name == "result_committed":
            if result_identity is None or details["result_identity"] != result_identity:
                raise _fail("context_publication:receipt")
        events.append(event)
        previous = _sha256(line)
    if require_terminal and events[-1]["event"] not in TERMINAL_EVENTS:
        raise _fail("context_publication:receipt")
    return tuple(events)


def validate_receipt_bytes(data: object) -> tuple[dict[str, object], ...]:
    return _validate_receipt_bytes(data, require_terminal=True)


def _failure_bytes(
    *,
    source_commit: str,
    failure_stage: str,
    receipt_bytes: bytes,
    result_target_state: str,
    operation_counts: dict[str, int],
) -> bytes:
    if failure_stage not in FAILURE_STAGE_ORDER or result_target_state not in {
        "absent",
        "partial",
        "committed_without_receipt",
    }:
        raise _fail("context_publication:failure")
    payload = {
        "schema": FAILURE_SCHEMA,
        "schema_version": 1,
        "status": "development_publication_failed",
        "source_commit": source_commit,
        "failure_stage": failure_stage,
        "receipt_event_count": len(receipt_bytes.splitlines()),
        "receipt_prefix_sha256": _sha256(receipt_bytes),
        "result_target_state": result_target_state,
        "failure_target_state": "committed",
        "operation_counts": operation_counts,
        "zero_counts": {key: 0 for key in study.ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in study.FALSE_CLAIM_KEYS},
    }
    try:
        return canonical.canonical_bytes(canonical.signed_payload(FAILURE_SIGNATURE_DOMAIN, payload))
    except canonical.CanonicalError:
        raise _fail("context_publication:failure") from None


def validate_failure_bytes(data: object) -> dict[str, object]:
    if type(data) is not bytes:
        raise _fail("context_publication:failure")
    try:
        payload = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail("context_publication:failure") from None
    if type(payload) is not dict or payload.get("schema") != FAILURE_SCHEMA or payload.get("schema_version") != 1:
        raise _fail("context_publication:failure")
    if not canonical.verify_domain_signature(FAILURE_SIGNATURE_DOMAIN, payload):
        raise _fail("context_publication:failure")
    expected_keys = {
        "schema",
        "schema_version",
        "status",
        "source_commit",
        "failure_stage",
        "receipt_event_count",
        "receipt_prefix_sha256",
        "result_target_state",
        "failure_target_state",
        "operation_counts",
        "zero_counts",
        "false_claims",
        canonical.SIGNATURE_FIELD,
    }
    if set(payload) != expected_keys or payload["status"] != "development_publication_failed":
        raise _fail("context_publication:failure")
    _source_commit(payload["source_commit"])
    if payload["failure_stage"] not in FAILURE_STAGE_ORDER:
        raise _fail("context_publication:failure")
    if payload["result_target_state"] not in {"absent", "partial", "committed_without_receipt"}:
        raise _fail("context_publication:failure")
    if payload["failure_target_state"] != "committed":
        raise _fail("context_publication:failure")
    if type(payload["receipt_event_count"]) is not int or payload["receipt_event_count"] < 1:
        raise _fail("context_publication:failure")
    if not _hex(payload["receipt_prefix_sha256"], 64):
        raise _fail("context_publication:failure")
    counts = _validate_operation_counts(payload["operation_counts"], receipt_error=False)
    if (
        counts["attempt_count"] != 1
        or counts["execution_count"] != 1
        or counts["selection_operation_count"] != 0
        or counts["final_operation_count"] != 0
    ):
        raise _fail("context_publication:failure")
    if payload["zero_counts"] != {key: 0 for key in study.ZERO_COUNT_KEYS}:
        raise _fail("context_publication:failure")
    if payload["false_claims"] != {key: False for key in study.FALSE_CLAIM_KEYS}:
        raise _fail("context_publication:failure")
    return payload


def _write_exact(fd: int, data: bytes, *, fault: bool = False) -> None:
    offset = 0
    while offset < len(data):
        if fault:
            raise OSError("fault")
        try:
            written = os.write(fd, data[offset:])
        except InterruptedError:
            continue
        if written <= 0:
            raise OSError("write")
        offset += written


def _read_at(parent_fd: int, name: str, maximum: int) -> bytes:
    fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size < 1 or info.st_size > maximum:
            raise _fail("context_publication:filesystem")
        chunks: list[bytes] = []
        remaining = info.st_size
        while remaining:
            chunk = os.read(fd, min(65_536, remaining))
            if not chunk:
                raise _fail("context_publication:filesystem")
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def _target_absent(parent_fd: int, name: str) -> bool:
    try:
        os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        return True
    except OSError:
        raise _fail("context_publication:filesystem") from None
    return False


def _append_event(
    *,
    parent_fd: int,
    receipt_fd: int,
    receipt_bytes: bytes,
    source_commit: str,
    event: str,
    details: dict[str, object],
    fault_stage: str | None,
) -> bytes:
    sequence = len(receipt_bytes.splitlines())
    line = _event_bytes(
        sequence=sequence,
        event=event,
        source_commit=source_commit,
        previous_line_sha256=_sha256(receipt_bytes.splitlines(keepends=True)[-1]) if receipt_bytes else "0" * 64,
        details=details,
    )
    if fault_stage == f"receipt_append_{sequence}":
        raise OSError("fault")
    _write_exact(receipt_fd, line)
    if fault_stage == f"receipt_fsync_{sequence}":
        raise OSError("fault")
    os.fsync(receipt_fd)
    expected = receipt_bytes + line
    observed = _read_at(parent_fd, RECEIPT_NAME, 1_000_000)
    if observed != expected:
        raise _fail("context_publication:receipt")
    _validate_receipt_bytes(observed, require_terminal=False)
    return observed


def _create_target(parent_fd: int, name: str, data: bytes, *, fault_stage: str | None, role: str) -> None:
    if fault_stage == f"{role}_create":
        raise OSError("fault")
    fd = os.open(
        name,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        0o644,
        dir_fd=parent_fd,
    )
    try:
        _write_exact(fd, data, fault=fault_stage == f"{role}_write")
        if fault_stage == f"{role}_fsync":
            raise OSError("fault")
        os.fsync(fd)
    finally:
        os.close(fd)
    os.fsync(parent_fd)


def _operation_counts() -> dict[str, int]:
    return {key: 0 for key in OPERATION_COUNT_KEYS}


def _publisher_identities() -> dict[str, object]:
    return {
        "publication_protocol_commit": PHASE17D_PUBLICATION_PROTOCOL_COMMIT,
        "publication_protocol_git_blob": PHASE17D_PUBLICATION_PROTOCOL_GIT_BLOB,
        "publication_protocol_anchor_commit": PHASE17D_PUBLICATION_PROTOCOL_ANCHOR_COMMIT,
        "pure_evaluator_freeze_commit": PHASE17D_PURE_EVALUATOR_FREEZE_COMMIT,
        "pure_evaluator_freeze_owner_git_blob": PHASE17D_PURE_EVALUATOR_FREEZE_OWNER_GIT_BLOB,
        "pure_evaluator_frozen_test_git_blob": PHASE17D_PURE_EVALUATOR_FROZEN_TEST_GIT_BLOB,
        "unauthorized_fixed_read_failure_commit": PHASE17D_UNAUTHORIZED_FIXED_READ_FAILURE_COMMIT,
        "spent_evaluator_source_commit": PHASE17D_SPENT_EVALUATOR_SOURCE_COMMIT,
        "publisher_implementation_commit": PHASE17D_PUBLISHER_IMPLEMENTATION_COMMIT,
        "publisher_owner_git_blob": PHASE17D_PUBLISHER_OWNER_GIT_BLOB,
        "publisher_test_git_blob": PHASE17D_PUBLISHER_TEST_GIT_BLOB,
        "publisher_documentation_anchor_commit": PHASE17D_PUBLISHER_DOCUMENTATION_ANCHOR_COMMIT,
    }


def _attempt_details() -> dict[str, object]:
    expected = {
        role: base_identity
        for role, base_identity in (
            ("manifest", study.base.FIXED_ARTIFACT_IDENTITIES["manifest"]),
            ("development", study.base.FIXED_ARTIFACT_IDENTITIES["development"]),
        )
    }
    return {
        "attempt_count": 1,
        "execution_count": 1,
        "target_absence": {role: True for role in TARGET_ORDER},
        "requested_mode": {role: 0o644 for role in TARGET_ORDER},
        "requested_flags": {
            "receipt": {"create": True, "exclusive": True, "no_follow": True, "no_replace": True, "append": True},
            "result": {"create": True, "exclusive": True, "no_follow": True, "no_replace": True, "append": False},
            "failure": {"create": True, "exclusive": True, "no_follow": True, "no_replace": True, "append": False},
        },
        "publisher_identities": _publisher_identities(),
        "expected_inputs": expected,
        "zero_counts": {key: 0 for key in study.ZERO_COUNT_KEYS},
    }


def _publish_in_directory(
    output_directory: Path,
    *,
    source_commit: object,
    result_source_commit: object,
    result_factory: Callable[[int], bytes],
    fault_stage: object = None,
) -> PublicationOutcome:
    source = _source_commit(source_commit)
    result_source = _source_commit(result_source_commit)
    if type(output_directory) is not type(Path()) or type(result_factory) is not type(lambda: None):
        raise _fail("context_publication:type")
    if fault_stage is not None and (type(fault_stage) is not str or fault_stage not in FAULT_STAGE_ORDER):
        raise _fail("context_publication:type")
    try:
        info = output_directory.lstat()
    except OSError:
        raise _fail("context_publication:filesystem") from None
    if not stat.S_ISDIR(info.st_mode) or output_directory.is_symlink():
        raise _fail("context_publication:filesystem")
    parent_fd = os.open(output_directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    receipt_fd = -1
    receipt_bytes = b""
    result_bytes: bytes | None = None
    failure_bytes: bytes | None = None
    counts = _operation_counts()
    counts["attempt_count"] = 1
    counts["execution_count"] = 1
    stage = "receipt_create"
    receipt_broken = False
    try:
        if not all(_target_absent(parent_fd, name) for name in (RECEIPT_NAME, RESULT_NAME, FAILURE_NAME)):
            raise _fail("context_publication:output_state")
        if fault_stage == "receipt_create":
            raise OSError("fault")
        receipt_fd = os.open(
            RECEIPT_NAME,
            os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o644,
            dir_fd=parent_fd,
        )
        receipt_bytes = _append_event(
            parent_fd=parent_fd,
            receipt_fd=receipt_fd,
            receipt_bytes=receipt_bytes,
            source_commit=source,
            event="attempt_started",
            details=_attempt_details(),
            fault_stage=fault_stage,
        )
        counts["receipt_event_count"] = 1
        os.fsync(parent_fd)

        stage = "evaluation"
        if fault_stage == "evaluation":
            raise RuntimeError("fault")
        result_bytes = result_factory(parent_fd)
        if type(result_bytes) is not bytes:
            raise _fail("context_publication:evaluation")
        identity = _result_identity(result_bytes)
        result_payload = study.validate_result_bytes(result_bytes, expected_binding=study.DEVELOPMENT_BINDING)
        if result_payload.get("source_commit") != result_source:
            raise _fail("context_publication:evaluation")
        counts.update({
            "manifest_open_count": 1,
            "manifest_read_count": 1,
            "manifest_decode_count": 1,
            "development_open_count": 1,
            "development_read_count": 1,
            "development_decode_count": 1,
            "evaluation_count": 1,
            "internal_core_evaluation_count": 2,
        })
        gates = result_payload["development_gates"]
        receipt_bytes = _append_event(
            parent_fd=parent_fd,
            receipt_fd=receipt_fd,
            receipt_bytes=receipt_bytes,
            source_commit=source,
            event="evaluation_completed",
            details={
                "operation_counts": counts,
                "result_identity": identity,
                "result_source_commit": result_source,
                "development_gate_count": len(gates),
                "development_gate_pass_count": sum(gates.values()),
                "development_all_gates_pass": all(gates.values()),
                "selection_operation_count": 0,
                "final_operation_count": 0,
            },
            fault_stage=fault_stage,
        )
        counts["receipt_event_count"] = 2

        stage = "result_intent"
        prefix_hash = _sha256(receipt_bytes)
        receipt_bytes = _append_event(
            parent_fd=parent_fd,
            receipt_fd=receipt_fd,
            receipt_bytes=receipt_bytes,
            source_commit=source,
            event="result_intent",
            details={
                "result_identity": identity,
                "receipt_prefix_sha256": prefix_hash,
                "result_pre_state_absent": _target_absent(parent_fd, RESULT_NAME),
                "failure_absent": _target_absent(parent_fd, FAILURE_NAME),
            },
            fault_stage=fault_stage,
        )
        counts["receipt_event_count"] = 3

        stage = (
            fault_stage
            if fault_stage in {"result_create", "result_write", "result_fsync"}
            else "result_create"
        )
        counts["result_create_count"] = 1
        counts["result_write_count"] = 1
        _create_target(parent_fd, RESULT_NAME, result_bytes, fault_stage=fault_stage, role="result")
        stage = "result_readback"
        counts["result_readback_count"] = 1
        if fault_stage == "result_readback":
            raise OSError("fault")
        observed = _read_at(parent_fd, RESULT_NAME, 5_000_000)
        if observed != result_bytes:
            raise _fail("context_publication:result")
        stage = "result_validation"
        if fault_stage == "result_validation":
            raise _fail("context_publication:result")
        study.validate_result_bytes(
            observed,
            expected_binding=study.DEVELOPMENT_BINDING,
            expected_canonical_bytes=result_bytes,
        )
        result_info = os.stat(RESULT_NAME, dir_fd=parent_fd, follow_symlinks=False)
        receipt_bytes = _append_event(
            parent_fd=parent_fd,
            receipt_fd=receipt_fd,
            receipt_bytes=receipt_bytes,
            source_commit=source,
            event="result_committed",
            details={
                "result_identity": identity,
                "observed_mode": stat.S_IMODE(result_info.st_mode),
                "observed_link_count": result_info.st_nlink,
                "readback_sha256": _sha256(observed),
                "fsync_succeeded": True,
            },
            fault_stage=fault_stage,
        )
        counts["receipt_event_count"] = 4
        events = validate_receipt_bytes(receipt_bytes)
        if len(events) != 4 or events[-1]["event"] != "result_committed":
            raise _fail("context_publication:receipt")
        os.close(parent_fd)
        return PublicationOutcome("development_publication_passed", source, 4, receipt_bytes, result_bytes, None)
    except LanguageMechanicsV3ContextPublicationError as exc:
        failure_code = exc.code
    except (OSError, RuntimeError, study.LanguageMechanicsV3ContextStudyError):
        failure_code = "context_publication:filesystem" if stage != "evaluation" else "context_publication:evaluation"
    finally:
        if receipt_fd >= 0:
            try:
                os.close(receipt_fd)
            except OSError:
                pass

    if not receipt_bytes:
        os.close(parent_fd)
        raise _fail(failure_code)

    stage_map = {
        "receipt_create": "receipt_create",
        "evaluation": "evaluation",
        "result_intent": "result_intent",
        "result_create": "result_create",
        "result_write": "result_write",
        "result_fsync": "result_fsync",
        "result_readback": "result_readback",
        "result_validation": "result_validation",
    }
    failure_stage = stage_map.get(stage, "receipt_append")
    result_state = "absent"
    if not _target_absent(parent_fd, RESULT_NAME):
        try:
            observed_result = _read_at(parent_fd, RESULT_NAME, 5_000_000)
            result_state = "committed_without_receipt" if result_bytes is not None and observed_result == result_bytes else "partial"
        except (OSError, LanguageMechanicsV3ContextPublicationError):
            result_state = "partial"
    counts["receipt_event_count"] = len(receipt_bytes.splitlines())
    counts["failure_create_count"] = 1
    failure_bytes = _failure_bytes(
        source_commit=source,
        failure_stage=failure_stage,
        receipt_bytes=receipt_bytes,
        result_target_state=result_state,
        operation_counts=counts,
    )
    try:
        if fault_stage == "failure_create":
            raise OSError("fault")
        _create_target(parent_fd, FAILURE_NAME, failure_bytes, fault_stage=None, role="failure")
        validate_failure_bytes(_read_at(parent_fd, FAILURE_NAME, 1_000_000))
    except (OSError, LanguageMechanicsV3ContextPublicationError):
        os.close(parent_fd)
        return PublicationOutcome("development_publication_failed", source, counts["receipt_event_count"], receipt_bytes, result_bytes, None)
    try:
        receipt_fd = os.open(RECEIPT_NAME, os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
        if fault_stage == "failure_receipt_append":
            raise OSError("fault")
        receipt_bytes = _append_event(
            parent_fd=parent_fd,
            receipt_fd=receipt_fd,
            receipt_bytes=receipt_bytes,
            source_commit=source,
            event="failure_committed",
            details={
                "failure_stage": failure_stage,
                "failure_sha256": _sha256(failure_bytes),
                "failure_git_blob": _git_blob(failure_bytes),
                "result_target_state": result_state,
            },
            fault_stage=None,
        )
        counts["receipt_event_count"] = len(receipt_bytes.splitlines())
    except (OSError, LanguageMechanicsV3ContextPublicationError):
        receipt_broken = True
    finally:
        if receipt_fd >= 0:
            try:
                os.close(receipt_fd)
            except OSError:
                pass
        os.close(parent_fd)
    return PublicationOutcome(
        "development_publication_failed" if not receipt_broken else "development_publication_failed_receipt_incomplete",
        source,
        counts["receipt_event_count"],
        receipt_bytes,
        result_bytes,
        failure_bytes,
    )


def publish_fixed_development(*, source_commit: object) -> PublicationOutcome:
    source = _source_commit(source_commit)
    if not _implementation_ready():
        raise _fail("context_publication:anchor_unpinned")
    repository_root = Path(__file__).absolute().parent.parent

    def result_factory(parent_fd: int) -> bytes:
        manifest_bytes = _read_at(parent_fd, FIXED_MANIFEST_NAME, 100_000)
        development_bytes = _read_at(parent_fd, FIXED_DEVELOPMENT_NAME, 1_000_000)
        evaluation = study.evaluate_partition_bytes(
            development_bytes,
            manifest_bytes,
            binding=study.DEVELOPMENT_BINDING,
            source_commit=PHASE17D_PURE_EVALUATOR_FREEZE_COMMIT,
        )
        return study.render_result_bytes(evaluation)

    return _publish_in_directory(
        repository_root / "tests" / "fixtures",
        source_commit=source,
        result_source_commit=PHASE17D_PURE_EVALUATOR_FREEZE_COMMIT,
        result_factory=result_factory,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code)
    if not args.execute or args.source_commit is None:
        return 2
    try:
        outcome = publish_fixed_development(source_commit=args.source_commit)
    except LanguageMechanicsV3ContextPublicationError as exc:
        print(exc.code)
        return 2
    print(outcome.status)
    return 0 if outcome.status == "development_publication_passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())

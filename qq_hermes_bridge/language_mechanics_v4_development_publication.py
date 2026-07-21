"""Receipt-first V4 development publication owner.

The public fixed entry remains provenance-locked while the four publisher
implementation identities are pending.  Private directory and fault seams are
for invented, temporary implementation tests only.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import re
import stat
import sys

from . import language_mechanics_v2_canonical as canonical
from . import language_mechanics_v4_study as study


RECEIPT_EVENT_SCHEMA = "language-mechanics-v4-development-receipt-event-v1"
FAILURE_SCHEMA = "language-mechanics-v4-development-failure-v1"
RECEIPT_SIGNATURE_DOMAIN = "language-mechanics-v4:development-receipt-event:v1"
FAILURE_SIGNATURE_DOMAIN = "language-mechanics-v4:development-failure:v1"

MANIFEST_NAME = "language_mechanics_v4_manifest.json"
DEVELOPMENT_NAME = "language_mechanics_v4_development.json"
RECEIPT_NAME = "language_mechanics_v4_development_receipt.jsonl"
RESULT_NAME = "language_mechanics_v4_development_mechanics.json"
FAILURE_NAME = "language_mechanics_v4_development_failure.json"

PUBLISHER_IMPLEMENTATION_COMMIT = "c722786a224f6557f52f015e05fc16d43ec6b5e1"
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB = "e6e28b4971611b0e4d131c8423a4ef82fac2d9c6"
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB = "cae6de0a9ff6c910e2443cf00f9dc178b53493a8"
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0bef976eadf0599dd2c99e56a85255fb53f2a479"
FIXED_DEVELOPMENT_AUTHORIZED = False

EVALUATOR_SOURCE_FREEZE_COMMIT = "8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd"
EVALUATOR_SOURCE_FREEZE_GIT_BLOB = "c07c885bf35108e8ac3df1bd734a511f3d049cc3"
EVALUATOR_FOCUSED_TEST_GIT_BLOB = "f4b3ac449c9a204544441c1f76004c8d2287bc9c"

_EXPECTED_PROTOCOL_IDENTITIES = {
    "phase17g_protocol_commit": "e3d73318a38a511ba2a842439af5ef163cdb563b",
    "phase17g_protocol_git_blob": "fff51f876f18fe3a47244a1f26a5265151744710",
    "phase17g_protocol_anchor_commit": "940691dcf53ace3338584c4012cde829bb3f4306",
    "phase17g_protocol_anchor_git_blob": "b6dfd904c9ef0ded1d50297c79001f382e07579a",
    "phase17g_source_label_correction_commit": "4891a2e953f95a89f084891d678ea89adf57ab2f",
    "phase17g_source_label_correction_git_blob": "16b82b456428e06973e03da704013c43da4f5765",
    "phase17g_source_label_correction_anchor_commit": "bddba8e0b08329c458754b76b51640a74ac52d1e",
    "phase17g_source_label_correction_anchor_git_blob": "3c31713ef68e3c2d57f322bc17703b41ec31a40d",
    "phase17g_publisher_api_correction_commit": "24eabd518a0af31092ae9fb628c14d979f9ef18e",
    "phase17g_publisher_api_correction_git_blob": "76fd072cd0d6ff445c9c6bcde1a66e5c632eafee",
    "phase17g_publisher_api_correction_check_commit": "8fb01ab57cbc576bdec757561d570e18c750bb38",
    "phase17g_publisher_api_correction_check_git_blob": "162c08d7c565825244ea83ff677a249965cbd1ac",
    "phase17g_publisher_api_correction_anchor_commit": "598f62122caa4239c1caf304fe2643f68af8fab5",
    "phase17g_publisher_api_correction_anchor_git_blob": "27c32c6f758bf3f55e2b8797079e49df5a0fbc53",
}
PUBLISHER_PROTOCOL_IDENTITIES = dict(_EXPECTED_PROTOCOL_IDENTITIES)
PUBLISHER_PROTOCOL_IDENTITY_KEYS = tuple(_EXPECTED_PROTOCOL_IDENTITIES)

_EXPECTED_EVALUATOR_IDENTITIES = {
    "evaluator_source_freeze_commit": EVALUATOR_SOURCE_FREEZE_COMMIT,
    "evaluator_source_freeze_git_blob": EVALUATOR_SOURCE_FREEZE_GIT_BLOB,
    "evaluator_focused_test_git_blob": EVALUATOR_FOCUSED_TEST_GIT_BLOB,
    "evaluator_source_freeze_record_commit": "5d633736455b7f8703c3e3f0e2b2a8bbedfc6667",
    "evaluator_source_freeze_record_git_blob": "f15d151af9d3888566440bdbf45b9ff1e53c17a6",
    "evaluator_source_freeze_check_commit": "e62cd3821f4c2e279ff2a4d61c45ecfcba3280f9",
    "evaluator_source_freeze_check_git_blob": "a7db783d86053ceeddf0a5731fb4dd1c57f05c13",
}
PUBLISHER_EVALUATOR_IDENTITIES = dict(_EXPECTED_EVALUATOR_IDENTITIES)
PUBLISHER_EVALUATOR_IDENTITY_KEYS = tuple(_EXPECTED_EVALUATOR_IDENTITIES)

EVENT_SUCCESS_ORDER = ("attempt_started", "evaluation_completed", "result_intent", "result_committed")
FAILURE_STAGE_ORDER = (
    "input_read", "input_identity", "evaluation", "result_intent", "result_create", "result_write",
    "result_fsync", "result_readback", "result_validation",
)
OPERATION_COUNT_KEYS = (
    "manifest_open_calls", "manifest_read_calls", "manifest_decode_calls",
    "development_open_calls", "development_read_calls", "development_decode_calls",
    "evaluator_wrapper_calls", "internal_core_evaluations",
    "result_create_calls", "result_write_calls", "result_fsync_calls", "result_readback_calls",
    "result_validation_calls", "failure_create_calls", "failure_write_calls", "failure_fsync_calls",
    "failure_readback_calls", "failure_validation_calls",
)
ERROR_CODE_ORDER = (
    "study_v4_publication:cli", "study_v4_publication:source", "study_v4_publication:index",
    "study_v4_publication:output", "study_v4_publication:receipt", "study_v4_publication:input",
    "study_v4_publication:evaluation", "study_v4_publication:result", "study_v4_publication:readback",
    "study_v4_publication:failure",
)
STATUS_ORDER = (
    "development_publication_passed",
    "development_publication_failed",
    "development_publication_failed_receipt_incomplete",
)
TARGET_ORDER = ("receipt", "result", "failure")
REQUESTED_MODE = {name: 0o644 for name in TARGET_ORDER}
REQUESTED_FLAGS = {
    "receipt": {"append": True, "create": True, "exclusive": True, "no_follow": True, "no_replace": True},
    "result": {"append": False, "create": True, "exclusive": True, "no_follow": True, "no_replace": True},
    "failure": {"append": False, "create": True, "exclusive": True, "no_follow": True, "no_replace": True},
}
_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


class LanguageMechanicsV4DevelopmentPublicationError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "study_v4_publication:cli"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV4DevelopmentPublicationError:
    return LanguageMechanicsV4DevelopmentPublicationError(code)


def _source(value: object) -> str:
    if type(value) is not str or _HEX40.fullmatch(value) is None:
        raise _fail("study_v4_publication:source")
    return value


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def _operation_counts() -> dict[str, int]:
    return {key: 0 for key in OPERATION_COUNT_KEYS}


def _evaluation_counts() -> dict[str, int]:
    counts = _operation_counts()
    counts.update({
        "manifest_open_calls": 1, "manifest_read_calls": 1, "manifest_decode_calls": 1,
        "development_open_calls": 1, "development_read_calls": 1, "development_decode_calls": 1,
        "evaluator_wrapper_calls": 1, "internal_core_evaluations": 2,
    })
    return counts


def _success_counts() -> dict[str, int]:
    counts = _evaluation_counts()
    counts.update({
        "result_create_calls": 1, "result_write_calls": 1, "result_fsync_calls": 1,
        "result_readback_calls": 1, "result_validation_calls": 1,
    })
    return counts


def _zero_counts() -> dict[str, int]:
    return {key: 0 for key in study.ZERO_COUNT_KEYS}


def _false_claims() -> dict[str, bool]:
    return {key: False for key in study.FALSE_CLAIM_KEYS}


def _verified_identity_map(value: object, expected: dict[str, str], keys: tuple[str, ...]) -> dict[str, str]:
    if type(value) is not dict or tuple(value) != keys or value != expected:
        raise _fail("study_v4_publication:source")
    if any(type(item) is not str or _HEX40.fullmatch(item) is None for item in value.values()):
        raise _fail("study_v4_publication:source")
    return dict(value)


def _protocol_identities() -> dict[str, str]:
    return _verified_identity_map(PUBLISHER_PROTOCOL_IDENTITIES, _EXPECTED_PROTOCOL_IDENTITIES, PUBLISHER_PROTOCOL_IDENTITY_KEYS)


def _evaluator_identities() -> dict[str, str]:
    return _verified_identity_map(PUBLISHER_EVALUATOR_IDENTITIES, _EXPECTED_EVALUATOR_IDENTITIES, PUBLISHER_EVALUATOR_IDENTITY_KEYS)


def _publisher_ready() -> bool:
    values = (
        PUBLISHER_IMPLEMENTATION_COMMIT, PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB,
        PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB, PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    )
    return (
        type(FIXED_DEVELOPMENT_AUTHORIZED) is bool
        and FIXED_DEVELOPMENT_AUTHORIZED is False
        and all(type(value) is str and _HEX40.fullmatch(value) is not None and value != "0" * 40 for value in values)
    )


def _line_count(data: bytes) -> int:
    if not data or not data.endswith(b"\n"):
        raise _fail("study_v4_publication:receipt")
    lines = data.splitlines(keepends=True)
    if not lines or any(not line.endswith(b"\n") for line in lines):
        raise _fail("study_v4_publication:receipt")
    return len(lines)


@dataclass(frozen=True, slots=True)
class DevelopmentPublicationOutcome:
    status: str
    source_commit: str
    receipt_event_count: int
    receipt_bytes: bytes = field(repr=False)
    result_bytes: bytes | None = field(default=None, repr=False)
    failure_bytes: bytes | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        source = _source(self.source_commit)
        if (
            type(self.status) is not str or self.status not in STATUS_ORDER
            or type(self.receipt_event_count) is not int or self.receipt_event_count < 1
            or type(self.receipt_bytes) is not bytes or not self.receipt_bytes
            or (self.result_bytes is not None and (type(self.result_bytes) is not bytes or not self.result_bytes))
            or (self.failure_bytes is not None and (type(self.failure_bytes) is not bytes or not self.failure_bytes))
        ):
            raise _fail("study_v4_publication:receipt")
        if _line_count(self.receipt_bytes) != self.receipt_event_count:
            raise _fail("study_v4_publication:receipt")
        if self.status == "development_publication_passed":
            if self.receipt_event_count != 4 or self.result_bytes is None or self.failure_bytes is not None:
                raise _fail("study_v4_publication:receipt")
            validate_receipt_bytes(self.receipt_bytes, source_commit=source, result_bytes=self.result_bytes)
            return
        if self.status == "development_publication_failed":
            if self.receipt_event_count not in (2, 3, 4) or self.result_bytes is not None or self.failure_bytes is None:
                raise _fail("study_v4_publication:receipt")
            validate_receipt_bytes(self.receipt_bytes, source_commit=source, failure_bytes=self.failure_bytes)
            validate_failure_bytes(self.failure_bytes, receipt_bytes=self.receipt_bytes, source_commit=source)
            return
        if self.receipt_event_count not in (1, 2, 3) or self.result_bytes is not None and self.failure_bytes is not None:
            raise _fail("study_v4_publication:receipt")
        events = _parse_receipt(self.receipt_bytes, source, require_terminal=False, error_code="study_v4_publication:receipt")
        if events[-1]["event"] in ("result_committed", "failure_committed"):
            raise _fail("study_v4_publication:receipt")
        if self.result_bytes is not None:
            if events[-1]["event"] != "result_intent":
                raise _fail("study_v4_publication:receipt")
            identity = _result_identity(self.result_bytes)
            if any(events[index]["details"]["result_identity"] != identity for index in (1, 2)):
                raise _fail("study_v4_publication:receipt")
        if self.failure_bytes is not None:
            _validate_failure_candidate(self.failure_bytes, self.receipt_bytes, source)


__all__ = (
    "LanguageMechanicsV4DevelopmentPublicationError",
    "DevelopmentPublicationOutcome",
    "validate_receipt_bytes",
    "validate_failure_bytes",
    "publish_fixed_development",
    "main",
)


def _canonical_payload(data: object, code: str) -> dict[str, object]:
    if type(data) is not bytes:
        raise _fail(code)
    try:
        value = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail(code) from None
    if type(value) is not dict:
        raise _fail(code)
    return value


def _artifact_identity(data: bytes, *, result: bool) -> dict[str, object]:
    payload = _canonical_payload(data, "study_v4_publication:result" if result else "study_v4_publication:failure")
    signature = payload.get(canonical.SIGNATURE_FIELD)
    if type(signature) is not str or _HEX64.fullmatch(signature) is None:
        raise _fail("study_v4_publication:result" if result else "study_v4_publication:failure")
    return {"bytes": len(data), "sha256": _sha256(data), "git_blob": _git_blob(data), "replay_signature_sha256": signature}


def _result_identity(data: bytes) -> dict[str, object]:
    payload = _canonical_payload(data, "study_v4_publication:result")
    if (
        payload.get("schema") != study.STUDY_RESULT_SCHEMA
        or payload.get("schema_version") != 1
        or payload.get("source_commit") != EVALUATOR_SOURCE_FREEZE_COMMIT
        or not canonical.verify_domain_signature(study.RESULT_SIGNATURE_DOMAIN, payload)
        or payload.get("development_gate_order") != list(study.DEVELOPMENT_GATE_ORDER)
        or type(payload.get("development_gates")) is not dict
        or set(payload["development_gates"]) != set(study.DEVELOPMENT_GATE_ORDER)  # type: ignore[arg-type]
        or any(type(value) is not bool for value in payload["development_gates"].values())  # type: ignore[union-attr]
        or type(payload.get("development_advancement_passed")) is not bool
        or payload["development_advancement_passed"] is not all(payload["development_gates"].values())  # type: ignore[union-attr]
    ):
        raise _fail("study_v4_publication:result")
    return _artifact_identity(data, result=True)


def _validate_identity(value: object, code: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != {"bytes", "sha256", "git_blob", "replay_signature_sha256"}:
        raise _fail(code)
    if type(value["bytes"]) is not int or value["bytes"] < 1:
        raise _fail(code)
    if not (type(value["sha256"]) is str and _HEX64.fullmatch(value["sha256"])):
        raise _fail(code)
    if not (type(value["git_blob"]) is str and _HEX40.fullmatch(value["git_blob"])):
        raise _fail(code)
    if not (type(value["replay_signature_sha256"]) is str and _HEX64.fullmatch(value["replay_signature_sha256"])):
        raise _fail(code)
    return value


def _validate_counts(value: object, code: str) -> dict[str, int]:
    if type(value) is not dict or set(value) != set(OPERATION_COUNT_KEYS):
        raise _fail(code)
    if any(type(item) is not int or item < 0 for item in value.values()):
        raise _fail(code)
    return value


def _expected_inputs() -> dict[str, object]:
    return {"manifest": dict(study.EXPECTED_MANIFEST_IDENTITY), "development": dict(study.EXPECTED_DEVELOPMENT_IDENTITY)}


def _fixture_identities_sha256() -> str:
    return canonical.canonical_sha256({"evaluator_identities": _evaluator_identities(), "expected_input_identities": _expected_inputs()})


def _event_details_valid(event: str, value: object, code: str) -> dict[str, object]:
    if type(value) is not dict:
        raise _fail(code)
    keys = {
        "attempt_started": {
            "attempt_count", "execution_count", "requested_mode", "requested_flags", "publisher_source_commit",
            "evaluator_source_commit", "protocol_identities_sha256", "fixture_identities_sha256",
            "expected_input_identities", "initial_target_absence", "operation_counts", "zero_counts", "false_claims",
        },
        "evaluation_completed": {
            "input_identities", "result_identity", "development_gate_count", "development_advancement_passed",
            "operation_counts", "zero_counts", "false_claims",
        },
        "result_intent": {"result_identity", "requested_mode", "requested_flags", "operation_counts", "zero_counts", "false_claims"},
        "result_committed": {"result_identity", "readback_validated", "operation_counts", "zero_counts", "false_claims"},
        "failure_committed": {"failure_identity", "failure_stage", "result_target_state", "operation_counts", "zero_counts", "false_claims"},
    }
    if event not in keys or set(value) != keys[event]:
        raise _fail(code)
    counts = _validate_counts(value["operation_counts"], code)
    if value["zero_counts"] != _zero_counts() or value["false_claims"] != _false_claims():
        raise _fail(code)
    if event == "attempt_started":
        if (
            value["attempt_count"] != 1 or value["execution_count"] != 1
            or value["requested_mode"] != REQUESTED_MODE or value["requested_flags"] != REQUESTED_FLAGS
            or value["evaluator_source_commit"] != EVALUATOR_SOURCE_FREEZE_COMMIT
            or value["protocol_identities_sha256"] != canonical.canonical_sha256(_protocol_identities())
            or value["fixture_identities_sha256"] != _fixture_identities_sha256()
            or value["expected_input_identities"] != _expected_inputs()
            or value["initial_target_absence"] != {name: True for name in TARGET_ORDER}
            or any(counts.values())
        ):
            raise _fail(code)
        _source(value["publisher_source_commit"])
    elif event == "evaluation_completed":
        if type(value["input_identities"]) is not dict or set(value["input_identities"]) != {"manifest", "development"}:
            raise _fail(code)
        _validate_identity(value["result_identity"], code)
        if value["development_gate_count"] != 24 or type(value["development_advancement_passed"]) is not bool:
            raise _fail(code)
    elif event in ("result_intent", "result_committed"):
        _validate_identity(value["result_identity"], code)
        if event == "result_intent" and (value["requested_mode"] != 0o644 or value["requested_flags"] != REQUESTED_FLAGS["result"]):
            raise _fail(code)
        if event == "result_committed" and value["readback_validated"] is not True:
            raise _fail(code)
    else:
        _validate_identity(value["failure_identity"], code)
        if value["failure_stage"] not in FAILURE_STAGE_ORDER or value["result_target_state"] not in ("absent", "partial", "committed_without_receipt"):
            raise _fail(code)
    return value


def _failure_counts_valid(events: list[dict[str, object]], details: dict[str, object], code: str) -> None:
    sequence = len(events)
    stage = details["failure_stage"]
    state = details["result_target_state"]
    actual = details["operation_counts"]
    expected = _operation_counts()
    for key in (
        "failure_create_calls", "failure_write_calls", "failure_fsync_calls",
        "failure_readback_calls", "failure_validation_calls",
    ):
        expected[key] = 1

    if sequence == 1:
        input_order = (
            "manifest_open_calls", "manifest_read_calls", "development_open_calls",
            "development_read_calls", "manifest_decode_calls", "development_decode_calls",
        )
        valid_inputs: list[dict[str, int]] = []
        bounds = range(0, 5) if stage == "input_read" else range(4, 7) if stage == "input_identity" else ()
        for completed in bounds:
            candidate = dict(expected)
            for key in input_order[:completed]:
                candidate[key] = 1
            valid_inputs.append(candidate)
        if stage == "evaluation":
            for core_count in (0, 2):
                candidate = dict(expected)
                for key, value in _evaluation_counts().items():
                    if value:
                        candidate[key] = value
                candidate["internal_core_evaluations"] = core_count
                valid_inputs.append(candidate)
        if actual not in valid_inputs or state != "absent":
            raise _fail(code)
        return

    for key, value in _evaluation_counts().items():
        if value:
            expected[key] = value
    if sequence == 2:
        if stage != "result_intent" or state != "absent" or actual != expected:
            raise _fail(code)
        return
    if sequence != 3:
        raise _fail(code)
    progress_by_stage = {
        "result_create": (0,),
        "result_write": (1,),
        "result_fsync": (2,),
        "result_readback": (3, 4),
        "result_validation": (4, 5),
    }
    progress_values = progress_by_stage.get(stage, ())
    result_order = (
        "result_create_calls", "result_write_calls", "result_fsync_calls",
        "result_readback_calls", "result_validation_calls",
    )
    for progress in progress_values:
        candidate = dict(expected)
        for key in result_order[:progress]:
            candidate[key] = 1
        expected_state = "absent" if progress == 0 else "committed_without_receipt" if progress == 5 else "partial"
        if actual == candidate and state == expected_state:
            return
    raise _fail(code)


def _event_bytes(sequence: int, event: str, source: str, previous: str, details: dict[str, object]) -> bytes:
    unsigned = {
        "schema": RECEIPT_EVENT_SCHEMA, "schema_version": 1, "sequence": sequence, "event": event,
        "source_commit": source, "previous_line_sha256": previous, "details": details,
    }
    with_hash = {**unsigned, "event_sha256": _sha256(canonical.canonical_bytes(unsigned))}
    try:
        return canonical.canonical_bytes(canonical.signed_payload(RECEIPT_SIGNATURE_DOMAIN, with_hash, signature_field="event_signature"))
    except canonical.CanonicalError:
        raise _fail("study_v4_publication:receipt") from None


def _parse_event(line: bytes, code: str) -> dict[str, object]:
    payload = _canonical_payload(line, code)
    exact = {"schema", "schema_version", "sequence", "event", "source_commit", "previous_line_sha256", "details", "event_sha256", "event_signature"}
    if set(payload) != exact or payload.get("schema") != RECEIPT_EVENT_SCHEMA or payload.get("schema_version") != 1:
        raise _fail(code)
    if type(payload.get("sequence")) is not int or payload["sequence"] < 0 or type(payload.get("event")) is not str:
        raise _fail(code)
    _source(payload.get("source_commit"))
    if not (type(payload.get("previous_line_sha256")) is str and _HEX64.fullmatch(payload["previous_line_sha256"])):
        raise _fail(code)
    if not (type(payload.get("event_sha256")) is str and _HEX64.fullmatch(payload["event_sha256"])):
        raise _fail(code)
    unsigned = {key: value for key, value in payload.items() if key not in {"event_sha256", "event_signature"}}
    if _sha256(canonical.canonical_bytes(unsigned)) != payload["event_sha256"]:
        raise _fail(code)
    if not canonical.verify_domain_signature(RECEIPT_SIGNATURE_DOMAIN, payload, signature_field="event_signature"):
        raise _fail(code)
    _event_details_valid(payload["event"], payload["details"], code)  # type: ignore[arg-type]
    return payload


def _parse_receipt(data: object, source: str, *, require_terminal: bool, error_code: str) -> tuple[dict[str, object], ...]:
    if type(data) is not bytes:
        raise _fail(error_code)
    try:
        count = _line_count(data)
    except LanguageMechanicsV4DevelopmentPublicationError:
        raise _fail(error_code) from None
    lines = data.splitlines(keepends=True)
    events: list[dict[str, object]] = []
    previous = "0" * 64
    terminal = False
    prior_counts = _operation_counts()
    for sequence, line in enumerate(lines):
        if terminal:
            raise _fail(error_code)
        event = _parse_event(line, error_code)
        if event["sequence"] != sequence or event["source_commit"] != source or event["previous_line_sha256"] != previous:
            raise _fail(error_code)
        name = event["event"]
        if sequence == 0 and name != "attempt_started":
            raise _fail(error_code)
        if name == "failure_committed":
            if sequence not in (1, 2, 3):
                raise _fail(error_code)
            terminal = True
        else:
            if name not in EVENT_SUCCESS_ORDER or EVENT_SUCCESS_ORDER.index(name) != sequence:
                raise _fail(error_code)
            terminal = name == "result_committed"
        counts = event["details"]["operation_counts"]  # type: ignore[index]
        if any(counts[key] < prior_counts[key] for key in OPERATION_COUNT_KEYS):
            raise _fail(error_code)
        if name in ("evaluation_completed", "result_intent") and counts != _evaluation_counts():
            raise _fail(error_code)
        if name == "failure_committed":
            _failure_counts_valid(events, event["details"], error_code)  # type: ignore[arg-type]
        prior_counts = counts
        events.append(event)
        previous = _sha256(line)
    if len(events) != count:
        raise _fail(error_code)
    if require_terminal and not terminal:
        raise _fail(error_code)
    if events[-1]["event"] == "result_committed":
        counts = events[-1]["details"]["operation_counts"]
        if counts != _success_counts():
            raise _fail(error_code)
    return tuple(events)


def validate_receipt_bytes(
    receipt_bytes: object,
    *,
    source_commit: object,
    result_bytes: object = None,
    failure_bytes: object = None,
) -> tuple[dict[str, object], ...]:
    source = _source(source_commit)
    if result_bytes is not None and (type(result_bytes) is not bytes or not result_bytes):
        raise _fail("study_v4_publication:receipt")
    if failure_bytes is not None and (type(failure_bytes) is not bytes or not failure_bytes):
        raise _fail("study_v4_publication:receipt")
    if result_bytes is not None and failure_bytes is not None:
        raise _fail("study_v4_publication:receipt")
    events = _parse_receipt(receipt_bytes, source, require_terminal=True, error_code="study_v4_publication:receipt")
    terminal = events[-1]["event"]
    if terminal == "result_committed":
        if result_bytes is None or failure_bytes is not None:
            raise _fail("study_v4_publication:receipt")
        identity = _result_identity(result_bytes)
        for index in (1, 2, 3):
            if events[index]["details"]["result_identity"] != identity:  # type: ignore[index]
                raise _fail("study_v4_publication:receipt")
    elif terminal == "failure_committed":
        if failure_bytes is None or result_bytes is not None:
            raise _fail("study_v4_publication:receipt")
        payload = validate_failure_bytes(failure_bytes, receipt_bytes=receipt_bytes, source_commit=source)
        identity = _artifact_identity(failure_bytes, result=False)
        if events[-1]["details"]["failure_identity"] != identity or payload["failure_stage"] != events[-1]["details"]["failure_stage"]:  # type: ignore[index]
            raise _fail("study_v4_publication:receipt")
    else:
        raise _fail("study_v4_publication:receipt")
    return events


def _failure_payload(data: object, source: str) -> dict[str, object]:
    payload = _canonical_payload(data, "study_v4_publication:failure")
    exact = {
        "schema", "schema_version", "status", "source_commit", "failure_stage", "receipt_event_count",
        "receipt_prefix_sha256", "result_target_state", "failure_target_state", "operation_counts",
        "zero_counts", "false_claims", canonical.SIGNATURE_FIELD,
    }
    if (
        set(payload) != exact or payload.get("schema") != FAILURE_SCHEMA or payload.get("schema_version") != 1
        or payload.get("status") != "development_publication_failed" or payload.get("source_commit") != source
        or not canonical.verify_domain_signature(FAILURE_SIGNATURE_DOMAIN, payload)
        or payload.get("failure_stage") not in FAILURE_STAGE_ORDER
        or payload.get("result_target_state") not in ("absent", "partial", "committed_without_receipt")
        or payload.get("failure_target_state") != "committed"
        or type(payload.get("receipt_event_count")) is not int or payload["receipt_event_count"] < 1
        or not (type(payload.get("receipt_prefix_sha256")) is str and _HEX64.fullmatch(payload["receipt_prefix_sha256"]))
        or payload.get("zero_counts") != _zero_counts() or payload.get("false_claims") != _false_claims()
    ):
        raise _fail("study_v4_publication:failure")
    _validate_counts(payload["operation_counts"], "study_v4_publication:failure")
    return payload


def _validate_failure_candidate(failure_bytes: bytes, prefix: bytes, source: str) -> dict[str, object]:
    payload = _failure_payload(failure_bytes, source)
    if payload["receipt_event_count"] != _line_count(prefix) or payload["receipt_prefix_sha256"] != _sha256(prefix):
        raise _fail("study_v4_publication:failure")
    return payload


def validate_failure_bytes(
    failure_bytes: object,
    *,
    receipt_bytes: object,
    source_commit: object,
) -> dict[str, object]:
    source = _source(source_commit)
    if type(failure_bytes) is not bytes or type(receipt_bytes) is not bytes:
        raise _fail("study_v4_publication:failure")
    events = _parse_receipt(receipt_bytes, source, require_terminal=True, error_code="study_v4_publication:failure")
    if events[-1]["event"] != "failure_committed":
        raise _fail("study_v4_publication:failure")
    prefix_lines = receipt_bytes.splitlines(keepends=True)[:-1]
    prefix = b"".join(prefix_lines)
    payload = _validate_failure_candidate(failure_bytes, prefix, source)
    identity = _artifact_identity(failure_bytes, result=False)
    terminal = events[-1]["details"]
    if (
        terminal["failure_identity"] != identity or terminal["failure_stage"] != payload["failure_stage"]
        or terminal["result_target_state"] != payload["result_target_state"]
        or terminal["operation_counts"] != payload["operation_counts"]
    ):
        raise _fail("study_v4_publication:failure")
    return payload


@dataclass(frozen=True, slots=True)
class _FaultPlan:
    stage: str
    write_behavior: str | None = None

    def __post_init__(self) -> None:
        allowed_stages = {
            "receipt_create", "receipt_append", "receipt_fsync", "input_read", "input_identity", "evaluation",
            "result_intent", "result_create", "result_write", "result_fsync", "result_readback", "result_inode",
            "result_validation", "result_receipt_append", "failure_create", "failure_write", "failure_fsync", "failure_readback",
            "failure_validation", "failure_receipt_append",
        }
        if type(self.stage) is not str or self.stage not in allowed_stages:
            raise _fail("study_v4_publication:receipt")
        if self.write_behavior not in (None, "short_once", "zero", "eintr_once"):
            raise _fail("study_v4_publication:receipt")


def _write_exact(fd: int, data: bytes, behavior: str | None) -> None:
    offset = 0
    injected = False
    while offset < len(data):
        if behavior == "zero" and not injected:
            written = 0
            injected = True
        elif behavior == "eintr_once" and not injected:
            injected = True
            continue
        else:
            chunk = data[offset: offset + 1] if behavior == "short_once" and not injected else data[offset:]
            injected = True
            written = os.write(fd, chunk)
        if written <= 0:
            raise OSError
        offset += written


def _read_regular(parent_fd: int, name: str, maximum: int) -> tuple[bytes, os.stat_result]:
    fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o644 or info.st_size < 1 or info.st_size > maximum:
            raise OSError
        chunks: list[bytes] = []
        remaining = info.st_size
        while remaining:
            chunk = os.read(fd, min(65536, remaining))
            if not chunk:
                raise OSError
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks), info
    finally:
        os.close(fd)


def _read_input_regular(
    parent_fd: int,
    name: str,
    maximum: int,
    counts: dict[str, int],
    role: str,
) -> bytes:
    fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
    counts[f"{role}_open_calls"] = 1
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o644 or info.st_size < 1 or info.st_size > maximum:
            raise OSError
        chunks: list[bytes] = []
        remaining = info.st_size
        while remaining:
            chunk = os.read(fd, min(65536, remaining))
            if not chunk:
                raise OSError
            chunks.append(chunk)
            remaining -= len(chunk)
        counts[f"{role}_read_calls"] = 1
        return b"".join(chunks)
    finally:
        os.close(fd)


def _absent(parent_fd: int, name: str) -> bool:
    try:
        os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        return True
    return False


def _create_file(
    parent_fd: int,
    name: str,
    data: bytes,
    role: str,
    fault: _FaultPlan | None,
    counts: dict[str, int] | None = None,
) -> tuple[bytes, os.stat_result]:
    if fault is not None and fault.stage == f"{role}_create":
        raise OSError
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644, dir_fd=parent_fd)
    if counts is not None:
        counts[f"{role}_create_calls"] = 1
    try:
        if fault is not None and fault.stage == f"{role}_write" and fault.write_behavior is None:
            raise OSError
        behavior = fault.write_behavior if fault is not None and fault.stage == f"{role}_write" else None
        _write_exact(fd, data, behavior)
        if counts is not None:
            counts[f"{role}_write_calls"] = 1
        if fault is not None and fault.stage == f"{role}_fsync":
            raise OSError
        os.fsync(fd)
        if counts is not None:
            counts[f"{role}_fsync_calls"] = 1
        written_info = os.fstat(fd)
    finally:
        os.close(fd)
    os.fsync(parent_fd)
    if fault is not None and fault.stage == f"{role}_readback":
        raise OSError
    observed, read_info = _read_regular(parent_fd, name, max(len(data), 1) + 1)
    if counts is not None:
        counts[f"{role}_readback_calls"] = 1
    if fault is not None and fault.stage == f"{role}_inode":
        raise OSError
    if observed != data or (written_info.st_dev, written_info.st_ino) != (read_info.st_dev, read_info.st_ino):
        raise OSError
    return observed, read_info


def _append_event(parent_fd: int, receipt_fd: int, prefix: bytes, source: str, event: str, details: dict[str, object], fault: _FaultPlan | None) -> bytes:
    line = _event_bytes(len(prefix.splitlines()), event, source, _sha256(prefix.splitlines(keepends=True)[-1]) if prefix else "0" * 64, details)
    if fault is not None and (
        fault.stage == "receipt_append"
        or fault.stage == "result_receipt_append" and event == "result_committed"
    ):
        raise OSError
    _write_exact(receipt_fd, line, fault.write_behavior if fault is not None and fault.stage == "receipt_append" else None)
    if fault is not None and fault.stage == "receipt_fsync":
        raise OSError
    os.fsync(receipt_fd)
    expected = prefix + line
    writer_info = os.fstat(receipt_fd)
    observed, read_info = _read_regular(parent_fd, RECEIPT_NAME, 1_000_000)
    if (
        observed != expected
        or not stat.S_ISREG(writer_info.st_mode)
        or writer_info.st_nlink != 1
        or stat.S_IMODE(writer_info.st_mode) != 0o644
        or (writer_info.st_dev, writer_info.st_ino) != (read_info.st_dev, read_info.st_ino)
    ):
        raise OSError
    _parse_receipt(observed, source, require_terminal=False, error_code="study_v4_publication:receipt")
    return observed


def _attempt_details(source: str) -> dict[str, object]:
    return {
        "attempt_count": 1, "execution_count": 1, "requested_mode": REQUESTED_MODE,
        "requested_flags": REQUESTED_FLAGS, "publisher_source_commit": source,
        "evaluator_source_commit": EVALUATOR_SOURCE_FREEZE_COMMIT,
        "protocol_identities_sha256": canonical.canonical_sha256(_protocol_identities()),
        "fixture_identities_sha256": _fixture_identities_sha256(),
        "expected_input_identities": _expected_inputs(),
        "initial_target_absence": {name: True for name in TARGET_ORDER},
        "operation_counts": _operation_counts(), "zero_counts": _zero_counts(), "false_claims": _false_claims(),
    }


def _input_identity(data: bytes, schema: str) -> dict[str, object]:
    payload = _canonical_payload(data, "study_v4_publication:input")
    signature = payload.get(canonical.SIGNATURE_FIELD)
    if payload.get("schema") != schema or type(signature) is not str or _HEX64.fullmatch(signature) is None:
        raise _fail("study_v4_publication:input")
    return {"bytes": len(data), "sha256": _sha256(data), "git_blob": _git_blob(data), "schema": schema, "replay_signature_sha256": signature}


def _failure_bytes(source: str, stage: str, prefix: bytes, result_state: str, counts: dict[str, int]) -> bytes:
    unsigned = {
        "schema": FAILURE_SCHEMA, "schema_version": 1, "status": "development_publication_failed",
        "source_commit": source, "failure_stage": stage, "receipt_event_count": _line_count(prefix),
        "receipt_prefix_sha256": _sha256(prefix), "result_target_state": result_state,
        "failure_target_state": "committed", "operation_counts": counts,
        "zero_counts": _zero_counts(), "false_claims": _false_claims(),
    }
    try:
        return canonical.canonical_bytes(canonical.signed_payload(FAILURE_SIGNATURE_DOMAIN, unsigned))
    except canonical.CanonicalError:
        raise _fail("study_v4_publication:failure") from None


def _close_quietly(fd: int) -> None:
    try:
        os.close(fd)
    except OSError:
        pass


def _publish_in_directory(directory: Path, *, source_commit: object, fault_plan: object = None) -> DevelopmentPublicationOutcome:
    source = _source(source_commit)
    if type(directory) is not type(Path()) or fault_plan is not None and type(fault_plan) is not _FaultPlan:
        raise _fail("study_v4_publication:receipt")
    fault = fault_plan
    try:
        info = directory.lstat()
        if not stat.S_ISDIR(info.st_mode):
            raise OSError
        parent_fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
        opened_info = os.fstat(parent_fd)
        if not stat.S_ISDIR(opened_info.st_mode) or (info.st_dev, info.st_ino) != (opened_info.st_dev, opened_info.st_ino):
            _close_quietly(parent_fd)
            raise OSError
    except OSError:
        raise _fail("study_v4_publication:output") from None
    receipt_fd = -1
    prefix = b""
    counts = _operation_counts()
    result_bytes: bytes | None = None
    result_available = False
    failure_bytes: bytes | None = None
    stage = "receipt"
    result_state = "absent"
    receipt_identity: tuple[int, int] | None = None
    try:
        if not all(_absent(parent_fd, name) for name in (RECEIPT_NAME, RESULT_NAME, FAILURE_NAME)):
            raise _fail("study_v4_publication:output")
        if fault is not None and fault.stage == "receipt_create":
            raise OSError
        receipt_fd = os.open(RECEIPT_NAME, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644, dir_fd=parent_fd)
        receipt_info = os.fstat(receipt_fd)
        if not stat.S_ISREG(receipt_info.st_mode) or receipt_info.st_nlink != 1 or stat.S_IMODE(receipt_info.st_mode) != 0o644:
            raise OSError
        receipt_identity = (receipt_info.st_dev, receipt_info.st_ino)
        prefix = _append_event(parent_fd, receipt_fd, prefix, source, "attempt_started", _attempt_details(source), fault)
        os.fsync(parent_fd)

        stage = "input_read"
        if fault is not None and fault.stage == "input_read":
            raise OSError
        manifest_bytes = _read_input_regular(parent_fd, MANIFEST_NAME, 1_000_000, counts, "manifest")
        development_bytes = _read_input_regular(parent_fd, DEVELOPMENT_NAME, 5_000_000, counts, "development")
        stage = "input_identity"
        if fault is not None and fault.stage == "input_identity":
            raise _fail("study_v4_publication:input")
        manifest_identity = _input_identity(manifest_bytes, study.MANIFEST_SCHEMA)
        counts["manifest_decode_calls"] = 1
        development_identity = _input_identity(development_bytes, study.PARTITION_SCHEMA)
        counts["development_decode_calls"] = 1

        stage = "evaluation"
        if fault is not None and fault.stage == "evaluation":
            raise RuntimeError
        counts["evaluator_wrapper_calls"] = 1
        evaluation = study.evaluate_development_bytes(
            manifest_bytes, development_bytes, binding=study.DEVELOPMENT_BINDING,
            source_commit=EVALUATOR_SOURCE_FREEZE_COMMIT,
        )
        result_bytes = study.render_result_bytes(evaluation)
        counts["internal_core_evaluations"] = evaluation.internal_core_evaluations
        try:
            result_payload = study.validate_result_bytes(
                result_bytes,
                manifest_bytes=manifest_bytes,
                development_bytes=development_bytes,
                binding=study.DEVELOPMENT_BINDING,
                source_commit=EVALUATOR_SOURCE_FREEZE_COMMIT,
            )
        except study.LanguageMechanicsV4StudyError:
            raise _fail("study_v4_publication:result") from None
        identity = _result_identity(result_bytes)
        if result_payload.get("input_identities") != {"manifest": manifest_identity, "development": development_identity}:
            raise _fail("study_v4_publication:result")
        prefix = _append_event(parent_fd, receipt_fd, prefix, source, "evaluation_completed", {
            "input_identities": {"manifest": manifest_identity, "development": development_identity},
            "result_identity": identity, "development_gate_count": 24,
            "development_advancement_passed": result_payload["development_advancement_passed"],
            "operation_counts": dict(counts), "zero_counts": _zero_counts(), "false_claims": _false_claims(),
        }, fault)

        stage = "result_intent"
        if fault is not None and fault.stage == "result_intent":
            raise RuntimeError
        prefix = _append_event(parent_fd, receipt_fd, prefix, source, "result_intent", {
            "result_identity": identity, "requested_mode": 0o644, "requested_flags": REQUESTED_FLAGS["result"],
            "operation_counts": dict(counts), "zero_counts": _zero_counts(), "false_claims": _false_claims(),
        }, fault)

        stage = "result_readback" if fault is not None and fault.stage in ("result_readback", "result_inode") else (
            fault.stage if fault is not None and fault.stage in ("result_create", "result_write", "result_fsync", "result_validation") else "result_create"
        )
        observed, _ = _create_file(parent_fd, RESULT_NAME, result_bytes, "result", fault, counts)
        stage = "result_validation"
        if fault is not None and fault.stage == "result_validation":
            raise _fail("study_v4_publication:result")
        _result_identity(observed)
        counts["result_validation_calls"] = 1
        result_available = True
        result_state = "committed_without_receipt"
        prefix = _append_event(parent_fd, receipt_fd, prefix, source, "result_committed", {
            "result_identity": identity, "readback_validated": True, "operation_counts": dict(counts),
            "zero_counts": _zero_counts(), "false_claims": _false_claims(),
        }, fault)
        validate_receipt_bytes(prefix, source_commit=source, result_bytes=result_bytes)
        _close_quietly(receipt_fd)
        receipt_fd = -1
        _close_quietly(parent_fd)
        return DevelopmentPublicationOutcome("development_publication_passed", source, 4, prefix, result_bytes)
    except LanguageMechanicsV4DevelopmentPublicationError as exc:
        code = exc.code
    except (OSError, RuntimeError, study.LanguageMechanicsV4StudyError):
        code = "study_v4_publication:receipt" if stage == "receipt" else (
            "study_v4_publication:evaluation" if stage == "evaluation" else (
            "study_v4_publication:input" if stage in ("input_read", "input_identity") else "study_v4_publication:readback"
            )
        )
    finally:
        if receipt_fd >= 0:
            try:
                os.close(receipt_fd)
            except OSError:
                pass

    if not prefix:
        _close_quietly(parent_fd)
        raise _fail(code)
    failure_stage = stage if stage in FAILURE_STAGE_ORDER else "result_readback"
    if not _absent(parent_fd, RESULT_NAME):
        result_state = "committed_without_receipt" if result_available else "partial"
    prospective_counts = dict(counts)
    for key in (
        "failure_create_calls", "failure_write_calls", "failure_fsync_calls",
        "failure_readback_calls", "failure_validation_calls",
    ):
        prospective_counts[key] = 1
    failure_bytes = _failure_bytes(source, failure_stage, prefix, result_state, prospective_counts)
    failure_available = False
    try:
        observed_failure, _ = _create_file(parent_fd, FAILURE_NAME, failure_bytes, "failure", fault, counts)
        if fault is not None and fault.stage == "failure_validation":
            raise OSError
        _validate_failure_candidate(observed_failure, prefix, source)
        counts["failure_validation_calls"] = 1
        failure_available = True
    except (OSError, LanguageMechanicsV4DevelopmentPublicationError):
        retained_failure = failure_bytes if failure_available else None
        _close_quietly(parent_fd)
        return DevelopmentPublicationOutcome(
            "development_publication_failed_receipt_incomplete", source, _line_count(prefix), prefix,
            result_bytes if result_available else None,
            retained_failure,
        )
    try:
        receipt_fd = os.open(RECEIPT_NAME, os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
        reopened_info = os.fstat(receipt_fd)
        if receipt_identity is None or (reopened_info.st_dev, reopened_info.st_ino) != receipt_identity:
            raise OSError
        if fault is not None and fault.stage == "failure_receipt_append":
            raise OSError
        prefix = _append_event(parent_fd, receipt_fd, prefix, source, "failure_committed", {
            "failure_identity": _artifact_identity(failure_bytes, result=False), "failure_stage": failure_stage,
            "result_target_state": result_state, "operation_counts": dict(counts),
            "zero_counts": _zero_counts(), "false_claims": _false_claims(),
        }, None)
        validate_receipt_bytes(prefix, source_commit=source, failure_bytes=failure_bytes)
        _close_quietly(receipt_fd)
        receipt_fd = -1
        _close_quietly(parent_fd)
        return DevelopmentPublicationOutcome("development_publication_failed", source, _line_count(prefix), prefix, None, failure_bytes)
    except (OSError, LanguageMechanicsV4DevelopmentPublicationError):
        if receipt_fd >= 0:
            _close_quietly(receipt_fd)
        _close_quietly(parent_fd)
        return DevelopmentPublicationOutcome("development_publication_failed_receipt_incomplete", source, _line_count(prefix), prefix, None, failure_bytes)


def publish_fixed_development(*, source_commit: object) -> DevelopmentPublicationOutcome:
    source = _source(source_commit)
    if not _publisher_ready():
        raise _fail("study_v4_publication:source")
    _protocol_identities()
    _evaluator_identities()
    root = Path(__file__).absolute().parent.parent
    return _publish_in_directory(root / "tests" / "fixtures", source_commit=source)


_USAGE = "usage: language_mechanics_v4_development_publication --execute --source-commit <40-lowercase-hex>\n"


def main(argv: Sequence[str] | None = None) -> int:
    args: object = sys.argv[1:] if argv is None else argv
    if type(args) not in (list, tuple) or any(type(item) is not str for item in args):
        sys.stderr.write("study_v4_publication:cli\n")
        return 2
    if list(args) == ["--help"]:
        sys.stdout.write(_USAGE)
        return 0
    if len(args) != 3 or args[0] != "--execute" or args[1] != "--source-commit":
        sys.stderr.write("study_v4_publication:cli\n")
        return 2
    try:
        outcome = publish_fixed_development(source_commit=args[2])
    except LanguageMechanicsV4DevelopmentPublicationError as exc:
        sys.stderr.write(exc.code + "\n")
        return 2
    sys.stdout.write(outcome.status + "\n")
    return 0 if outcome.status == "development_publication_passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())

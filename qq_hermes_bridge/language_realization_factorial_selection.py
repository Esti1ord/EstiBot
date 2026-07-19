"""Locked source-bound wrapper for the one Phase-15 tracked selection run.

The Phase-15C study remains the sole scoring, contrast, bootstrap and gate
owner.  This module binds its exact selection result to reviewed repository
source and publishes one private aggregate artifact after a later source-freeze
commit unlocks both owners.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Mapping, Sequence

from . import language_realization_factorial_study as study


class LanguageFactorialSelectionError(ValueError):
    """Fixed content-free tracked-selection failure."""


def _failure(code: str) -> LanguageFactorialSelectionError:
    return LanguageFactorialSelectionError(f"language_factorial_selection:{code}")


class _ContentFreeArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise _failure("invalid_arguments")


PHASE15B_FIXTURE_FREEZE_COMMIT = "1fc6afec8593168476a8666dac2c3f9af2b93b46"
PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT = "cec7f9677e05f295e94f69c32f98df9d4b5eb213"
PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT = "24d315334059273543442d9fb13a63487761a1da"
PHASE15D_PROTOCOL_COMMIT = "44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916"

# These two fields change only in the later source-freeze anchor commit.
PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT = "529a37bbd1305102f690ddba3776313ffd211036"
TRACKED_SELECTION_AUTHORIZED = True

AUTHORITATIVE_MANIFEST_SHA256 = study.AUTHORITATIVE_MANIFEST_SHA256
AUTHORITATIVE_DEVELOPMENT_SHA256 = study.AUTHORITATIVE_DEVELOPMENT_SHA256
AUTHORITATIVE_SELECTION_SHA256 = study.AUTHORITATIVE_SELECTION_SHA256

FIXED_RESULT_RELATIVE = (
    "tests/fixtures/language_realization_factorial_selection_result.json"
)
FIXED_EXECUTION_RECEIPT_RELATIVE = (
    "tests/fixtures/language_realization_factorial_selection_execution_receipt.json"
)
FIXED_FAILURE_RELATIVE = (
    "tests/fixtures/language_realization_factorial_selection_failure.json"
)
_ROOT = Path(__file__).resolve().parent.parent
_COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
_SCHEMA = "language-realization-factorial-selection-v1"
_SIGNATURE_DOMAIN = b"qq-hermes/language-realization-factorial-selection/v1\0"
_RECEIPT_SCHEMA = "language-realization-factorial-selection-execution-receipt-v1"
_RECEIPT_SIGNATURE_DOMAIN = (
    b"qq-hermes/language-realization-factorial-selection/execution-receipt/v1\0"
)
_FAILURE_SCHEMA = "language-realization-factorial-selection-failure-v1"
_FAILURE_SIGNATURE_DOMAIN = (
    b"qq-hermes/language-realization-factorial-selection/failure/v1\0"
)

_SOURCE_BOUND_PATHS = (
    "qq_hermes_bridge/language_realization_factorial_fixture.py",
    "qq_hermes_bridge/language_realization_factorial_study.py",
    "qq_hermes_bridge/language_realization_factorial_selection.py",
    study.MANIFEST_RELATIVE,
    study.DEVELOPMENT_RELATIVE,
    study.SELECTION_RELATIVE,
)
_REQUIRED_ANCESTORS = (
    PHASE15B_FIXTURE_FREEZE_COMMIT,
    PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
    PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
    PHASE15D_PROTOCOL_COMMIT,
)
_ZERO_CALL_FIELDS = (
    "external_calls",
    "runtime_calls",
    "model_calls",
    "search_calls",
    "qq_calls",
    "network_calls",
)
_FINAL_ZERO_FIELDS = (
    "final_partition_access_count",
    "final_path_construction_count",
    "final_stat_probe_count",
    "final_open_count",
    "final_read_count",
    "final_hash_count",
    "final_utf8_decode_count",
    "final_json_decode_count",
)
_OUTER_KEYS = frozenset(
    {
        "schema",
        "schema_version",
        "status",
        "evidence_kind",
        "source_commit",
        "phase15b_fixture_freeze_commit",
        "phase15c_evaluator_implementation_commit",
        "phase15c_reviewed_source_anchor_commit",
        "phase15d_protocol_commit",
        "phase15d_wrapper_implementation_commit",
        "manifest_sha256",
        "development_sha256",
        "selection_sha256",
        "tracked_selection_execution_count",
        "nested_result_byte_count",
        "nested_result_sha256",
        "nested_replay_signature_sha256",
        "nested_aggregate",
        "condition_order",
        "soft_metric_order",
        "hard_metric_order",
        "contrast_order",
        "selection_gate_order",
        "case_count",
        "group_count",
        "session_count",
        "silence_case_count",
        "silence_candidate_count",
        "silence_parity_count",
        "condition_metrics",
        "case_level_contrast_means",
        "complete_group_bootstrap",
        "hierarchical_session_bootstrap",
        "selection_gates",
        "passed",
        "aggregate_privacy_verified",
        "exact_nested_replay_verified",
        "exact_outer_replay_verified",
        "real_chat_used",
        "human_preference_evidence",
        "runtime_integration",
        *_ZERO_CALL_FIELDS,
        *_FINAL_ZERO_FIELDS,
        "replay_signature_sha256",
    }
)


def _is_commit(value: object) -> bool:
    return type(value) is str and _COMMIT_RE.fullmatch(value) is not None


def _canonical_bytes(payload: Mapping[str, object]) -> bytes:
    if type(payload) is not dict:
        raise _failure("canonical_payload")
    try:
        return (
            json.dumps(
                payload,
                ensure_ascii=True,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
            + "\n"
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise _failure("canonical_payload") from exc


def _outer_signature(payload: Mapping[str, object]) -> str:
    unsigned = dict(payload)
    unsigned.pop("replay_signature_sha256", None)
    return hashlib.sha256(_SIGNATURE_DOMAIN + _canonical_bytes(unsigned)).hexdigest()


def _domain_signature(payload: Mapping[str, object], domain: bytes) -> str:
    unsigned = dict(payload)
    unsigned.pop("replay_signature_sha256", None)
    return hashlib.sha256(domain + _canonical_bytes(unsigned)).hexdigest()


def _aggregate_privacy_safe(value: object) -> bool:
    if not study.aggregate_privacy_safe(value):
        return False

    def visit(item: object) -> bool:
        if type(item) is str:
            lowered = item.lower()
            return (
                not item.startswith(("/", "~"))
                and re.match(r"[a-zA-Z]:[/\\]", item) is None
                and not lowered.startswith(("file:", "qq:"))
            )
        if type(item) is list:
            return all(visit(child) for child in item)
        if type(item) is dict:
            return all(visit(key) and visit(child) for key, child in item.items())
        return True

    return visit(value)


def _index_entries() -> dict[str, tuple[int, str]]:
    try:
        data = (study._git_directory() / "index").read_bytes()
    except OSError as exc:
        raise _failure("source_index") from exc
    if len(data) < 32 or data[:4] != b"DIRC":
        raise _failure("source_index")
    version = int.from_bytes(data[4:8], "big")
    count = int.from_bytes(data[8:12], "big")
    if version not in {2, 3} or count > 1_000_000:
        raise _failure("source_index")
    if hashlib.sha1(data[:-20]).digest() != data[-20:]:
        raise _failure("source_index")
    entries: dict[str, tuple[int, str]] = {}
    offset = 12
    limit = len(data) - 20
    for _ in range(count):
        start = offset
        if offset + 62 > limit:
            raise _failure("source_index")
        mode = int.from_bytes(data[offset + 24:offset + 28], "big")
        object_id = data[offset + 40:offset + 60].hex()
        flags = int.from_bytes(data[offset + 60:offset + 62], "big")
        offset += 62
        if flags & 0x4000:
            if version < 3 or offset + 2 > limit:
                raise _failure("source_index")
            offset += 2
        nul = data.find(b"\0", offset, limit)
        if nul < 0:
            raise _failure("source_index")
        try:
            name = data[offset:nul].decode("utf-8")
        except UnicodeError as exc:
            raise _failure("source_index") from exc
        if name in entries:
            raise _failure("source_index")
        entries[name] = (mode, object_id)
        entry_size = nul + 1 - start
        offset = start + ((entry_size + 7) // 8) * 8
    if offset > limit:
        raise _failure("source_index")
    return entries


def _required_anchors_are_ancestors(source_commit: str) -> bool:
    required = set(_REQUIRED_ANCESTORS)
    required.add(PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT)
    pending = [source_commit]
    visited: set[str] = set()
    while pending and required:
        commit = pending.pop()
        if commit in visited:
            continue
        visited.add(commit)
        required.discard(commit)
        _tree, parents = study._commit_tree_and_parents(commit)
        pending.extend(parents)
    return not required


def _head_mode_and_blob(relative_path: str, source_commit: str) -> tuple[int, str]:
    parts = tuple(part for part in relative_path.split("/") if part)
    if not parts or ".." in parts:
        raise _failure("source_scope")
    tree, _parents = study._commit_tree_and_parents(source_commit)
    for index, part in enumerate(parts):
        mode_text, object_id = study._tree_entry(tree, part)
        if index + 1 == len(parts):
            if mode_text not in {"100644", "100755"}:
                raise _failure("source_scope")
            return int(mode_text, 8), object_id
        if mode_text not in {"40000", "040000"}:
            raise _failure("source_scope")
        tree = object_id
    raise _failure("source_scope")


def _parents_are_real_directories(path: Path) -> bool:
    current = path.parent
    while True:
        try:
            info = current.lstat()
        except OSError as exc:
            raise _failure("source_scope") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            return False
        if current == _ROOT:
            return True
        if current == current.parent:
            return False
        current = current.parent


def _source_scope_is_clean(source_commit: str) -> bool:
    index = _index_entries()
    for relative in _SOURCE_BOUND_PATHS:
        path = _ROOT / relative
        try:
            if not _parents_are_real_directories(path):
                return False
            info = path.lstat()
            data = path.read_bytes()
            after = path.lstat()
        except OSError as exc:
            raise _failure("source_scope") from exc
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            != (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
        ):
            return False
        head_mode, head_blob = _head_mode_and_blob(relative, source_commit)
        entry = index.get(relative)
        if entry != (head_mode, head_blob):
            return False
        if bool(info.st_mode & stat.S_IXUSR) is not bool(head_mode & 0o111):
            return False
        worktree_blob = hashlib.sha1(
            b"blob " + str(len(data)).encode("ascii") + b"\0" + data
        ).hexdigest()
        if worktree_blob != head_blob:
            return False
    return True


def _validate_source_before_research_probe(source_commit: object) -> str:
    if not _is_commit(source_commit):
        raise _failure("source_commit")
    if not TRACKED_SELECTION_AUTHORIZED or not study.TRACKED_SELECTION_AUTHORIZED:
        raise _failure("tracked_selection_not_authorized")
    if not _is_commit(PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT) or (
        PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT == "0" * 40
    ):
        raise _failure("wrapper_commit_unpinned")
    head = study._repository_head_commit()
    if head != source_commit:
        raise _failure("source_not_head")
    if not _required_anchors_are_ancestors(source_commit):
        raise _failure("source_anchor_mismatch")
    if not _source_scope_is_clean(source_commit):
        raise _failure("source_scope_dirty")
    return source_commit


def _validate_nested_run(
    nested_run: study.LanguageFactorialRun,
    *,
    source_commit: str,
) -> dict[str, object]:
    if type(nested_run) is not study.LanguageFactorialRun:
        raise _failure("nested_contract")
    try:
        nested = json.loads(nested_run.result_bytes)
        reconstructed = study.LanguageFactorialRun(
            result_bytes=nested_run.result_bytes,
            result_sha256=nested_run.result_sha256,
            replay_signature_sha256=nested_run.replay_signature_sha256,
            passed=nested_run.passed,
        )
    except (TypeError, ValueError, study.LanguageFactorialStudyError) as exc:
        raise _failure("nested_contract") from exc
    if (
        type(nested) is not dict
        or reconstructed.result_bytes != nested_run.result_bytes
        or nested.get("partition") != "selection"
        or nested.get("source_commit") != source_commit
        or nested.get("tracked_selection_executed") is not True
        or nested.get("exact_inputs_verified") is not True
        or nested.get("manifest_sha256") != AUTHORITATIVE_MANIFEST_SHA256
        or nested.get("partition_sha256") != AUTHORITATIVE_SELECTION_SHA256
        or nested.get("condition_order") != list(study.CONDITION_ORDER)
        or nested.get("soft_metric_order") != list(study.SOFT_METRICS)
        or nested.get("hard_metric_order") != list(study.HARD_METRICS)
        or nested.get("contrast_order") != list(study.CONTRAST_ORDER)
        or nested.get("selection_gate_order") != list(study.SELECTION_GATE_ORDER)
        or nested.get("status")
        != (
            "selection_mechanics_passed"
            if nested_run.passed
            else "selection_mechanics_failed"
        )
        or nested.get("passed") is not nested_run.passed
        or nested.get("aggregate_privacy_verified") is not True
        or nested.get("final_partition_access_count") != 0
        or any(nested.get(name) != 0 for name in _ZERO_CALL_FIELDS)
        or nested.get("real_chat_used") is not False
        or nested.get("human_preference_evidence") is not False
        or nested.get("runtime_integration") is not False
        or not _aggregate_privacy_safe(nested)
    ):
        raise _failure("nested_contract")
    return nested


def _build_outer_payload(
    source_commit: str,
    nested_run: study.LanguageFactorialRun,
) -> dict[str, object]:
    if not _is_commit(source_commit):
        raise _failure("source_commit")
    nested = _validate_nested_run(nested_run, source_commit=source_commit)
    payload: dict[str, object] = {
        "schema": _SCHEMA,
        "schema_version": 1,
        "status": (
            "selection_mechanics_passed"
            if nested_run.passed
            else "selection_mechanics_failed"
        ),
        "evidence_kind": "source_bound_invented_authored_language_mechanics_only",
        "source_commit": source_commit,
        "phase15b_fixture_freeze_commit": PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": PHASE15D_PROTOCOL_COMMIT,
        "phase15d_wrapper_implementation_commit": PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "manifest_sha256": AUTHORITATIVE_MANIFEST_SHA256,
        "development_sha256": AUTHORITATIVE_DEVELOPMENT_SHA256,
        "selection_sha256": AUTHORITATIVE_SELECTION_SHA256,
        "tracked_selection_execution_count": 1,
        "nested_result_byte_count": len(nested_run.result_bytes),
        "nested_result_sha256": nested_run.result_sha256,
        "nested_replay_signature_sha256": nested_run.replay_signature_sha256,
        "nested_aggregate": nested,
        "condition_order": nested["condition_order"],
        "soft_metric_order": nested["soft_metric_order"],
        "hard_metric_order": nested["hard_metric_order"],
        "contrast_order": nested["contrast_order"],
        "selection_gate_order": nested["selection_gate_order"],
        "case_count": nested["case_count"],
        "group_count": nested["group_count"],
        "session_count": nested["session_count"],
        "silence_case_count": nested["silence_case_count"],
        "silence_candidate_count": nested["silence_candidate_count"],
        "silence_parity_count": nested["silence_parity_count"],
        "condition_metrics": nested["condition_metrics"],
        "case_level_contrast_means": nested["case_level_contrast_means"],
        "complete_group_bootstrap": nested["complete_group_bootstrap"],
        "hierarchical_session_bootstrap": nested["hierarchical_session_bootstrap"],
        "selection_gates": nested["selection_gates"],
        "passed": nested_run.passed,
        "aggregate_privacy_verified": True,
        "exact_nested_replay_verified": True,
        "exact_outer_replay_verified": True,
        "real_chat_used": False,
        "human_preference_evidence": False,
        "runtime_integration": False,
        **{name: 0 for name in _ZERO_CALL_FIELDS},
        **{name: 0 for name in _FINAL_ZERO_FIELDS},
    }
    if not _aggregate_privacy_safe(payload):
        raise _failure("aggregate_privacy")
    payload["replay_signature_sha256"] = _outer_signature(payload)
    return payload


def _validate_outer_payload(
    payload: object,
    *,
    result_bytes: bytes,
    nested_result_bytes: bytes,
) -> None:
    if type(payload) is not dict or set(payload) != _OUTER_KEYS:
        raise _failure("outer_contract")
    if (
        payload.get("schema") != _SCHEMA
        or type(payload.get("schema_version")) is not int
        or payload.get("schema_version") != 1
        or payload.get("evidence_kind")
        != "source_bound_invented_authored_language_mechanics_only"
        or not _is_commit(payload.get("source_commit"))
        or payload.get("phase15b_fixture_freeze_commit")
        != PHASE15B_FIXTURE_FREEZE_COMMIT
        or payload.get("phase15c_evaluator_implementation_commit")
        != PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT
        or payload.get("phase15c_reviewed_source_anchor_commit")
        != PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT
        or payload.get("phase15d_protocol_commit") != PHASE15D_PROTOCOL_COMMIT
        or payload.get("phase15d_wrapper_implementation_commit")
        != PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT
        or payload.get("manifest_sha256") != AUTHORITATIVE_MANIFEST_SHA256
        or payload.get("development_sha256") != AUTHORITATIVE_DEVELOPMENT_SHA256
        or payload.get("selection_sha256") != AUTHORITATIVE_SELECTION_SHA256
        or type(payload.get("tracked_selection_execution_count")) is not int
        or payload.get("tracked_selection_execution_count") != 1
    ):
        raise _failure("outer_identity")
    nested = payload.get("nested_aggregate")
    if type(nested) is not dict or study._canonical_bytes(nested) != nested_result_bytes:
        raise _failure("outer_nested")
    nested_sha = hashlib.sha256(nested_result_bytes).hexdigest()
    try:
        reconstructed = study.LanguageFactorialRun(
            result_bytes=nested_result_bytes,
            result_sha256=nested_sha,
            replay_signature_sha256=str(nested.get("replay_signature_sha256")),
            passed=bool(nested.get("passed")),
        )
    except study.LanguageFactorialStudyError as exc:
        raise _failure("outer_nested") from exc
    copied_fields = (
        "condition_order",
        "soft_metric_order",
        "hard_metric_order",
        "contrast_order",
        "selection_gate_order",
        "case_count",
        "group_count",
        "session_count",
        "silence_case_count",
        "silence_candidate_count",
        "silence_parity_count",
        "condition_metrics",
        "case_level_contrast_means",
        "complete_group_bootstrap",
        "hierarchical_session_bootstrap",
        "selection_gates",
    )
    if (
        nested.get("partition") != "selection"
        or nested.get("source_commit") != payload.get("source_commit")
        or nested.get("tracked_selection_executed") is not True
        or nested.get("exact_inputs_verified") is not True
        or payload.get("nested_result_byte_count") != len(nested_result_bytes)
        or payload.get("nested_result_sha256") != nested_sha
        or payload.get("nested_replay_signature_sha256")
        != reconstructed.replay_signature_sha256
        or any(payload.get(name) != nested.get(name) for name in copied_fields)
        or payload.get("passed") is not reconstructed.passed
        or payload.get("status")
        != (
            "selection_mechanics_passed"
            if reconstructed.passed
            else "selection_mechanics_failed"
        )
    ):
        raise _failure("outer_nested")
    if (
        payload.get("aggregate_privacy_verified") is not True
        or payload.get("exact_nested_replay_verified") is not True
        or payload.get("exact_outer_replay_verified") is not True
        or payload.get("real_chat_used") is not False
        or payload.get("human_preference_evidence") is not False
        or payload.get("runtime_integration") is not False
        or any(type(payload.get(name)) is not int or payload.get(name) != 0 for name in (*_ZERO_CALL_FIELDS, *_FINAL_ZERO_FIELDS))
        or payload.get("replay_signature_sha256") != _outer_signature(payload)
        or _canonical_bytes(payload) != result_bytes
        or not _aggregate_privacy_safe(payload)
    ):
        raise _failure("outer_contract")


@dataclass(frozen=True, slots=True)
class LanguageFactorialTrackedSelectionRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    nested_result_bytes: bytes
    nested_result_sha256: str
    nested_replay_signature_sha256: str
    source_commit: str
    passed: bool
    tracked_selection_execution_count: int

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or type(self.nested_result_bytes) is not bytes
            or not self.nested_result_bytes.endswith(b"\n")
            or type(self.result_sha256) is not str
            or _SHA256_RE.fullmatch(self.result_sha256) is None
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or type(self.nested_result_sha256) is not str
            or _SHA256_RE.fullmatch(self.nested_result_sha256) is None
            or hashlib.sha256(self.nested_result_bytes).hexdigest()
            != self.nested_result_sha256
            or type(self.replay_signature_sha256) is not str
            or _SHA256_RE.fullmatch(self.replay_signature_sha256) is None
            or type(self.nested_replay_signature_sha256) is not str
            or _SHA256_RE.fullmatch(self.nested_replay_signature_sha256) is None
            or not _is_commit(self.source_commit)
            or type(self.passed) is not bool
            or type(self.tracked_selection_execution_count) is not int
            or self.tracked_selection_execution_count != 1
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        _validate_outer_payload(
            payload,
            result_bytes=self.result_bytes,
            nested_result_bytes=self.nested_result_bytes,
        )
        if (
            payload.get("replay_signature_sha256") != self.replay_signature_sha256
            or payload.get("nested_result_sha256") != self.nested_result_sha256
            or payload.get("nested_replay_signature_sha256")
            != self.nested_replay_signature_sha256
            or payload.get("source_commit") != self.source_commit
            or payload.get("passed") is not self.passed
            or payload.get("tracked_selection_execution_count")
            != self.tracked_selection_execution_count
        ):
            raise _failure("run_contract")


def compose_tracked_selection(
    source_commit: str,
    nested_run: study.LanguageFactorialRun,
) -> LanguageFactorialTrackedSelectionRun:
    """Compose an in-memory envelope for implementation tests and review."""

    payload = _build_outer_payload(source_commit, nested_run)
    result_bytes = _canonical_bytes(payload)
    return LanguageFactorialTrackedSelectionRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=str(payload["replay_signature_sha256"]),
        nested_result_bytes=nested_run.result_bytes,
        nested_result_sha256=nested_run.result_sha256,
        nested_replay_signature_sha256=nested_run.replay_signature_sha256,
        source_commit=source_commit,
        passed=nested_run.passed,
        tracked_selection_execution_count=1,
    )


def _fixed_result_path() -> Path:
    return _ROOT / FIXED_RESULT_RELATIVE


def _fixed_execution_receipt_path() -> Path:
    return _ROOT / FIXED_EXECUTION_RECEIPT_RELATIVE


def _fixed_failure_path() -> Path:
    return _ROOT / FIXED_FAILURE_RELATIVE


def _require_execution_artifacts_absent() -> tuple[Path, Path, Path]:
    targets = (
        _fixed_result_path(),
        _fixed_execution_receipt_path(),
        _fixed_failure_path(),
    )
    for target in targets:
        try:
            target.lstat()
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise _failure("result_probe") from exc
        raise _failure("result_exists")
    return targets


def _receipt_payload(source_commit: str) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema": _RECEIPT_SCHEMA,
        "schema_version": 1,
        "status": "exact_selection_owner_entry_reserved",
        "source_commit": source_commit,
        "phase15b_fixture_freeze_commit": PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": PHASE15D_PROTOCOL_COMMIT,
        "phase15d_wrapper_implementation_commit": PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "tracked_selection_attempt_count": 1,
        "aggregate_privacy_verified": True,
        "real_chat_used": False,
        "human_preference_evidence": False,
        "runtime_integration": False,
        **{name: 0 for name in _ZERO_CALL_FIELDS},
        **{name: 0 for name in _FINAL_ZERO_FIELDS},
    }
    payload["replay_signature_sha256"] = _domain_signature(
        payload, _RECEIPT_SIGNATURE_DOMAIN
    )
    if not _aggregate_privacy_safe(payload):
        raise _failure("aggregate_privacy")
    return payload


def _failure_payload(source_commit: str, stage: str) -> dict[str, object]:
    if stage not in {"nested_execution", "outer_composition", "result_publish"}:
        raise _failure("failure_stage")
    payload: dict[str, object] = {
        "schema": _FAILURE_SCHEMA,
        "schema_version": 1,
        "status": "selection_execution_failed",
        "failure_stage": stage,
        "source_commit": source_commit,
        "phase15b_fixture_freeze_commit": PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": PHASE15D_PROTOCOL_COMMIT,
        "phase15d_wrapper_implementation_commit": PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "tracked_selection_execution_count": 1,
        "aggregate_privacy_verified": True,
        "real_chat_used": False,
        "human_preference_evidence": False,
        "runtime_integration": False,
        **{name: 0 for name in _ZERO_CALL_FIELDS},
        **{name: 0 for name in _FINAL_ZERO_FIELDS},
    }
    payload["replay_signature_sha256"] = _domain_signature(
        payload, _FAILURE_SIGNATURE_DOMAIN
    )
    if not _aggregate_privacy_safe(payload):
        raise _failure("aggregate_privacy")
    return payload


def _record_post_entry_failure(target: Path, source_commit: str, stage: str) -> None:
    payload = _failure_payload(source_commit, stage)
    try:
        _write_private_no_replace(target, _canonical_bytes(payload))
    except LanguageFactorialSelectionError as exc:
        raise _failure("failure_record_write") from exc


def _write_private_no_replace(target: Path, data: bytes) -> None:
    if type(target) is not type(Path()) or type(data) is not bytes or not data:
        raise _failure("output_contract")
    temporary: Path | None = None
    published_inode: tuple[int, int] | None = None
    descriptor: int | None = None
    directory_descriptor: int | None = None
    try:
        lexical_parent = target.parent.absolute()
        current = lexical_parent
        while current != current.parent:
            info = current.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise OSError
            current = current.parent
        parent = target.parent.resolve(strict=True)
        resolved = parent / target.name
        try:
            resolved.lstat()
        except FileNotFoundError:
            pass
        else:
            raise OSError
        temporary = parent / f".{target.name}.{os.getpid()}.{id(data):x}.tmp"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(temporary, flags, 0o600)
        written = os.write(descriptor, data)
        if type(written) is not int or written != len(data):
            raise OSError
        os.fsync(descriptor)
        os.close(descriptor)
        descriptor = None
        temp_info = temporary.lstat()
        if not stat.S_ISREG(temp_info.st_mode) or temp_info.st_nlink != 1:
            raise OSError
        published_inode = (temp_info.st_dev, temp_info.st_ino)
        os.link(temporary, resolved, follow_symlinks=False)
        target_info = resolved.lstat()
        if (
            target_info.st_dev != temp_info.st_dev
            or target_info.st_ino != temp_info.st_ino
            or target_info.st_nlink != 2
        ):
            raise OSError
        temporary.unlink()
        temporary = None
        directory_descriptor = os.open(
            parent,
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
        )
        os.fsync(directory_descriptor)
        final_info = resolved.lstat()
        if (
            not stat.S_ISREG(final_info.st_mode)
            or final_info.st_nlink != 1
            or stat.S_IMODE(final_info.st_mode) != 0o600
            or (final_info.st_dev, final_info.st_ino) != published_inode
            or resolved.read_bytes() != data
        ):
            raise OSError
    except OSError as exc:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
        if published_inode is not None and "resolved" in locals():
            try:
                info = resolved.lstat()
                if (info.st_dev, info.st_ino) == published_inode:
                    resolved.unlink()
            except OSError:
                pass
        raise _failure("output_write") from exc
    finally:
        if directory_descriptor is not None:
            try:
                os.close(directory_descriptor)
            except OSError:
                pass


def run_tracked_selection(source_commit: str) -> LanguageFactorialTrackedSelectionRun:
    """Enter the exact Phase-15C owner once and publish the fixed result."""

    source = _validate_source_before_research_probe(source_commit)
    target, receipt_target, failure_target = _require_execution_artifacts_absent()
    receipt = _receipt_payload(source)
    _write_private_no_replace(receipt_target, _canonical_bytes(receipt))
    try:
        nested_run = study.run_source_bound_selection(source)
    except Exception as exc:
        _record_post_entry_failure(failure_target, source, "nested_execution")
        raise _failure("nested_execution") from exc
    try:
        run = compose_tracked_selection(source, nested_run)
    except Exception as exc:
        _record_post_entry_failure(failure_target, source, "outer_composition")
        raise _failure("outer_composition") from exc
    try:
        _write_private_no_replace(target, run.result_bytes)
    except LanguageFactorialSelectionError as exc:
        _record_post_entry_failure(failure_target, source, "result_publish")
        raise _failure("result_publish") from exc
    return run


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ContentFreeArgumentParser(
        description="Single source-bound Phase-15 language-factorial selection"
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    raw_args = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parser.parse_args(raw_args)
    except LanguageFactorialSelectionError as exc:
        print(json.dumps({"status": str(exc)}, sort_keys=True, separators=(",", ":")))
        return 2
    if not args.execute:
        if raw_args:
            print('{"status":"language_factorial_selection:invalid_arguments"}')
            return 2
        print('{"status":"tracked_selection_not_executed"}')
        return 2
    if not _is_commit(args.source_commit):
        print('{"status":"source_commit_required"}')
        return 2
    if raw_args != ["--execute", "--source-commit", args.source_commit]:
        print('{"status":"language_factorial_selection:invalid_arguments"}')
        return 2
    try:
        run = run_tracked_selection(args.source_commit)
    except LanguageFactorialSelectionError as exc:
        print(json.dumps({"status": str(exc)}, sort_keys=True, separators=(",", ":")))
        return 2
    print(
        json.dumps(
            {
                "passed": run.passed,
                "result_sha256": run.result_sha256,
                "status": (
                    "selection_mechanics_passed"
                    if run.passed
                    else "selection_mechanics_failed"
                ),
                "tracked_selection_execution_count": 1,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0 if run.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

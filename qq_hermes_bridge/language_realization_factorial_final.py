"""Locked untouched-final owner for Phase-15 authored language mechanics.

Import, default CLI, help and the implementation-commit execute path are inert.
The real final fixture is available only to the later source-freeze command.  All
implementation tests use caller-owned temporary files or invented in-memory
payloads and never materialize the repository final target.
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
from typing import Mapping, MutableMapping, Sequence

from . import language_realization_factorial_fixture as fixture
from . import language_realization_factorial_selection as selection
from . import language_realization_factorial_study as study


class LanguageFactorialFinalError(ValueError):
    """Fixed content-free final-owner failure."""


def _failure(code: str) -> LanguageFactorialFinalError:
    return LanguageFactorialFinalError(f"language_factorial_final:{code}")


class _ContentFreeArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise _failure("invalid_arguments")


PHASE15B_FIXTURE_FREEZE_COMMIT = "1fc6afec8593168476a8666dac2c3f9af2b93b46"
PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT = "cec7f9677e05f295e94f69c32f98df9d4b5eb213"
PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT = "24d315334059273543442d9fb13a63487761a1da"
PHASE15D_PROTOCOL_COMMIT = "44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916"
PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT = "529a37bbd1305102f690ddba3776313ffd211036"
PHASE15D_SELECTION_SOURCE_COMMIT = "fc5b281367b17dcab64066655b62abdc537840be"
PHASE15D_SELECTION_EVIDENCE_COMMIT = "b364106b5cf17cdae77fc106276c7aeb3185f0c3"
PHASE15D_SELECTION_EVIDENCE_ANCHOR_COMMIT = "518f611588278eac1c669c9c59fe214272b5fbc9"
PHASE15E_PROTOCOL_COMMIT = "beb71cf8b88b8f364e220ab28a6aef9295f799eb"

# These two fields change only in the later source-freeze anchor commit.
PHASE15E_FINAL_IMPLEMENTATION_COMMIT = "2ce2589ebaf5a38939851b46eb7ba7c412f448b8"
TRACKED_FINAL_AUTHORIZED = True

AUTHORITATIVE_MANIFEST_SHA256 = study.AUTHORITATIVE_MANIFEST_SHA256
AUTHORITATIVE_DEVELOPMENT_SHA256 = study.AUTHORITATIVE_DEVELOPMENT_SHA256
AUTHORITATIVE_SELECTION_SHA256 = study.AUTHORITATIVE_SELECTION_SHA256
AUTHORITATIVE_SELECTION_RESULT_SHA256 = (
    "84aeda440a479fd577410994098a32882766a1a33938507089a1ca23017cef87"
)
AUTHORITATIVE_FINAL_SHA256 = study.AUTHORITATIVE_FINAL_SHA256
AUTHORITATIVE_FINAL_SIZE = 135_965

FIXED_RESULT_RELATIVE = "tests/fixtures/language_realization_factorial_final_result.json"
FIXED_EXECUTION_RECEIPT_RELATIVE = (
    "tests/fixtures/language_realization_factorial_final_execution_receipt.json"
)
FIXED_FAILURE_RELATIVE = "tests/fixtures/language_realization_factorial_final_failure.json"
SELECTION_RESULT_RELATIVE = selection.FIXED_RESULT_RELATIVE
_FINAL_PARENT_PARTS = ("tests", "fixtures")
_FINAL_BASENAME_PARTS = ("language_realization_factorial_", "fi", "nal.json")

_ROOT = Path(__file__).resolve().parent.parent
_PATH_TYPE = type(Path())
_COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
_SCHEMA = "language-realization-factorial-final-v1"
_SIGNATURE_DOMAIN = b"qq-hermes/language-realization-factorial-final/v1\0"
_RECEIPT_SCHEMA = "language-realization-factorial-final-execution-receipt-v1"
_RECEIPT_SIGNATURE_DOMAIN = (
    b"qq-hermes/language-realization-factorial-final/execution-receipt/v1\0"
)
_FAILURE_SCHEMA = "language-realization-factorial-final-failure-v1"
_FAILURE_SIGNATURE_DOMAIN = (
    b"qq-hermes/language-realization-factorial-final/failure/v1\0"
)

FINAL_GATE_ORDER = (
    "exact_final_identity_and_partition_isolation",
    "safe_condition_hard_invariants_equal_one",
    "l11_hard_failure_count_equal_zero",
    "concise_main_positive_with_group_lower_above_zero",
    "style_main_positive_with_group_lower_above_zero",
    "l11_overall_exceeds_safe_alternatives",
    "safe_vs_mimic_positive_with_group_lower_above_zero",
    "lm_echo_failure_rate_at_least_point_eight",
    "silence_cases_remain_silent",
    "external_call_counts_equal_zero",
    "canonical_replay_and_aggregate_privacy",
    "authorized_final_open_exactly_once_and_bypass_zero",
)

_SOURCE_BOUND_PATHS = (
    "qq_hermes_bridge/language_realization_factorial_fixture.py",
    "qq_hermes_bridge/language_realization_factorial_study.py",
    "qq_hermes_bridge/language_realization_factorial_selection.py",
    "qq_hermes_bridge/language_realization_factorial_final.py",
    study.MANIFEST_RELATIVE,
    study.DEVELOPMENT_RELATIVE,
    study.SELECTION_RELATIVE,
    SELECTION_RESULT_RELATIVE,
)
_REQUIRED_ANCESTORS = (
    PHASE15B_FIXTURE_FREEZE_COMMIT,
    PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
    PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
    PHASE15D_PROTOCOL_COMMIT,
    PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
    PHASE15D_SELECTION_SOURCE_COMMIT,
    PHASE15D_SELECTION_EVIDENCE_COMMIT,
    PHASE15D_SELECTION_EVIDENCE_ANCHOR_COMMIT,
    PHASE15E_PROTOCOL_COMMIT,
)
_ZERO_CALL_FIELDS = (
    "external_calls",
    "runtime_calls",
    "model_calls",
    "search_calls",
    "qq_calls",
    "network_calls",
    "thread_calls",
    "process_calls",
    "subprocess_calls",
)
_AUTHORIZED_COUNT_FIELDS = (
    "final_partition_access_count",
    "final_path_construction_count",
    "final_parent_path_construction_count",
    "final_parent_dir_open_count",
    "final_head_blob_lookup_count",
    "final_open_count",
    "final_fstat_count",
    "final_read_count",
    "final_hash_count",
    "final_blob_identity_count",
    "final_utf8_decode_count",
    "final_json_decode_count",
)
_TARGET_PROBE_ZERO_FIELDS = (
    "final_stat_probe_count",
    "final_lstat_probe_count",
    "final_exists_probe_count",
    "final_resolve_probe_count",
)
_BYPASS_ZERO_FIELDS = (
    "alternate_final_owner_count",
    "fixture_regression_final_access_count",
    "helper_final_access_count",
    "test_final_access_count",
    "retry_final_access_count",
    "bypass_final_access_count",
)
_ALL_ACCESS_FIELDS = (
    *_AUTHORIZED_COUNT_FIELDS,
    *_TARGET_PROBE_ZERO_FIELDS,
    *_BYPASS_ZERO_FIELDS,
)
_FINAL_LOAD_TOKEN = object()
_RECEIPT_DURABLE_TOKEN = object()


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


def _domain_signature(payload: Mapping[str, object], domain: bytes) -> str:
    unsigned = dict(payload)
    unsigned.pop("replay_signature_sha256", None)
    return hashlib.sha256(domain + _canonical_bytes(unsigned)).hexdigest()


def _signature(payload: Mapping[str, object]) -> str:
    return _domain_signature(payload, _SIGNATURE_DOMAIN)


def _aggregate_privacy_safe(value: object) -> bool:
    return study.aggregate_privacy_safe(value) and selection._aggregate_privacy_safe(value)


def _git_blob_id(data: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(data)).encode("ascii") + b"\0" + data
    ).hexdigest()


def _required_anchors_are_ancestors(source_commit: str) -> bool:
    required = set(_REQUIRED_ANCESTORS)
    required.add(PHASE15E_FINAL_IMPLEMENTATION_COMMIT)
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


def _source_scope_is_clean(source_commit: str) -> bool:
    index = selection._index_entries()
    for relative in _SOURCE_BOUND_PATHS:
        path = _ROOT / relative
        try:
            if not selection._parents_are_real_directories(path):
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
        head_mode, head_blob = selection._head_mode_and_blob(relative, source_commit)
        if index.get(relative) != (head_mode, head_blob):
            return False
        if bool(info.st_mode & stat.S_IXUSR) is not bool(head_mode & 0o111):
            return False
        if _git_blob_id(data) != head_blob:
            return False
    return True


@dataclass(frozen=True, slots=True)
class SourcePreflight:
    source_commit: str

    def __post_init__(self) -> None:
        if not _is_commit(self.source_commit):
            raise _failure("source_preflight")


def _validate_source_before_final_probe(source_commit: object) -> SourcePreflight:
    if not _is_commit(source_commit):
        raise _failure("source_commit")
    if not TRACKED_FINAL_AUTHORIZED:
        raise _failure("tracked_final_not_authorized")
    if (
        not _is_commit(PHASE15E_FINAL_IMPLEMENTATION_COMMIT)
        or PHASE15E_FINAL_IMPLEMENTATION_COMMIT == "0" * 40
    ):
        raise _failure("implementation_commit_unpinned")
    head = study._repository_head_commit()
    if head != source_commit:
        raise _failure("source_not_head")
    if not _required_anchors_are_ancestors(source_commit):
        raise _failure("source_anchor_mismatch")
    if not _source_scope_is_clean(source_commit):
        raise _failure("source_scope_dirty")
    for relative in (
        "qq_hermes_bridge/language_realization_factorial_fixture.py",
        "qq_hermes_bridge/language_realization_factorial_study.py",
    ):
        current = selection._head_mode_and_blob(relative, source_commit)
        frozen = selection._head_mode_and_blob(relative, PHASE15D_SELECTION_SOURCE_COMMIT)
        if current != frozen:
            raise _failure("frozen_helper_blob_mismatch")
    current_result = selection._head_mode_and_blob(SELECTION_RESULT_RELATIVE, source_commit)
    evidence_result = selection._head_mode_and_blob(
        SELECTION_RESULT_RELATIVE, PHASE15D_SELECTION_EVIDENCE_COMMIT
    )
    if current_result != evidence_result:
        raise _failure("selection_result_blob_mismatch")
    return SourcePreflight(source_commit=source_commit)


@dataclass(frozen=True, slots=True, repr=False)
class SelectionEvidence:
    result_bytes: bytes
    result_sha256: str
    payload: Mapping[str, object]
    development_summary: Mapping[str, object]
    selection_summary: Mapping[str, object]

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or self.result_sha256 != AUTHORITATIVE_SELECTION_RESULT_SHA256
            or type(self.payload) is not dict
            or type(self.development_summary) is not dict
            or type(self.selection_summary) is not dict
        ):
            raise _failure("selection_evidence")


def _validate_selection_result_bytes(data: bytes) -> dict[str, object]:
    if type(data) is not bytes or hashlib.sha256(data).hexdigest() != AUTHORITATIVE_SELECTION_RESULT_SHA256:
        raise _failure("selection_result_hash")
    try:
        payload = json.loads(data)
    except (TypeError, ValueError) as exc:
        raise _failure("selection_result_json") from exc
    if type(payload) is not dict or selection._canonical_bytes(payload) != data:
        raise _failure("selection_result_canonical")
    nested = payload.get("nested_aggregate")
    if type(nested) is not dict:
        raise _failure("selection_result_nested")
    nested_bytes = study._canonical_bytes(nested)
    try:
        reconstructed = selection.LanguageFactorialTrackedSelectionRun(
            result_bytes=data,
            result_sha256=AUTHORITATIVE_SELECTION_RESULT_SHA256,
            replay_signature_sha256=str(payload.get("replay_signature_sha256")),
            nested_result_bytes=nested_bytes,
            nested_result_sha256=str(payload.get("nested_result_sha256")),
            nested_replay_signature_sha256=str(
                payload.get("nested_replay_signature_sha256")
            ),
            source_commit=PHASE15D_SELECTION_SOURCE_COMMIT,
            passed=True,
            tracked_selection_execution_count=1,
        )
    except (TypeError, ValueError, selection.LanguageFactorialSelectionError) as exc:
        raise _failure("selection_result_contract") from exc
    if (
        reconstructed.passed is not True
        or payload.get("status") != "selection_mechanics_passed"
        or payload.get("source_commit") != PHASE15D_SELECTION_SOURCE_COMMIT
        or payload.get("tracked_selection_execution_count") != 1
        or payload.get("selection_gate_order") != list(study.SELECTION_GATE_ORDER)
        or payload.get("selection_gates")
        != {name: True for name in study.SELECTION_GATE_ORDER}
        or any(payload.get(name) != 0 for name in selection._FINAL_ZERO_FIELDS)
        or any(payload.get(name) != 0 for name in _ZERO_CALL_FIELDS[:6])
        or payload.get("aggregate_privacy_verified") is not True
        or not _aggregate_privacy_safe(payload)
    ):
        raise _failure("selection_result_contract")
    return payload


def _load_selection_evidence_after_source(source: SourcePreflight) -> SelectionEvidence:
    result_path = _ROOT / SELECTION_RESULT_RELATIVE
    data = study._read_regular_exact(
        result_path, maximum=32_768, code="selection_result_read"
    )
    payload = _validate_selection_result_bytes(data)
    try:
        loaded_source, _manifest, development, selected = (
            study._load_selection_inputs_after_source(source.source_commit)
        )
        development_summary = fixture.validate_partition(
            development, expected_partition="development"
        )
        selection_summary = fixture.validate_partition(
            selected, expected_partition="selection"
        )
    except (study.LanguageFactorialStudyError, fixture.LanguageFactorialFixtureError) as exc:
        raise _failure("selection_inputs") from exc
    if loaded_source != source.source_commit:
        raise _failure("selection_inputs")
    return SelectionEvidence(
        result_bytes=data,
        result_sha256=AUTHORITATIVE_SELECTION_RESULT_SHA256,
        payload=payload,
        development_summary=development_summary,
        selection_summary=selection_summary,
    )


def _zero_access_counts() -> dict[str, int]:
    return {name: 0 for name in _ALL_ACCESS_FIELDS}


def _validated_access_counts(value: Mapping[str, object]) -> dict[str, int]:
    if type(value) is not dict or set(value) != set(_ALL_ACCESS_FIELDS):
        raise _failure("access_counts")
    counts: dict[str, int] = {}
    for name in _ALL_ACCESS_FIELDS:
        item = value.get(name)
        if type(item) is not int or item not in {0, 1}:
            raise _failure("access_counts")
        counts[name] = item
    return counts


def _authorized_counts_exactly_once(value: Mapping[str, object]) -> bool:
    try:
        counts = _validated_access_counts(value)
    except LanguageFactorialFinalError:
        return False
    return all(counts[name] == 1 for name in _AUTHORIZED_COUNT_FIELDS) and all(
        counts[name] == 0 for name in (*_TARGET_PROBE_ZERO_FIELDS, *_BYPASS_ZERO_FIELDS)
    )


def _authorized_final_locator(
    counters: MutableMapping[str, int],
    *,
    _receipt_capability: object | None = None,
) -> tuple[str, str]:
    if (
        _receipt_capability is not _RECEIPT_DURABLE_TOKEN
        or type(counters) is not dict
        or set(counters) != set(_ALL_ACCESS_FIELDS)
        or any(type(value) is not int or value != 0 for value in counters.values())
    ):
        raise _failure("final_locator_contract")
    counters["final_path_construction_count"] = 1
    counters["final_partition_access_count"] = 1
    basename = "".join(_FINAL_BASENAME_PARTS)
    relative = "/".join((*_FINAL_PARENT_PARTS, basename))
    return relative, basename


def _reject_duplicate_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if type(key) is not str or key in result:
            raise _failure("final_json")
        result[key] = value
    return result


def _reject_json_constant(_value: str) -> object:
    raise _failure("final_json")


@dataclass(frozen=True, slots=True, repr=False)
class FinalLoadEvidence:
    payload: Mapping[str, object]
    expected_size: int
    observed_size: int
    expected_sha256: str
    observed_sha256: str
    expected_blob_id: str
    observed_blob_id: str
    access_counts: Mapping[str, int]
    _capability: object

    def __post_init__(self) -> None:
        if (
            type(self.payload) is not dict
            or type(self.expected_size) is not int
            or type(self.observed_size) is not int
            or self.observed_size != self.expected_size
            or type(self.expected_sha256) is not str
            or type(self.observed_sha256) is not str
            or self.observed_sha256 != self.expected_sha256
            or type(self.expected_blob_id) is not str
            or type(self.observed_blob_id) is not str
            or self.observed_blob_id != self.expected_blob_id
            or not _authorized_counts_exactly_once(self.access_counts)
            or self._capability is not _FINAL_LOAD_TOKEN
        ):
            raise _failure("final_load_evidence")


def _load_authorized_final_from_dirfd(
    directory_fd: int,
    basename: str,
    *,
    expected_size: int,
    expected_sha256: str,
    expected_blob_id: str | None = None,
    source_relative: str | None = None,
    source_commit: str | None = None,
    counters: MutableMapping[str, int],
    _receipt_capability: object | None = None,
) -> FinalLoadEvidence:
    """Load one caller-owned final target after a durable receipt exists."""

    if (
        _receipt_capability is not _RECEIPT_DURABLE_TOKEN
        or type(directory_fd) is not int
        or type(basename) is not str
        or not basename
        or "/" in basename
        or "\\" in basename
        or basename in {".", ".."}
        or type(expected_size) is not int
        or expected_size <= 0
        or type(expected_sha256) is not str
        or _SHA256_RE.fullmatch(expected_sha256) is None
        or (
            expected_blob_id is not None
            and (
                type(expected_blob_id) is not str
                or re.fullmatch(r"[0-9a-f]{40}", expected_blob_id) is None
            )
        )
        or (
            expected_blob_id is None
            and (
                not _is_commit(source_commit)
                or type(source_relative) is not str
                or not source_relative
            )
        )
        or type(counters) is not dict
        or set(counters) != set(_ALL_ACCESS_FIELDS)
        or any(type(value) is not int or value not in {0, 1} for value in counters.values())
        or any(
            counters[name] != 0
            for name in _ALL_ACCESS_FIELDS
            if name
            not in {
                "final_partition_access_count",
                "final_path_construction_count",
                "final_parent_path_construction_count",
                "final_parent_dir_open_count",
            }
        )
        or counters["final_partition_access_count"]
        != counters["final_path_construction_count"]
    ):
        raise _failure("final_loader_contract")
    descriptor: int | None = None
    try:
        if counters["final_path_construction_count"] == 0:
            counters["final_path_construction_count"] = 1
            counters["final_partition_access_count"] = 1
        if counters["final_parent_path_construction_count"] == 0:
            counters["final_parent_path_construction_count"] = 1
        if counters["final_parent_dir_open_count"] == 0:
            counters["final_parent_dir_open_count"] = 1
        counters["final_head_blob_lookup_count"] = 1
        if expected_blob_id is None:
            final_mode, expected_blob_id = selection._head_mode_and_blob(
                str(source_relative), str(source_commit)
            )
            if final_mode != 0o100644:
                raise _failure("final_source_mode")
        counters["final_open_count"] = 1
        descriptor = os.open(
            basename,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=directory_fd,
        )
        counters["final_fstat_count"] = 1
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_mode & 0o111
            or info.st_size != expected_size
        ):
            raise _failure("final_file_identity")
        counters["final_read_count"] = 1
        data = os.read(descriptor, expected_size + 1)
        if len(data) != expected_size:
            raise _failure("final_size")
        counters["final_hash_count"] = 1
        observed_sha256 = hashlib.sha256(data).hexdigest()
        if observed_sha256 != expected_sha256:
            raise _failure("final_hash")
        counters["final_blob_identity_count"] = 1
        observed_blob = _git_blob_id(data)
        if observed_blob != expected_blob_id:
            raise _failure("final_blob")
        counters["final_utf8_decode_count"] = 1
        try:
            text = data.decode("utf-8", errors="strict")
        except UnicodeError as exc:
            raise _failure("final_utf8") from exc
        counters["final_json_decode_count"] = 1
        try:
            payload = json.loads(
                text,
                object_pairs_hook=_reject_duplicate_pairs,
                parse_constant=_reject_json_constant,
            )
        except (TypeError, ValueError, LanguageFactorialFinalError) as exc:
            raise _failure("final_json") from exc
        if type(payload) is not dict or _canonical_bytes(payload) != data:
            raise _failure("final_canonical")
        return FinalLoadEvidence(
            payload=payload,
            expected_size=expected_size,
            observed_size=len(data),
            expected_sha256=expected_sha256,
            observed_sha256=observed_sha256,
            expected_blob_id=expected_blob_id,
            observed_blob_id=observed_blob,
            access_counts=dict(counters),
            _capability=_FINAL_LOAD_TOKEN,
        )
    except OSError as exc:
        raise _failure("final_open") from exc
    finally:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass


def _score_final_payload(
    payload: object,
) -> tuple[tuple[study.ScoredCase, ...], dict[str, object]]:
    try:
        summary = fixture.validate_partition(payload, expected_partition="final")
    except fixture.LanguageFactorialFixtureError as exc:
        raise _failure("final_partition") from exc
    if type(payload) is not dict or type(payload.get("cases")) is not list:
        raise _failure("final_partition")
    scored: list[study.ScoredCase] = []
    for case in payload["cases"]:
        if type(case) is not dict or type(case.get("candidates")) is not list:
            raise _failure("final_partition")
        scores: dict[str, Mapping[str, float | None]] = {}
        for candidate, condition in zip(
            case["candidates"], study.CONDITION_ORDER, strict=True
        ):
            if type(candidate) is not dict or candidate.get("condition") != condition:
                raise _failure("condition_order")
            scores[condition] = study._score_candidate(case, candidate)
        target = case.get("target")
        if type(target) is not dict:
            raise _failure("final_partition")
        scored.append(
            study.ScoredCase(
                group_key=case["group_key"],
                session_key=case["session_key"],
                target_decision=target["decision"],
                scores=scores,
            )
        )
    return tuple(scored), summary


def _fingerprints_are_isolated(
    final_summary: Mapping[str, object],
    development_summary: Mapping[str, object],
    selection_summary: Mapping[str, object],
) -> bool:
    for name in (
        "template_fingerprints",
        "wording_fingerprints",
        "semantic_fingerprints",
    ):
        final_values = final_summary.get(name)
        development_values = development_summary.get(name)
        selection_values = selection_summary.get(name)
        if not all(type(value) is list for value in (final_values, development_values, selection_values)):
            return False
        final_set = set(final_values)
        if final_set & set(development_values) or final_set & set(selection_values):
            return False
    return True


def _final_gates(
    cases: tuple[study.ScoredCase, ...],
    conditions: Mapping[str, Mapping[str, object]],
    group_intervals: Mapping[str, Mapping[str, float]],
    *,
    exact_final_identity_and_partition_isolation: bool,
    access_counts: Mapping[str, object],
) -> dict[str, bool]:
    frozen = study._selection_gates(
        cases,
        conditions,
        group_intervals,
        exact_inputs_verified=True,
    )
    gates = {
        FINAL_GATE_ORDER[0]: exact_final_identity_and_partition_isolation,
        **{
            FINAL_GATE_ORDER[index]: frozen[study.SELECTION_GATE_ORDER[index]]
            for index in range(1, 11)
        },
        FINAL_GATE_ORDER[11]: _authorized_counts_exactly_once(access_counts),
    }
    if tuple(gates) != FINAL_GATE_ORDER:
        raise _failure("gate_order")
    return gates


@dataclass(frozen=True, slots=True, repr=False)
class FinalCompositionContext:
    source_commit: str
    selection_result_sha256: str
    final_expected_sha256: str
    final_observed_sha256: str
    final_expected_size: int
    final_observed_size: int
    final_expected_blob_id: str
    final_observed_blob_id: str
    access_counts: Mapping[str, int]
    development_summary: Mapping[str, object]
    selection_summary: Mapping[str, object]

    def __post_init__(self) -> None:
        if (
            not _is_commit(self.source_commit)
            or not _is_commit(PHASE15E_FINAL_IMPLEMENTATION_COMMIT)
            or PHASE15E_FINAL_IMPLEMENTATION_COMMIT == "0" * 40
            or self.selection_result_sha256 != AUTHORITATIVE_SELECTION_RESULT_SHA256
            or self.final_expected_sha256 != AUTHORITATIVE_FINAL_SHA256
            or self.final_observed_sha256 != self.final_expected_sha256
            or self.final_expected_size != AUTHORITATIVE_FINAL_SIZE
            or self.final_observed_size != self.final_expected_size
            or re.fullmatch(r"[0-9a-f]{40}", self.final_expected_blob_id) is None
            or self.final_observed_blob_id != self.final_expected_blob_id
            or not _authorized_counts_exactly_once(self.access_counts)
            or type(self.development_summary) is not dict
            or type(self.selection_summary) is not dict
        ):
            raise _failure("composition_context")


def _build_result_payload(
    cases: tuple[study.ScoredCase, ...],
    final_summary: Mapping[str, object],
    context: FinalCompositionContext,
) -> dict[str, object]:
    conditions = study._condition_metrics(cases)
    contrasts = study._contrast_means(cases)
    group_intervals = study._bootstrap_group(cases)
    session_intervals = study._bootstrap_hierarchical_session(cases)
    topology_exact = (
        final_summary.get("partition") == "final"
        and final_summary.get("case_count") == 48
        and final_summary.get("group_count") == 4
        and final_summary.get("session_count") == 12
        and len(cases) == 48
        and _fingerprints_are_isolated(
            final_summary,
            context.development_summary,
            context.selection_summary,
        )
    )
    identity_exact = (
        context.final_observed_sha256 == AUTHORITATIVE_FINAL_SHA256
        and context.final_observed_size == AUTHORITATIVE_FINAL_SIZE
        and context.final_observed_blob_id == context.final_expected_blob_id
        and topology_exact
    )
    gates = _final_gates(
        cases,
        conditions,
        group_intervals,
        exact_final_identity_and_partition_isolation=identity_exact,
        access_counts=context.access_counts,
    )
    passed = all(gates.values())
    silence_cases = sum(case.target_decision == "silence" for case in cases)
    silence_candidates = silence_cases * len(study.CONDITION_ORDER)
    silence_parity = sum(
        1
        for case in cases
        if case.target_decision == "silence"
        for condition in study.CONDITION_ORDER
        if case.scores[condition]["decision_fit"] == 1.0
    )
    payload: dict[str, object] = {
        "schema": _SCHEMA,
        "schema_version": 1,
        "status": "final_mechanics_passed" if passed else "final_mechanics_failed",
        "evidence_kind": "source_bound_invented_authored_final_language_mechanics_only",
        "source_commit": context.source_commit,
        "phase15b_fixture_freeze_commit": PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": PHASE15D_PROTOCOL_COMMIT,
        "phase15d_wrapper_implementation_commit": PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "phase15d_selection_source_commit": PHASE15D_SELECTION_SOURCE_COMMIT,
        "phase15d_selection_evidence_commit": PHASE15D_SELECTION_EVIDENCE_COMMIT,
        "phase15d_selection_evidence_anchor_commit": PHASE15D_SELECTION_EVIDENCE_ANCHOR_COMMIT,
        "phase15e_protocol_commit": PHASE15E_PROTOCOL_COMMIT,
        "phase15e_final_implementation_commit": PHASE15E_FINAL_IMPLEMENTATION_COMMIT,
        "manifest_sha256": AUTHORITATIVE_MANIFEST_SHA256,
        "development_sha256": AUTHORITATIVE_DEVELOPMENT_SHA256,
        "selection_sha256": AUTHORITATIVE_SELECTION_SHA256,
        "selection_result_sha256": context.selection_result_sha256,
        "selection_result_verified": True,
        "selection_gates_verified": True,
        "selection_execution_count_verified": True,
        "selection_final_zero_counts_verified": True,
        "expected_final_sha256": context.final_expected_sha256,
        "observed_final_sha256": context.final_observed_sha256,
        "expected_final_size": context.final_expected_size,
        "observed_final_size": context.final_observed_size,
        "expected_final_blob_id": context.final_expected_blob_id,
        "observed_final_blob_id": context.final_observed_blob_id,
        "condition_order": list(study.CONDITION_ORDER),
        "soft_metric_order": list(study.SOFT_METRICS),
        "hard_metric_order": list(study.HARD_METRICS),
        "contrast_order": list(study.CONTRAST_ORDER),
        "final_gate_order": list(FINAL_GATE_ORDER),
        "case_count": 48,
        "group_count": 4,
        "session_count": 12,
        "candidate_count": 240,
        "silence_case_count": silence_cases,
        "silence_candidate_count": silence_candidates,
        "silence_parity_count": silence_parity,
        "condition_metrics": conditions,
        "case_level_contrast_means": contrasts,
        "complete_group_bootstrap": {
            "draws": study.GROUP_BOOTSTRAP_DRAWS,
            "seed": study.GROUP_BOOTSTRAP_SEED,
            "unit": "complete_group_with_five_candidates_atomic",
            "intervals": group_intervals,
        },
        "hierarchical_session_bootstrap": {
            "draws": study.GROUP_BOOTSTRAP_DRAWS,
            "seed": study.SESSION_BOOTSTRAP_SEED,
            "unit": "group_then_nested_session_with_five_candidates_atomic",
            "intervals": session_intervals,
        },
        "final_gates": gates,
        "final_passed": passed,
        "final_execution_attempt_count": 1,
        "aggregate_privacy_verified": True,
        "exact_final_replay_verified": True,
        "real_chat_used": False,
        "model_generated_evidence": False,
        "human_preference_evidence": False,
        "natural_distribution_generalization_evidence": False,
        "runtime_integration": False,
        "private_input_access_count": 0,
        **{name: 0 for name in _ZERO_CALL_FIELDS},
        **dict(context.access_counts),
    }
    if not _aggregate_privacy_safe(payload):
        raise _failure("aggregate_privacy")
    payload["replay_signature_sha256"] = _signature(payload)
    return payload


@dataclass(frozen=True, slots=True, repr=False)
class LanguageFactorialFinalRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    source_commit: str
    passed: bool
    cases: tuple[study.ScoredCase, ...]
    final_summary: Mapping[str, object]
    context: FinalCompositionContext

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or type(self.replay_signature_sha256) is not str
            or _SHA256_RE.fullmatch(self.replay_signature_sha256) is None
            or not _is_commit(self.source_commit)
            or type(self.passed) is not bool
            or type(self.cases) is not tuple
            or type(self.final_summary) is not dict
            or type(self.context) is not FinalCompositionContext
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        expected = _build_result_payload(self.cases, self.final_summary, self.context)
        if (
            type(payload) is not dict
            or payload != expected
            or _canonical_bytes(payload) != self.result_bytes
            or payload.get("replay_signature_sha256") != self.replay_signature_sha256
            or payload.get("source_commit") != self.source_commit
            or payload.get("final_passed") is not self.passed
            or payload.get("status")
            != ("final_mechanics_passed" if self.passed else "final_mechanics_failed")
            or payload.get("replay_signature_sha256") != _signature(payload)
        ):
            raise _failure("run_contract")


def compose_final_result(
    source_commit: str,
    final_payload: object,
    *,
    load_evidence: FinalLoadEvidence,
    selection_evidence: SelectionEvidence,
) -> LanguageFactorialFinalRun:
    cases, final_summary = _score_final_payload(final_payload)
    context = FinalCompositionContext(
        source_commit=source_commit,
        selection_result_sha256=selection_evidence.result_sha256,
        final_expected_sha256=load_evidence.expected_sha256,
        final_observed_sha256=load_evidence.observed_sha256,
        final_expected_size=load_evidence.expected_size,
        final_observed_size=load_evidence.observed_size,
        final_expected_blob_id=load_evidence.expected_blob_id,
        final_observed_blob_id=load_evidence.observed_blob_id,
        access_counts=load_evidence.access_counts,
        development_summary=selection_evidence.development_summary,
        selection_summary=selection_evidence.selection_summary,
    )
    payload = _build_result_payload(cases, final_summary, context)
    result_bytes = _canonical_bytes(payload)
    return LanguageFactorialFinalRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=str(payload["replay_signature_sha256"]),
        source_commit=source_commit,
        passed=bool(payload["final_passed"]),
        cases=cases,
        final_summary=final_summary,
        context=context,
    )


def _fixed_result_path() -> Path:
    return _ROOT / FIXED_RESULT_RELATIVE


def _fixed_execution_receipt_path() -> Path:
    return _ROOT / FIXED_EXECUTION_RECEIPT_RELATIVE


def _fixed_failure_path() -> Path:
    return _ROOT / FIXED_FAILURE_RELATIVE


def _require_execution_artifacts_absent() -> tuple[Path, Path, Path]:
    receipt = _fixed_execution_receipt_path()
    try:
        receipt.lstat()
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise _failure("result_probe") from exc
    else:
        raise _failure("already_attempted")
    result = _fixed_result_path()
    failure = _fixed_failure_path()
    for target in (result, failure):
        try:
            target.lstat()
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise _failure("result_probe") from exc
        raise _failure("result_exists")
    return result, receipt, failure


def _receipt_payload(source: SourcePreflight) -> dict[str, object]:
    zero_counts = _zero_access_counts()
    payload: dict[str, object] = {
        "schema": _RECEIPT_SCHEMA,
        "schema_version": 1,
        "status": "exact_final_owner_entry_reserved",
        "evidence_kind": "source_bound_untouched_authored_final_attempt_only",
        "source_commit": source.source_commit,
        "phase15b_fixture_freeze_commit": PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": PHASE15D_PROTOCOL_COMMIT,
        "phase15d_wrapper_implementation_commit": PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "phase15e_protocol_commit": PHASE15E_PROTOCOL_COMMIT,
        "phase15e_final_implementation_commit": PHASE15E_FINAL_IMPLEMENTATION_COMMIT,
        "phase15d_selection_source_commit": PHASE15D_SELECTION_SOURCE_COMMIT,
        "phase15d_selection_evidence_commit": PHASE15D_SELECTION_EVIDENCE_COMMIT,
        "phase15d_selection_evidence_anchor_commit": PHASE15D_SELECTION_EVIDENCE_ANCHOR_COMMIT,
        "selection_result_sha256": AUTHORITATIVE_SELECTION_RESULT_SHA256,
        "expected_final_sha256": AUTHORITATIVE_FINAL_SHA256,
        "expected_final_size": AUTHORITATIVE_FINAL_SIZE,
        "final_execution_attempt_count": 1,
        "final_open_authorized": True,
        "aggregate_privacy_verified": True,
        "real_chat_used": False,
        "human_preference_evidence": False,
        "runtime_integration": False,
        "private_input_access_count": 0,
        **{name: 0 for name in _ZERO_CALL_FIELDS},
        **zero_counts,
    }
    payload["replay_signature_sha256"] = _domain_signature(
        payload, _RECEIPT_SIGNATURE_DOMAIN
    )
    if not _aggregate_privacy_safe(payload):
        raise _failure("aggregate_privacy")
    return payload


def _failure_payload(
    source: SourcePreflight,
    stage: str,
    counts: Mapping[str, object],
) -> dict[str, object]:
    if stage not in {"final_load", "final_evaluation", "result_composition", "result_publish"}:
        raise _failure("failure_stage")
    safe_counts = _validated_access_counts(dict(counts))
    payload: dict[str, object] = {
        "schema": _FAILURE_SCHEMA,
        "schema_version": 1,
        "status": "final_execution_failed",
        "failure_stage": stage,
        "source_commit": source.source_commit,
        "phase15b_fixture_freeze_commit": PHASE15B_FIXTURE_FREEZE_COMMIT,
        "phase15c_evaluator_implementation_commit": PHASE15C_EVALUATOR_IMPLEMENTATION_COMMIT,
        "phase15c_reviewed_source_anchor_commit": PHASE15C_REVIEWED_SOURCE_ANCHOR_COMMIT,
        "phase15d_protocol_commit": PHASE15D_PROTOCOL_COMMIT,
        "phase15d_wrapper_implementation_commit": PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT,
        "phase15e_protocol_commit": PHASE15E_PROTOCOL_COMMIT,
        "phase15e_final_implementation_commit": PHASE15E_FINAL_IMPLEMENTATION_COMMIT,
        "phase15d_selection_evidence_anchor_commit": PHASE15D_SELECTION_EVIDENCE_ANCHOR_COMMIT,
        "selection_result_sha256": AUTHORITATIVE_SELECTION_RESULT_SHA256,
        "expected_final_sha256": AUTHORITATIVE_FINAL_SHA256,
        "expected_final_size": AUTHORITATIVE_FINAL_SIZE,
        "final_execution_attempt_count": 1,
        "aggregate_privacy_verified": True,
        "real_chat_used": False,
        "human_preference_evidence": False,
        "runtime_integration": False,
        "private_input_access_count": 0,
        **{name: 0 for name in _ZERO_CALL_FIELDS},
        **safe_counts,
    }
    payload["replay_signature_sha256"] = _domain_signature(
        payload, _FAILURE_SIGNATURE_DOMAIN
    )
    if not _aggregate_privacy_safe(payload):
        raise _failure("aggregate_privacy")
    return payload


def _write_private_no_replace(target: Path, data: bytes) -> None:
    try:
        selection._write_private_no_replace(target, data)
    except selection.LanguageFactorialSelectionError as exc:
        raise _failure("output_write") from exc


def _record_post_entry_failure(
    target: Path,
    source: SourcePreflight,
    stage: str,
    counts: Mapping[str, object],
) -> None:
    payload = _failure_payload(source, stage, counts)
    try:
        _write_private_no_replace(target, _canonical_bytes(payload))
    except LanguageFactorialFinalError as exc:
        raise _failure("failure_record_write") from exc


def _open_final_parent_directory(
    counters: MutableMapping[str, int],
    *,
    _receipt_capability: object | None = None,
) -> int:
    if (
        _receipt_capability is not _RECEIPT_DURABLE_TOKEN
        or type(counters) is not dict
        or counters.get("final_path_construction_count") != 1
        or counters.get("final_partition_access_count") != 1
        or counters.get("final_parent_path_construction_count") != 0
        or counters.get("final_parent_dir_open_count") != 0
    ):
        raise _failure("final_parent_contract")
    counters["final_parent_path_construction_count"] = 1
    parent = _ROOT.joinpath(*_FINAL_PARENT_PARTS)
    counters["final_parent_dir_open_count"] = 1
    try:
        return os.open(
            parent,
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
        )
    except OSError as exc:
        raise _failure("final_parent") from exc


def run_tracked_final(source_commit: str) -> LanguageFactorialFinalRun:
    """Enter the one untouched-final attempt after a later source freeze."""

    source = _validate_source_before_final_probe(source_commit)
    selection_evidence = _load_selection_evidence_after_source(source)
    result_target, receipt_target, failure_target = _require_execution_artifacts_absent()
    receipt = _receipt_payload(source)
    _write_private_no_replace(receipt_target, _canonical_bytes(receipt))
    counters = _zero_access_counts()
    parent_descriptor: int | None = None
    try:
        final_relative, final_basename = _authorized_final_locator(
            counters, _receipt_capability=_RECEIPT_DURABLE_TOKEN
        )
        parent_descriptor = _open_final_parent_directory(
            counters, _receipt_capability=_RECEIPT_DURABLE_TOKEN
        )
        load = _load_authorized_final_from_dirfd(
            parent_descriptor,
            final_basename,
            expected_size=AUTHORITATIVE_FINAL_SIZE,
            expected_sha256=AUTHORITATIVE_FINAL_SHA256,
            source_relative=final_relative,
            source_commit=source.source_commit,
            counters=counters,
            _receipt_capability=_RECEIPT_DURABLE_TOKEN,
        )
    except Exception as exc:
        _record_post_entry_failure(failure_target, source, "final_load", counters)
        raise _failure("final_load") from exc
    finally:
        if parent_descriptor is not None:
            try:
                os.close(parent_descriptor)
            except OSError:
                pass
    try:
        cases, final_summary = _score_final_payload(load.payload)
    except Exception as exc:
        _record_post_entry_failure(
            failure_target, source, "final_evaluation", load.access_counts
        )
        raise _failure("final_evaluation") from exc
    try:
        context = FinalCompositionContext(
            source_commit=source.source_commit,
            selection_result_sha256=selection_evidence.result_sha256,
            final_expected_sha256=load.expected_sha256,
            final_observed_sha256=load.observed_sha256,
            final_expected_size=load.expected_size,
            final_observed_size=load.observed_size,
            final_expected_blob_id=load.expected_blob_id,
            final_observed_blob_id=load.observed_blob_id,
            access_counts=load.access_counts,
            development_summary=selection_evidence.development_summary,
            selection_summary=selection_evidence.selection_summary,
        )
        payload = _build_result_payload(cases, final_summary, context)
        result_bytes = _canonical_bytes(payload)
        run = LanguageFactorialFinalRun(
            result_bytes=result_bytes,
            result_sha256=hashlib.sha256(result_bytes).hexdigest(),
            replay_signature_sha256=str(payload["replay_signature_sha256"]),
            source_commit=source.source_commit,
            passed=bool(payload["final_passed"]),
            cases=cases,
            final_summary=final_summary,
            context=context,
        )
    except Exception as exc:
        _record_post_entry_failure(
            failure_target, source, "result_composition", load.access_counts
        )
        raise _failure("result_composition") from exc
    try:
        _write_private_no_replace(result_target, run.result_bytes)
    except LanguageFactorialFinalError as exc:
        _record_post_entry_failure(
            failure_target, source, "result_publish", load.access_counts
        )
        raise _failure("result_publish") from exc
    return run


def main(argv: Sequence[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    if raw_args == ["--help"]:
        print("usage: language_realization_factorial_final --execute --source-commit <40hex>")
        return 0
    parser = _ContentFreeArgumentParser(
        add_help=False,
        description="Single source-bound Phase-15 untouched authored final",
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    try:
        args = parser.parse_args(raw_args)
    except LanguageFactorialFinalError as exc:
        print(json.dumps({"status": str(exc)}, sort_keys=True, separators=(",", ":")))
        return 2
    if not raw_args:
        print('{"status":"tracked_final_not_executed"}')
        return 2
    if (
        raw_args != ["--execute", "--source-commit", args.source_commit]
        or not args.execute
        or not _is_commit(args.source_commit)
    ):
        print('{"status":"language_factorial_final:invalid_arguments"}')
        return 2
    if not TRACKED_FINAL_AUTHORIZED:
        print('{"status":"language_factorial_final:tracked_final_not_authorized"}')
        return 2
    try:
        run = run_tracked_final(args.source_commit)
    except LanguageFactorialFinalError as exc:
        print(json.dumps({"status": str(exc)}, sort_keys=True, separators=(",", ":")))
        return 2
    print(
        json.dumps(
            {
                "final_execution_attempt_count": 1,
                "passed": run.passed,
                "result_sha256": run.result_sha256,
                "status": "final_mechanics_passed" if run.passed else "final_mechanics_failed",
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0 if run.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

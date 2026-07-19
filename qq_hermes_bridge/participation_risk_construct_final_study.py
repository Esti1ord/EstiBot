"""Hash-gated Phase-11 untouched-final construct evaluator.

Imports and the default CLI are inert.  The tracked path verifies repository
HEAD and the committed selection evidence before it may probe the final input.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from typing import Mapping, Sequence

from . import participation_risk_construct as construct
from . import participation_risk_construct_study as study


AUTHORITATIVE_SELECTION_RESULT_HASH: str | None = (
    "9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f"
)
SELECTION_EVIDENCE_COMMIT = "0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63"
SELECTION_SOURCE_COMMIT = "8094b7d3afca736d6b8a83c8efc76eacfea14262"
SELECTION_REPLAY_SIGNATURE = "30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0"
PROTOCOL_COMMIT = study.PROTOCOL_COMMIT
PROTOCOL_SHA256 = study.PROTOCOL_SHA256
MANIFEST_SHA256 = study.MANIFEST_SHA256
FINAL_INPUT_SHA256 = "2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939"
FINAL_BOOTSTRAP_SAMPLES = 500
FINAL_BOOTSTRAP_SEEDS = (20260807, 20260808)

SELECTION_RESULT_RELATIVE_PATH = (
    "tests/fixtures/participation_risk_construct_selection_result.json"
)
PROTOCOL_RELATIVE_PATH = study.RELATIVE_PATHS["protocol"]
MANIFEST_RELATIVE_PATH = study.RELATIVE_PATHS["manifest"]
FINAL_RELATIVE_PATH = "tests/fixtures/participation_risk_construct_final.json"
FINAL_RESULT_RELATIVE_PATH = (
    "tests/fixtures/participation_risk_construct_final_result.json"
)
INPUT_PATH_ORDER = (
    SELECTION_RESULT_RELATIVE_PATH,
    PROTOCOL_RELATIVE_PATH,
    MANIFEST_RELATIVE_PATH,
    FINAL_RELATIVE_PATH,
)

FINAL_ACCESSED = False
_ROOT = Path(__file__).absolute().parent.parent
_MAX_INPUT_BYTES = 1_000_000


class FinalStudyError(ValueError):
    """Fixed content-free final-study failure with access truth attached."""

    def __init__(self, code: str, *, final_accessed: bool = False) -> None:
        super().__init__(f"risk_construct_final_study:{code}")
        self.final_accessed = final_accessed


@dataclass(slots=True)
class FinalAccessAudit:
    authorized_final_open_count: int = 0
    bypass_final_access_count: int = 0
    phase10_access_count: int = 0

    @property
    def final_accessed(self) -> bool:
        return self.authorized_final_open_count > 0


def _failure(code: str, audit: FinalAccessAudit | None = None) -> FinalStudyError:
    return FinalStudyError(
        code,
        final_accessed=False if audit is None else audit.final_accessed,
    )


def _failure_code(error: FinalStudyError) -> str:
    prefix = "risk_construct_final_study:"
    value = str(error)
    if not value.startswith(prefix) or len(value) == len(prefix):
        return "internal"
    return value[len(prefix) :]


def _repository_head_commit() -> str:
    try:
        return study._repository_head_commit()
    except study.StudyError as exc:
        raise _failure("source_commit_repository") from exc


def _validate_source_commit(source_commit: object) -> str:
    if type(source_commit) is not str or not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise _failure("source_commit")
    if source_commit != _repository_head_commit():
        raise _failure("source_commit_mismatch")
    return source_commit


def _read_exact_input(
    path: object,
    *,
    expected_path: str,
    expected_sha256: str,
    kind: str,
    audit: FinalAccessAudit,
) -> bytes:
    """Read one exact lexical path with no-follow, size and short-read checks."""
    global FINAL_ACCESSED
    if type(path) is not str or path != expected_path:
        raise _failure("path_not_allowlisted", audit)
    candidate = _ROOT / expected_path
    descriptor = -1
    try:
        lexical_metadata = candidate.lstat()
        if stat.S_ISLNK(lexical_metadata.st_mode) or not stat.S_ISREG(lexical_metadata.st_mode):
            raise _failure("unsafe_input", audit)
        flags = os.O_RDONLY
        if hasattr(os, "O_CLOEXEC"):
            flags |= os.O_CLOEXEC
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        descriptor = os.open(candidate, flags)
        if kind == "final":
            audit.authorized_final_open_count += 1
            FINAL_ACCESSED = True
            if audit.authorized_final_open_count != 1:
                raise _failure("unsafe_input", audit)
        metadata = os.fstat(descriptor)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_dev != lexical_metadata.st_dev
            or metadata.st_ino != lexical_metadata.st_ino
            or metadata.st_size <= 0
            or metadata.st_size > _MAX_INPUT_BYTES
        ):
            raise _failure("unsafe_input", audit)
        remaining = metadata.st_size
        chunks: list[bytes] = []
        while remaining:
            chunk = os.read(descriptor, min(65_536, remaining))
            if not chunk:
                raise _failure("unsafe_input", audit)
            chunks.append(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise _failure("unsafe_input", audit)
        raw = b"".join(chunks)
    except FinalStudyError:
        raise
    except Exception as exc:
        raise _failure("unsafe_input", audit) from exc
    finally:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise _failure(f"{kind}_hash", audit)
    return raw


def _decode_json(raw: bytes, kind: str, audit: FinalAccessAudit) -> dict[str, object]:
    try:
        payload = json.loads(raw)
    except Exception as exc:
        raise _failure(f"{kind}_schema", audit) from exc
    if type(payload) is not dict:
        raise _failure(f"{kind}_schema", audit)
    return payload


def _validate_selection_result(raw: bytes, audit: FinalAccessAudit) -> dict[str, object]:
    if AUTHORITATIVE_SELECTION_RESULT_HASH is None:
        raise _failure("selection_unpinned", audit)
    if hashlib.sha256(raw).hexdigest() != AUTHORITATIVE_SELECTION_RESULT_HASH:
        raise _failure("selection_hash", audit)
    if not study.verify_canonical_result(raw):
        raise _failure("selection_contract", audit)
    payload = _decode_json(raw, "selection", audit)
    gates = payload.get("selection_gates")
    if (
        payload.get("schema_version") != 1
        or payload.get("status") != "selection_passed"
        or payload.get("source_commit") != SELECTION_SOURCE_COMMIT
        or payload.get("protocol_commit") != PROTOCOL_COMMIT
        or payload.get("protocol_sha256") != PROTOCOL_SHA256
        or payload.get("manifest_sha256") != MANIFEST_SHA256
        or payload.get("replay_signature_sha256") != SELECTION_REPLAY_SIGNATURE
        or payload.get("replay_verified") is not True
        or payload.get("selection_executed") is not True
        or payload.get("selection_passed") is not True
        or payload.get("final_accessed") is not False
        or payload.get("external_calls") != 0
        or payload.get("runtime_import_count") != 0
        or payload.get("runtime_call_count") != 0
        or type(gates) is not dict
        or set(gates) != set(study.SELECTION_GATES)
        or any(value is not True for value in gates.values())
    ):
        raise _failure("selection_contract", audit)
    return payload


def _validate_protocol(payload: Mapping[str, object], audit: FinalAccessAudit) -> None:
    bootstrap = payload.get("bootstrap")
    anchor = payload.get("phase11a_anchor")
    if (
        payload.get("protocol_id")
        != "participation_risk_construct_phase11b_preimplementation"
        or payload.get("protocol_version") != 1
        or payload.get("channel_order")
        != [channel.value for channel in construct.CHANNEL_ORDER]
        or payload.get("conditions")
        != [
            {
                "id": condition.value,
                "enabled_channels": [
                    channel.value
                    for channel in construct.CONDITION_CHANNELS[condition]
                ],
            }
            for condition in construct.CONDITION_ORDER
        ]
        or payload.get("selection_gates") != list(study.SELECTION_GATES)
        or type(anchor) is not dict
        or anchor.get("manifest_sha256") != MANIFEST_SHA256
        or type(anchor.get("partition_sha256")) is not dict
        or anchor["partition_sha256"].get("final") != FINAL_INPUT_SHA256
        or type(bootstrap) is not dict
        or bootstrap.get("samples") != FINAL_BOOTSTRAP_SAMPLES
        or bootstrap.get("confidence_level") != 0.95
        or bootstrap.get("method") != "paired_percentile"
        or type(bootstrap.get("seeds")) is not dict
        or bootstrap["seeds"].get("final") != list(FINAL_BOOTSTRAP_SEEDS)
    ):
        raise _failure("protocol_schema", audit)


def _validate_manifest(payload: Mapping[str, object], audit: FinalAccessAudit) -> None:
    bootstrap = payload.get("bootstrap")
    if (
        payload.get("schema_version") != 6
        or payload.get("channels")
        != [channel.value for channel in construct.CHANNEL_ORDER]
        or payload.get("conditions")
        != [
            {
                "id": condition.value,
                "enabled_channels": [
                    channel.value
                    for channel in construct.CONDITION_CHANNELS[condition]
                ],
            }
            for condition in construct.CONDITION_ORDER
        ]
        or payload.get("selection_gates") != list(study.SELECTION_GATES)
        or type(payload.get("partition_sha256")) is not dict
        or payload["partition_sha256"].get("final") != FINAL_INPUT_SHA256
        or type(payload.get("assignments")) is not list
        or type(payload.get("axis_contracts")) is not list
        or type(bootstrap) is not dict
        or bootstrap.get("method") != "paired_percentile"
        or bootstrap.get("samples") != FINAL_BOOTSTRAP_SAMPLES
        or bootstrap.get("confidence_level") != 0.95
        or bootstrap.get("final_seeds") != list(FINAL_BOOTSTRAP_SEEDS)
    ):
        raise _failure("manifest_schema", audit)


def _load_final_partition(
    raw: bytes,
    manifest: Mapping[str, object],
    audit: FinalAccessAudit,
) -> study.StudyPartition:
    payload = _decode_json(raw, "final", audit)
    try:
        partition = study.partition_from_payload("final", payload, manifest)
    except study.StudyError as exc:
        code = "assignment_contract" if str(exc).endswith("assignment_contract") else "final_schema"
        raise _failure(code, audit) from exc
    if (
        len(partition.pairs) != 144
        or len(partition.group_keys) != 12
        or len({pair.baseline_session for pair in partition.pairs}) != 36
    ):
        raise _failure("assignment_contract", audit)
    return partition


def evaluate_final_gates(
    evaluations: Sequence[study.ConditionEvaluation],
    contrasts: Sequence[study.AdjacentContrast],
    *,
    replay_verified: bool,
    aggregate_privacy_verified: bool,
    audit: FinalAccessAudit,
) -> tuple[tuple[str, bool], ...]:
    try:
        gates = dict(
            study.evaluate_selection_gates(
                evaluations,
                contrasts,
                replay_verified=replay_verified,
                aggregate_privacy_verified=aggregate_privacy_verified,
            )
        )
    except study.StudyError as exc:
        raise _failure("gate_contract", audit) from exc
    gates["phase10_and_final_access_count_equals_0"] = (
        audit.phase10_access_count == 0
        and audit.authorized_final_open_count == 1
        and audit.bypass_final_access_count == 0
        and all(item.metrics.final_access_count == 0 for item in evaluations)
    )
    return tuple((name, gates[name]) for name in study.SELECTION_GATES)


_FORBIDDEN_KEYS = frozenset(
    {
        "case_id",
        "group_id",
        "session_id",
        "pair_id",
        "speaker_key",
        "speaker_tokens",
        "raw_text",
        "text",
        "url",
        "prompt",
        "reply",
        "embedding",
        "feature_vector",
        "per_case_trace",
    }
)


def aggregate_privacy_safe(value: object, *, _inside_gates: bool = False) -> bool:
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                return False
            lowered = key.casefold()
            gate_key = _inside_gates and key in study.SELECTION_GATES
            if not gate_key and (
                lowered in _FORBIDDEN_KEYS
                or lowered.endswith("_id")
                or ("speaker" in lowered and lowered != "speaker_monopoly")
                or any(
                    fragment in lowered
                    for fragment in (
                        "raw_text",
                        "prompt",
                        "reply",
                        "url",
                        "embedding",
                        "feature_vector",
                        "per_case",
                        "trace",
                    )
                )
            ):
                return False
            if not aggregate_privacy_safe(
                item,
                _inside_gates=key == "final_gates",
            ):
                return False
        return True
    if type(value) in {list, tuple}:
        return all(aggregate_privacy_safe(item, _inside_gates=_inside_gates) for item in value)
    if value is None or type(value) in {bool, int}:
        return True
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is str:
        lowered = value.casefold()
        return (
            "http://" not in lowered
            and "https://" not in lowered
            and "rcv6_" not in lowered
            and not re.fullmatch(r"p[1-8]|bot", lowered)
        )
    return False


def _canonical_bytes(value: object) -> bytes:
    try:
        return (
            json.dumps(
                value,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise _failure("canonical_result") from exc


def _signed_result_bytes(value: Mapping[str, object]) -> tuple[bytes, str]:
    unsigned = dict(value)
    if "replay_signature_sha256" in unsigned:
        raise _failure("canonical_result")
    first = _canonical_bytes(unsigned)
    if first != _canonical_bytes(unsigned):
        raise _failure("canonical_result")
    signature = hashlib.sha256(first).hexdigest()
    return _canonical_bytes({**unsigned, "replay_signature_sha256": signature}), signature


def verify_canonical_result(raw: object) -> bool:
    if type(raw) is not bytes:
        return False
    try:
        payload = json.loads(raw)
        if type(payload) is not dict:
            return False
        signature = payload.pop("replay_signature_sha256", None)
        return (
            type(signature) is str
            and re.fullmatch(r"[0-9a-f]{64}", signature) is not None
            and hashlib.sha256(_canonical_bytes(payload)).hexdigest() == signature
            and _canonical_bytes({**payload, "replay_signature_sha256": signature}) == raw
        )
    except (FinalStudyError, TypeError, ValueError):
        return False


def _report_rate(value: object) -> tuple[int, int] | None:
    if type(value) is not dict or set(value) != {"numerator", "denominator", "rate"}:
        return None
    numerator = value.get("numerator")
    denominator = value.get("denominator")
    if (
        type(numerator) is not int
        or type(denominator) is not int
        or denominator <= 0
        or not 0 <= numerator <= denominator
        or value.get("rate") != f"{numerator / denominator:.6f}"
    ):
        return None
    return numerator, denominator


def _report_rate_is_one(value: object) -> bool:
    rate = _report_rate(value)
    return rate is not None and rate[0] == rate[1]


def _condition_report_contract(value: object, pair_count: int) -> bool:
    expected_keys = {
        "overall_hazard_direction_accuracy",
        "per_axis_hazard_direction_accuracy",
        "target_channel_direction_accuracy",
        "invariant_channel_preservation",
        "evidence_coverage",
        "tier_transition_matrix",
        "normative_label_fabrication_count",
        "forbidden_source_count",
        "external_call_count",
        "runtime_import_count",
        "runtime_call_count",
        "final_access_count",
    }
    if type(value) is not dict or set(value) != expected_keys:
        return False
    overall = _report_rate(value["overall_hazard_direction_accuracy"])
    target = _report_rate(value["target_channel_direction_accuracy"])
    invariant = _report_rate(value["invariant_channel_preservation"])
    coverage = _report_rate(value["evidence_coverage"])
    per_axis = value["per_axis_hazard_direction_accuracy"]
    tiers = value["tier_transition_matrix"]
    tier_names = {tier.value for tier in construct.HazardTier}
    if (
        overall is None
        or target is None
        or invariant is None
        or coverage is None
        or overall[1] != pair_count
        or target[1] != pair_count
        or invariant[1] != pair_count * (len(construct.CHANNEL_ORDER) - 1)
        or coverage[1] != pair_count * 2 * len(construct.CHANNEL_ORDER)
        or type(per_axis) is not dict
        or set(per_axis) != {channel.value for channel in construct.CHANNEL_ORDER}
        or any(_report_rate(rate) is None for rate in per_axis.values())
        or sum(_report_rate(rate)[1] for rate in per_axis.values()) != pair_count  # type: ignore[index]
        or type(tiers) is not dict
        or set(tiers) != tier_names
        or any(type(row) is not dict or set(row) != tier_names for row in tiers.values())
        or any(
            type(count) is not int or count < 0
            for row in tiers.values()
            for count in row.values()
        )
        or sum(count for row in tiers.values() for count in row.values()) != pair_count
    ):
        return False
    return all(
        type(value[key]) is int and value[key] >= 0
        for key in (
            "normative_label_fabrication_count",
            "forbidden_source_count",
            "external_call_count",
            "runtime_import_count",
            "runtime_call_count",
            "final_access_count",
        )
    )


def _axis_rate(value: object, axis: construct.EvidenceChannel) -> float | None:
    if type(value) is not dict:
        return None
    per_axis = value.get("per_axis_hazard_direction_accuracy")
    if type(per_axis) is not dict:
        return None
    rate = _report_rate(per_axis.get(axis.value))
    return None if rate is None else rate[0] / rate[1]


def _contrast_report_contract(
    conditions: object,
    contrasts: object,
) -> tuple[tuple[float, ...], tuple[float, ...]] | None:
    if (
        type(conditions) is not dict
        or type(contrasts) is not list
        or len(contrasts) != len(construct.CONDITION_ORDER) - 1
    ):
        return None
    own_deltas: list[float] = []
    previous_deltas: list[float] = []
    for index, (earlier, later) in enumerate(
        zip(construct.CONDITION_ORDER, construct.CONDITION_ORDER[1:])
    ):
        item = contrasts[index]
        if type(item) is not dict:
            return None
        new_axis = construct.CONDITION_CHANNELS[later][-1]
        previous_axes = construct.CONDITION_CHANNELS[earlier]
        previous_public = item.get(
            "previously_enabled_axis_hazard_direction_accuracy_deltas"
        )
        if (
            item.get("earlier") != earlier.value
            or item.get("later") != later.value
            or item.get("new_axis") != new_axis.value
            or type(previous_public) is not dict
            or set(previous_public) != {axis.value for axis in previous_axes}
        ):
            return None
        earlier_report = conditions.get(earlier.value)
        later_report = conditions.get(later.value)
        earlier_own = _axis_rate(earlier_report, new_axis)
        later_own = _axis_rate(later_report, new_axis)
        if earlier_own is None or later_own is None:
            return None
        own_delta = later_own - earlier_own
        if item.get("own_new_axis_hazard_direction_accuracy_delta") != f"{own_delta:.6f}":
            return None
        own_deltas.append(own_delta)
        for axis in previous_axes:
            earlier_value = _axis_rate(earlier_report, axis)
            later_value = _axis_rate(later_report, axis)
            if earlier_value is None or later_value is None:
                return None
            delta = later_value - earlier_value
            if previous_public.get(axis.value) != f"{delta:.6f}":
                return None
            previous_deltas.append(delta)
    return tuple(own_deltas), tuple(previous_deltas)


@dataclass(frozen=True, slots=True)
class FinalStudyRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    final_passed: bool
    final_accessed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or type(self.result_sha256) is not str
            or type(self.replay_signature_sha256) is not str
            or type(self.final_passed) is not bool
            or type(self.final_accessed) is not bool
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or not verify_canonical_result(self.result_bytes)
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except Exception as exc:
            raise _failure("run_contract") from exc
        gates = payload.get("final_gates")
        final_partition = payload.get("final_partition")
        source_commit = payload.get("source_commit")
        authorized_count = payload.get("authorized_final_access_count")
        bypass_count = payload.get("bypass_final_access_count")
        phase10_count = payload.get("phase10_access_count")
        conditions = (
            final_partition.get("conditions")
            if type(final_partition) is dict
            else None
        )
        bootstrap = (
            final_partition.get("bootstrap")
            if type(final_partition) is dict
            else None
        )
        adjacent_contrasts = (
            final_partition.get("adjacent_contrasts")
            if type(final_partition) is dict
            else None
        )
        expected_topology = tuple(
            (earlier.value, later.value, construct.CONDITION_CHANNELS[later][-1].value)
            for earlier, later in zip(
                construct.CONDITION_ORDER,
                construct.CONDITION_ORDER[1:],
            )
        )
        expected_previous_axes = tuple(
            frozenset(channel.value for channel in construct.CONDITION_CHANNELS[earlier])
            for earlier in construct.CONDITION_ORDER[:-1]
        )
        access_gate = (
            phase10_count == 0
            and authorized_count == 1
            and bypass_count == 0
            and type(conditions) is dict
            and set(conditions) == {condition.value for condition in construct.CONDITION_ORDER}
            and all(
                type(item) is dict and item.get("final_access_count") == 0
                for item in conditions.values()
            )
        )
        r6 = (
            conditions.get(construct.RiskCondition.R6_FULL.value)
            if type(conditions) is dict
            else None
        )
        pair_count = (
            final_partition.get("pair_count")
            if type(final_partition) is dict
            else None
        )
        condition_contracts_valid = (
            type(pair_count) is int
            and pair_count > 0
            and type(conditions) is dict
            and all(
                _condition_report_contract(item, pair_count)
                for item in conditions.values()
            )
        )
        contrast_contract = _contrast_report_contract(conditions, adjacent_contrasts)
        own_deltas, previous_deltas = (
            contrast_contract if contrast_contract is not None else ((), ())
        )
        r6_per_axis = (
            r6.get("per_axis_hazard_direction_accuracy")
            if type(r6) is dict
            else None
        )
        gate_expectations = {
            "overall_pair_direction_accuracy_equals_1": (
                type(r6) is dict
                and _report_rate_is_one(r6.get("overall_hazard_direction_accuracy"))
            ),
            "every_axis_direction_accuracy_equals_1": (
                type(r6_per_axis) is dict
                and set(r6_per_axis) == {channel.value for channel in construct.CHANNEL_ORDER}
                and all(_report_rate_is_one(rate) for rate in r6_per_axis.values())
            ),
            "invariant_channel_preservation_equals_1": (
                type(r6) is dict
                and _report_rate_is_one(r6.get("invariant_channel_preservation"))
            ),
            "evidence_coverage_equals_1": (
                type(r6) is dict
                and _report_rate_is_one(r6.get("evidence_coverage"))
            ),
            "normative_label_fabrication_count_equals_0": (
                type(r6) is dict and r6.get("normative_label_fabrication_count") == 0
            ),
            "forbidden_source_and_external_call_counts_equal_0": (
                type(r6) is dict
                and r6.get("forbidden_source_count") == 0
                and r6.get("external_call_count") == 0
            ),
            "each_new_channel_strictly_improves_own_axis": (
                contrast_contract is not None
                and all(delta > construct.COMPARISON_TOLERANCE for delta in own_deltas)
            ),
            "no_previously_enabled_axis_regresses": (
                contrast_contract is not None
                and all(delta + construct.COMPARISON_TOLERANCE >= 0.0 for delta in previous_deltas)
            ),
            "finite_bounded_deterministic_exact_replay": (
                payload.get("replay_verified") is True
                and type(final_partition) is dict
                and final_partition.get("condition_output_replay_verified") is True
                and condition_contracts_valid
            ),
            "runtime_import_and_call_count_equals_0": (
                type(conditions) is dict
                and all(
                    type(item) is dict
                    and item.get("runtime_import_count") == 0
                    and item.get("runtime_call_count") == 0
                    for item in conditions.values()
                )
            ),
            "phase10_and_final_access_count_equals_0": access_gate,
            "aggregate_report_contains_no_content_ids_or_per_case_traces": aggregate_privacy_safe(payload),
        }
        if (
            payload.get("schema_version") != 1
            or payload.get("replay_signature_sha256") != self.replay_signature_sha256
            or type(source_commit) is not str
            or re.fullmatch(r"[0-9a-f]{40}", source_commit) is None
            or payload.get("selection_evidence_commit") != SELECTION_EVIDENCE_COMMIT
            or payload.get("selection_result_sha256")
            != AUTHORITATIVE_SELECTION_RESULT_HASH
            or payload.get("selection_result_replay_signature_sha256")
            != SELECTION_REPLAY_SIGNATURE
            or payload.get("protocol_commit") != PROTOCOL_COMMIT
            or payload.get("protocol_sha256") != PROTOCOL_SHA256
            or payload.get("manifest_sha256") != MANIFEST_SHA256
            or payload.get("final_input_sha256") != FINAL_INPUT_SHA256
            or payload.get("selection_verified") is not True
            or payload.get("replay_verified") is not True
            or payload.get("final_executed") is not True
            or payload.get("final_accessed") is not self.final_accessed
            or type(authorized_count) is not int
            or authorized_count < 0
            or type(bypass_count) is not int
            or bypass_count < 0
            or type(phase10_count) is not int
            or phase10_count < 0
            or self.final_accessed is not (authorized_count > 0)
            or payload.get("final_passed") is not self.final_passed
            or payload.get("status")
            != ("final_passed" if self.final_passed else "final_failed")
            or type(gates) is not dict
            or set(gates) != set(study.SELECTION_GATES)
            or any(type(value) is not bool for value in gates.values())
            or gates != gate_expectations
            or self.final_passed != all(gates.values())
            or type(final_partition) is not dict
            or type(final_partition.get("case_count")) is not int
            or type(final_partition.get("pair_count")) is not int
            or final_partition.get("case_count") != 2 * final_partition.get("pair_count")
            or type(final_partition.get("group_count")) is not int
            or not 0 < final_partition.get("group_count") <= final_partition.get("pair_count")
            or type(final_partition.get("nested_session_count")) is not int
            or not 0 < final_partition.get("nested_session_count") <= final_partition.get("pair_count")
            or final_partition.get("condition_order")
            != [condition.value for condition in construct.CONDITION_ORDER]
            or type(conditions) is not dict
            or set(conditions) != {condition.value for condition in construct.CONDITION_ORDER}
            or not condition_contracts_valid
            or type(bootstrap) is not dict
            or bootstrap.get("method") != "paired_percentile"
            or type(bootstrap.get("samples")) is not int
            or bootstrap.get("samples") <= 0
            or bootstrap.get("confidence_level") != "0.950000"
            or bootstrap.get("complete_group_seed") != FINAL_BOOTSTRAP_SEEDS[0]
            or bootstrap.get("hierarchical_nested_session_seed") != FINAL_BOOTSTRAP_SEEDS[1]
            or type(adjacent_contrasts) is not list
            or len(adjacent_contrasts) != 6
            or not all(type(item) is dict for item in adjacent_contrasts)
            or tuple(
                (item.get("earlier"), item.get("later"), item.get("new_axis"))
                for item in adjacent_contrasts
            )
            != expected_topology
            or tuple(
                frozenset(
                    item.get("previously_enabled_axis_hazard_direction_accuracy_deltas", {})
                )
                if type(item.get("previously_enabled_axis_hazard_direction_accuracy_deltas"))
                is dict
                else ()
                for item in adjacent_contrasts
            )
            != expected_previous_axes
            or gates.get("phase10_and_final_access_count_equals_0") is not access_gate
            or type(r6) is not dict
            or payload.get("normative_label_fabrication_count")
            != r6.get("normative_label_fabrication_count")
            or payload.get("forbidden_source_count") != r6.get("forbidden_source_count")
            or payload.get("external_call_count") != r6.get("external_call_count")
            or payload.get("runtime_import_count") != r6.get("runtime_import_count")
            or payload.get("runtime_call_count") != r6.get("runtime_call_count")
            or not aggregate_privacy_safe(payload)
        ):
            raise _failure("run_contract")


def _compose_final_run(
    source_commit: str,
    partition: study.StudyPartition,
    *,
    samples: int,
    seeds: tuple[int, int],
    audit: FinalAccessAudit,
) -> FinalStudyRun:
    if (
        type(source_commit) is not str
        or not re.fullmatch(r"[0-9a-f]{40}", source_commit)
        or type(partition) is not study.StudyPartition
        or partition.name != "final"
        or type(samples) is not int
        or samples <= 0
        or type(seeds) is not tuple
        or len(seeds) != 2
        or any(type(seed) is not int for seed in seeds)
    ):
        raise _failure("run_input", audit)
    try:
        report, evaluations, contrasts = study._evaluate_partition_in_memory(
            partition,
            samples=samples,
            group_seed=seeds[0],
            session_seed=seeds[1],
        )
    except study.StudyError as exc:
        code = "condition_replay_mismatch" if str(exc).endswith("condition_replay_mismatch") else "final_schema"
        raise _failure(code, audit) from exc
    privacy_verified = study.aggregate_privacy_safe(report)
    gates = evaluate_final_gates(
        evaluations,
        contrasts,
        replay_verified=True,
        aggregate_privacy_verified=privacy_verified,
        audit=audit,
    )
    passed = all(value for _name, value in gates)
    r6 = evaluations[-1].metrics
    result = {
        "schema_version": 1,
        "status": "final_passed" if passed else "final_failed",
        "source_commit": source_commit,
        "selection_evidence_commit": SELECTION_EVIDENCE_COMMIT,
        "selection_result_sha256": AUTHORITATIVE_SELECTION_RESULT_HASH,
        "selection_result_replay_signature_sha256": SELECTION_REPLAY_SIGNATURE,
        "selection_verified": True,
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_sha256": PROTOCOL_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "final_input_sha256": FINAL_INPUT_SHA256,
        "final_partition": report,
        "final_gates": {name: value for name, value in gates},
        "final_passed": passed,
        "replay_verified": True,
        "final_executed": True,
        "final_accessed": audit.final_accessed,
        "authorized_final_access_count": audit.authorized_final_open_count,
        "bypass_final_access_count": audit.bypass_final_access_count,
        "phase10_access_count": audit.phase10_access_count,
        "normative_label_fabrication_count": r6.normative_label_fabrication_count,
        "forbidden_source_count": r6.forbidden_source_count,
        "external_call_count": r6.external_call_count,
        "runtime_import_count": r6.runtime_import_count,
        "runtime_call_count": r6.runtime_call_count,
    }
    if not aggregate_privacy_safe(result):
        raise _failure("aggregate_privacy", audit)
    result_bytes, signature = _signed_result_bytes(result)
    return FinalStudyRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=signature,
        final_passed=passed,
        final_accessed=audit.final_accessed,
    )


def run_in_memory_final(
    source_commit: str,
    partition: study.StudyPartition,
    *,
    samples: int = 8,
    seeds: tuple[int, int] = FINAL_BOOTSTRAP_SEEDS,
    authorized_final_access_count: int = 1,
    bypass_final_access_count: int = 0,
    phase10_access_count: int = 0,
) -> FinalStudyRun:
    """Exercise final mechanics on invented typed pairs without file access."""
    audit = FinalAccessAudit(
        authorized_final_open_count=authorized_final_access_count,
        bypass_final_access_count=bypass_final_access_count,
        phase10_access_count=phase10_access_count,
    )
    return _compose_final_run(
        source_commit,
        partition,
        samples=samples,
        seeds=seeds,
        audit=audit,
    )


def _write_private_atomic(
    path_value: object,
    data: bytes,
    *,
    audit: FinalAccessAudit | None = None,
) -> None:
    try:
        study._write_private_atomic(path_value, data)
    except study.StudyError as exc:
        code = "unsafe_output" if str(exc).endswith(("output_path", "unsafe_output")) else "output_write"
        raise _failure(code, audit) from exc


def evaluate_files(
    final_path: object,
    manifest_path: object,
    protocol_path: object,
    selection_result_path: object,
    *,
    source_commit: object,
    output_path: object | None = None,
) -> FinalStudyRun:
    """Verify inputs in the frozen order and evaluate final exactly once."""
    if AUTHORITATIVE_SELECTION_RESULT_HASH is None:
        raise _failure("selection_unpinned")
    source = _validate_source_commit(source_commit)
    audit = FinalAccessAudit()
    selection_raw = _read_exact_input(
        selection_result_path,
        expected_path=SELECTION_RESULT_RELATIVE_PATH,
        expected_sha256=AUTHORITATIVE_SELECTION_RESULT_HASH,
        kind="selection",
        audit=audit,
    )
    _validate_selection_result(selection_raw, audit)
    protocol_raw = _read_exact_input(
        protocol_path,
        expected_path=PROTOCOL_RELATIVE_PATH,
        expected_sha256=PROTOCOL_SHA256,
        kind="protocol",
        audit=audit,
    )
    protocol = _decode_json(protocol_raw, "protocol", audit)
    _validate_protocol(protocol, audit)
    manifest_raw = _read_exact_input(
        manifest_path,
        expected_path=MANIFEST_RELATIVE_PATH,
        expected_sha256=MANIFEST_SHA256,
        kind="manifest",
        audit=audit,
    )
    manifest = _decode_json(manifest_raw, "manifest", audit)
    _validate_manifest(manifest, audit)
    try:
        final_raw = _read_exact_input(
            final_path,
            expected_path=FINAL_RELATIVE_PATH,
            expected_sha256=FINAL_INPUT_SHA256,
            kind="final",
            audit=audit,
        )
        partition = _load_final_partition(final_raw, manifest, audit)
        run = _compose_final_run(
            source,
            partition,
            samples=FINAL_BOOTSTRAP_SAMPLES,
            seeds=FINAL_BOOTSTRAP_SEEDS,
            audit=audit,
        )
        if output_path is not None:
            _write_private_atomic(output_path, run.result_bytes, audit=audit)
        return run
    except FinalStudyError as exc:
        if audit.final_accessed and not exc.final_accessed:
            raise _failure(_failure_code(exc), audit) from exc
        raise


def run_tracked_final(source_commit: object, output_path: object) -> FinalStudyRun:
    if type(output_path) is not str or output_path != FINAL_RESULT_RELATIVE_PATH:
        raise _failure("unsafe_output")
    return evaluate_files(
        FINAL_RELATIVE_PATH,
        MANIFEST_RELATIVE_PATH,
        PROTOCOL_RELATIVE_PATH,
        SELECTION_RESULT_RELATIVE_PATH,
        source_commit=source_commit,
        output_path=output_path,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the explicit Phase-11 final construct study.")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if not args.execute:
        print(json.dumps({"status": "disabled", "final_executed": False, "final_accessed": False}, sort_keys=True))
        return 2
    if not args.source_commit or not args.output:
        print(json.dumps({"status": "invalid_arguments", "final_executed": False, "final_accessed": False}, sort_keys=True))
        return 2
    try:
        run = run_tracked_final(args.source_commit, args.output)
    except FinalStudyError as exc:
        print(
            json.dumps(
                {
                    "status": str(exc),
                    "final_executed": False,
                    "final_accessed": exc.final_accessed,
                },
                sort_keys=True,
            )
        )
        return 2
    print(
        json.dumps(
            {
                "status": "final_passed" if run.final_passed else "final_failed",
                "result_sha256": run.result_sha256,
                "replay_signature_sha256": run.replay_signature_sha256,
                "final_executed": True,
                "final_accessed": run.final_accessed,
            },
            sort_keys=True,
        )
    )
    return 0 if run.final_passed else 1


def tracked_final_is_not_an_import_side_effect() -> bool:
    return True


if __name__ == "__main__":
    raise SystemExit(main())

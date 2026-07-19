"""Source-bound Phase-13 governance-mechanics rehearsal wrapper.

The canonical G0-G9 mechanics remain owned by
``human_annotation_governance_study``.  This module adds only the separately
preregistered evidence envelope: source/phase commit anchors, exact nested
bytes, a fixed private output target and an inert-by-default CLI.  It has no
research input reader and cannot collect consent, chat or human-study data.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Sequence

from qq_hermes_bridge import human_annotation_governance_study as study


class GovernanceRehearsalError(ValueError):
    """Fixed, content-free tracked rehearsal failure."""


def _failure(code: str) -> GovernanceRehearsalError:
    return GovernanceRehearsalError(f"human_annotation_governance_rehearsal:{code}")


PHASE13A_PROTOCOL_COMMIT = "51b09a835b875f787c1a7aef119bb60c5ef5f571"
PHASE13B_IMPLEMENTATION_COMMIT = "d1bc7dbf43838e5ed618919d2d7206f7328a5d56"
PHASE13B_ANCHOR_COMMIT = "8b772266aa15b3eb486acec348a44b523c672028"
PHASE13C_PROTOCOL_COMMIT = "45d33386c3f6954df500cdceca445aa585ea1163"

TRACKED_RESULT_RELATIVE_PATH = (
    "tests/fixtures/human_annotation_governance_mechanical_rehearsal_result.json"
)

SCENARIO_ORDER = study.SCENARIO_ORDER
GATE_ORDER = study.GATE_ORDER

_ROOT = Path(__file__).resolve().parent.parent
_SHA256 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")

_ZERO_FIELDS = (
    "filesystem_input_count",
    "external_call_count",
    "runtime_import_count",
    "runtime_call_count",
    "network_call_count",
    "model_call_count",
    "search_call_count",
    "qq_call_count",
)

_RESULT_KEYS = frozenset(
    {
        "schema_version",
        "status",
        "evidence_kind",
        "source_commit",
        "phase13a_protocol_commit",
        "phase13b_implementation_commit",
        "phase13b_anchor_commit",
        "phase13c_protocol_commit",
        "tracked_rehearsal_executed",
        "real_consent_collected",
        "human_study_authorized",
        "human_study_executed",
        "pilot_advancement_authorized",
        "physical_deletion_executed",
        "scenario_order",
        "gate_order",
        "nested_result_sha256",
        "nested_replay_signature_sha256",
        "nested_result_byte_count",
        "nested_aggregate",
        "mechanical_gates_passed",
        "exact_nested_replay_verified",
        "exact_outer_replay_verified",
        "aggregate_privacy_verified",
        *_ZERO_FIELDS,
        "replay_signature_sha256",
    }
)


def _canonical_nested_evidence() -> tuple[study.GovernanceStudyRun, dict[str, object]]:
    try:
        raw_run = study.run_in_memory_governance_rehearsal()
        if type(raw_run) is not study.GovernanceStudyRun:
            raise _failure("nested_contract")
        run = study.GovernanceStudyRun(
            result_bytes=raw_run.result_bytes,
            result_sha256=raw_run.result_sha256,
            replay_signature_sha256=raw_run.replay_signature_sha256,
            mechanical_gates_passed=raw_run.mechanical_gates_passed,
        )
        payload = json.loads(run.result_bytes)
    except GovernanceRehearsalError:
        raise
    except Exception as exc:
        raise _failure("nested_contract") from exc
    if type(payload) is not dict:
        raise _failure("nested_contract")
    return run, payload


def _validate_source_commit(source_commit: object) -> str:
    if type(source_commit) is not str or _COMMIT.fullmatch(source_commit) is None:
        raise _failure("source_commit")
    return source_commit


def _validate_nested_payload(
    payload: object,
    *,
    result_sha256: object,
    replay_signature_sha256: object,
    byte_count: object,
) -> None:
    expected_run, expected_payload = _canonical_nested_evidence()
    if (
        type(payload) is not dict
        or payload != expected_payload
        or type(result_sha256) is not str
        or _SHA256.fullmatch(result_sha256) is None
        or result_sha256 != expected_run.result_sha256
        or type(replay_signature_sha256) is not str
        or _SHA256.fullmatch(replay_signature_sha256) is None
        or replay_signature_sha256 != expected_run.replay_signature_sha256
        or type(byte_count) is not int
        or isinstance(byte_count, bool)
        or byte_count != len(expected_run.result_bytes)
        or study._canonical_bytes(payload) != expected_run.result_bytes
        or tuple(payload.get("scenarios", ())) != SCENARIO_ORDER
        or set(payload.get("gates", ())) != set(GATE_ORDER)
        or payload.get("mechanical_gates_passed") is not True
        or payload.get("real_consent_collected") is not False
        or payload.get("human_study_authorized") is not False
        or payload.get("human_study_executed") is not False
        or payload.get("pilot_advancement_authorized") is not False
        or any(payload.get(name) != 0 for name in (
            "filesystem_input_count",
            "external_call_count",
            "runtime_import_count",
            "runtime_call_count",
            "model_call_count",
            "search_call_count",
            "qq_call_count",
        ))
    ):
        raise _failure("nested_contract")


@dataclass(frozen=True, slots=True)
class GovernanceTrackedRun:
    """Canonical outer evidence with a full, re-derived nested aggregate."""

    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    source_commit: str
    tracked_rehearsal_executed: bool
    mechanical_gates_passed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or type(self.result_sha256) is not str
            or _SHA256.fullmatch(self.result_sha256) is None
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or type(self.replay_signature_sha256) is not str
            or _SHA256.fullmatch(self.replay_signature_sha256) is None
            or type(self.source_commit) is not str
            or _COMMIT.fullmatch(self.source_commit) is None
            or type(self.tracked_rehearsal_executed) is not bool
            or self.mechanical_gates_passed is not True
            or not study.verify_canonical_result(self.result_bytes)
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        if type(payload) is not dict or set(payload) != _RESULT_KEYS:
            raise _failure("run_contract")
        try:
            _validate_nested_payload(
                payload["nested_aggregate"],
                result_sha256=payload["nested_result_sha256"],
                replay_signature_sha256=payload["nested_replay_signature_sha256"],
                byte_count=payload["nested_result_byte_count"],
            )
        except GovernanceRehearsalError as exc:
            raise _failure("run_contract") from exc
        if (
            type(payload["schema_version"]) is not int
            or payload["schema_version"] != 1
            or payload["status"] != "mechanical_governance_rehearsal_passed"
            or payload["evidence_kind"] != "invented_governance_mechanics_only"
            or payload["source_commit"] != self.source_commit
            or payload["phase13a_protocol_commit"] != PHASE13A_PROTOCOL_COMMIT
            or payload["phase13b_implementation_commit"]
            != PHASE13B_IMPLEMENTATION_COMMIT
            or payload["phase13b_anchor_commit"] != PHASE13B_ANCHOR_COMMIT
            or payload["phase13c_protocol_commit"] != PHASE13C_PROTOCOL_COMMIT
            or payload["tracked_rehearsal_executed"]
            is not self.tracked_rehearsal_executed
            or payload["real_consent_collected"] is not False
            or payload["human_study_authorized"] is not False
            or payload["human_study_executed"] is not False
            or payload["pilot_advancement_authorized"] is not False
            or payload["physical_deletion_executed"] is not False
            or payload["scenario_order"] != list(SCENARIO_ORDER)
            or payload["gate_order"] != list(GATE_ORDER)
            or payload["mechanical_gates_passed"] is not True
            or self.mechanical_gates_passed is not True
            or payload["exact_nested_replay_verified"] is not True
            or payload["exact_outer_replay_verified"] is not True
            or payload["aggregate_privacy_verified"] is not True
            or payload["replay_signature_sha256"]
            != self.replay_signature_sha256
            or any(
                type(payload[name]) is not int or payload[name] != 0
                for name in _ZERO_FIELDS
            )
            or not study.aggregate_privacy_safe(payload)
        ):
            raise _failure("run_contract")


def _compose_governance_rehearsal(
    source_commit: str,
    *,
    tracked_rehearsal_executed: bool,
) -> GovernanceTrackedRun:
    source_commit = _validate_source_commit(source_commit)
    if type(tracked_rehearsal_executed) is not bool:
        raise _failure("tracked_execution")
    nested_run, nested_payload = _canonical_nested_evidence()
    report = {
        "schema_version": 1,
        "status": "mechanical_governance_rehearsal_passed",
        "evidence_kind": "invented_governance_mechanics_only",
        "source_commit": source_commit,
        "phase13a_protocol_commit": PHASE13A_PROTOCOL_COMMIT,
        "phase13b_implementation_commit": PHASE13B_IMPLEMENTATION_COMMIT,
        "phase13b_anchor_commit": PHASE13B_ANCHOR_COMMIT,
        "phase13c_protocol_commit": PHASE13C_PROTOCOL_COMMIT,
        "tracked_rehearsal_executed": tracked_rehearsal_executed,
        "real_consent_collected": False,
        "human_study_authorized": False,
        "human_study_executed": False,
        "pilot_advancement_authorized": False,
        "physical_deletion_executed": False,
        "scenario_order": list(SCENARIO_ORDER),
        "gate_order": list(GATE_ORDER),
        "nested_result_sha256": nested_run.result_sha256,
        "nested_replay_signature_sha256": nested_run.replay_signature_sha256,
        "nested_result_byte_count": len(nested_run.result_bytes),
        "nested_aggregate": nested_payload,
        "mechanical_gates_passed": nested_run.mechanical_gates_passed,
        "exact_nested_replay_verified": True,
        "exact_outer_replay_verified": True,
        "aggregate_privacy_verified": True,
        "filesystem_input_count": 0,
        "external_call_count": 0,
        "runtime_import_count": 0,
        "runtime_call_count": 0,
        "network_call_count": 0,
        "model_call_count": 0,
        "search_call_count": 0,
        "qq_call_count": 0,
    }
    if not study.aggregate_privacy_safe(report):
        raise _failure("aggregate_privacy")
    try:
        result_bytes, signature = study._signed_result_bytes(report)
    except study.GovernanceStudyError as exc:
        raise _failure("canonical_result") from exc
    return GovernanceTrackedRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=signature,
        source_commit=source_commit,
        tracked_rehearsal_executed=tracked_rehearsal_executed,
        mechanical_gates_passed=nested_run.mechanical_gates_passed,
    )


def compose_governance_rehearsal(source_commit: str) -> GovernanceTrackedRun:
    """Compose untracked outer evidence entirely in memory."""

    return _compose_governance_rehearsal(
        source_commit,
        tracked_rehearsal_executed=False,
    )


def _repository_head_commit() -> str:
    marker = _ROOT / ".git"
    if marker.is_dir():
        git_directory = marker
    elif marker.is_file():
        try:
            text = marker.read_text(encoding="utf-8").strip()
        except Exception as exc:
            raise _failure("source_commit_repository") from exc
        if not text.startswith("gitdir: "):
            raise _failure("source_commit_repository")
        git_directory = Path(text[8:])
        if not git_directory.is_absolute():
            git_directory = (_ROOT / git_directory).resolve()
    else:
        raise _failure("source_commit_repository")
    try:
        head = (git_directory / "HEAD").read_text(encoding="ascii").strip()
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    if _COMMIT.fullmatch(head):
        return head
    if not head.startswith("ref: "):
        raise _failure("source_commit_repository")
    reference = head[5:]
    loose = git_directory / reference
    try:
        if loose.is_file():
            value = loose.read_text(encoding="ascii").strip()
            if _COMMIT.fullmatch(value):
                return value
        packed = git_directory / "packed-refs"
        if packed.is_file():
            for line in packed.read_text(encoding="ascii").splitlines():
                if line.startswith(("#", "^")):
                    continue
                value, separator, name = line.partition(" ")
                if separator and name == reference and _COMMIT.fullmatch(value):
                    return value
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    raise _failure("source_commit_repository")


def _write_private_atomic(path: object, data: bytes) -> None:
    """Reuse the audited Phase-13B private atomic writer."""

    try:
        study._write_private_atomic(path, data)
    except study.GovernanceStudyError as exc:
        code = str(exc).removeprefix("human_annotation_governance_study:")
        raise _failure(code if code else "output_write") from exc
    except Exception as exc:
        raise _failure("output_write") from exc


def run_tracked_governance_rehearsal(
    source_commit: object,
    output_path: object,
) -> GovernanceTrackedRun:
    """Run the future one-shot rehearsal after source and target binding."""

    validated_source = _validate_source_commit(source_commit)
    if validated_source != _repository_head_commit():
        raise _failure("source_commit_mismatch")
    if type(output_path) is not str or output_path != TRACKED_RESULT_RELATIVE_PATH:
        raise _failure("unsafe_output")
    run = _compose_governance_rehearsal(
        validated_source,
        tracked_rehearsal_executed=True,
    )
    _write_private_atomic(_ROOT / TRACKED_RESULT_RELATIVE_PATH, run.result_bytes)
    return run


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the explicit Phase-13 invented governance rehearsal."
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if not args.execute:
        print(
            json.dumps(
                {
                    "status": "disabled",
                    "tracked_rehearsal_executed": False,
                    "human_study_authorized": False,
                    "real_consent_collected": False,
                },
                sort_keys=True,
            )
        )
        return 2
    if not args.source_commit or not args.output:
        print(
            json.dumps(
                {
                    "status": "invalid_arguments",
                    "tracked_rehearsal_executed": False,
                    "human_study_authorized": False,
                    "real_consent_collected": False,
                },
                sort_keys=True,
            )
        )
        return 2
    try:
        run = run_tracked_governance_rehearsal(args.source_commit, args.output)
    except GovernanceRehearsalError as exc:
        print(
            json.dumps(
                {
                    "status": str(exc),
                    "tracked_rehearsal_executed": False,
                    "human_study_authorized": False,
                    "real_consent_collected": False,
                },
                sort_keys=True,
            )
        )
        return 2
    except Exception:
        print(
            json.dumps(
                {
                    "status": "human_annotation_governance_rehearsal:internal_error",
                    "tracked_rehearsal_executed": False,
                    "human_study_authorized": False,
                    "real_consent_collected": False,
                },
                sort_keys=True,
            )
        )
        return 2
    print(
        json.dumps(
            {
                "status": (
                    "mechanical_governance_rehearsal_passed"
                    if run.mechanical_gates_passed
                    else "mechanical_governance_rehearsal_failed"
                ),
                "result_sha256": run.result_sha256,
                "tracked_rehearsal_executed": True,
                "human_study_authorized": False,
                "real_consent_collected": False,
            },
            sort_keys=True,
        )
    )
    return 0 if run.mechanical_gates_passed else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = [
    "GATE_ORDER",
    "GovernanceRehearsalError",
    "GovernanceTrackedRun",
    "PHASE13A_PROTOCOL_COMMIT",
    "PHASE13B_ANCHOR_COMMIT",
    "PHASE13B_IMPLEMENTATION_COMMIT",
    "PHASE13C_PROTOCOL_COMMIT",
    "SCENARIO_ORDER",
    "TRACKED_RESULT_RELATIVE_PATH",
    "compose_governance_rehearsal",
    "main",
    "run_tracked_governance_rehearsal",
]

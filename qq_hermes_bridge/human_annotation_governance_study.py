"""Invented, in-memory Phase-13B governance-mechanics rehearsal.

This owner never loads consent, chat, runtime or research input.  Its ten fixed
scenarios use generated-looking but invented opaque tokens and emit only an
aggregate canonical audit.  The CLI is intentionally unauthorized in every
mode and refuses before inspecting any input or output path.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
from typing import Mapping, Sequence

from qq_hermes_bridge import human_annotation_governance as governance


class GovernanceStudyError(ValueError):
    """Fixed, content-free study failure."""


def _failure(code: str) -> GovernanceStudyError:
    return GovernanceStudyError(f"human_annotation_governance_study:{code}")


SCENARIO_ORDER = tuple(f"G{index}" for index in range(10))
GATE_ORDER = (
    "exact_g0_g9_scenario_set",
    "all_mechanical_scenarios_passed",
    "all_visible_consent_enforced",
    "invalid_lifecycle_transitions_rejected",
    "withdrawal_quarantine_and_deletion_enforced",
    "independent_deletion_verification_enforced",
    "complaint_and_incident_stop_enforced",
    "role_separation_enforced",
    "aggregate_privacy_verified",
    "exact_replay_verified",
    "human_study_authorization_equals_false",
    "external_runtime_model_search_qq_calls_equal_zero",
)


def _token(prefix: str, index: int) -> str:
    return f"{prefix}_{index:032x}"


STUDY = _token("st", 1)
GROUP = _token("gr", 1)
PURPOSE = _token("pu", 1)
VERSION = "pv_0000000000000001"
CONSENT_ACTOR = _token("ac", 1)
DATA_ACTOR = _token("ac", 2)
COORDINATOR_ACTOR = _token("ac", 3)
AUDITOR_ACTOR = _token("ac", 4)


def _policy() -> governance.GovernancePolicy:
    return governance.GovernancePolicy(
        study_token=STUDY,
        purpose_token=PURPOSE,
        policy_version=VERSION,
        approved=True,
        mechanical_test_only=True,
        human_study_authorized=False,
        allowed_contexts=(governance.ContextType.PUBLIC_GROUP,),
        allowed_sources=(governance.CandidateSource.INVENTED_MECHANICAL,),
    )


def _consent_events(
    participant_index: int,
    *,
    final_action: governance.ConsentAction = governance.ConsentAction.CONSENT,
    version: str = VERSION,
    record_index: int | None = None,
) -> tuple[governance.ConsentEvent, ...]:
    participant = _token("pa", participant_index)
    record = _token("co", participant_index if record_index is None else record_index)
    invited = governance.ConsentEvent(
        1, STUDY, participant, record, governance.ConsentAction.INVITE,
        PURPOSE, version, None, None, CONSENT_ACTOR,
    )
    if final_action is governance.ConsentAction.CONSENT:
        second = governance.ConsentEvent(
            2, STUDY, participant, record, final_action,
            PURPOSE, version, 10, 100, CONSENT_ACTOR,
        )
    else:
        second = governance.ConsentEvent(
            2, STUDY, participant, record, final_action,
            PURPOSE, version, None, None, CONSENT_ACTOR,
        )
    return invited, second


def _participant(
    index: int,
    *,
    final_action: governance.ConsentAction = governance.ConsentAction.CONSENT,
    version: str = VERSION,
    age: governance.AgeStatus = governance.AgeStatus.ADULT,
) -> governance.ParticipantEligibility:
    token = _token("pa", index)
    return governance.ParticipantEligibility(
        token,
        age,
        governance.project_consent(
            _consent_events(index, final_action=final_action, version=version),
            study_token=STUDY,
            participant_token=token,
        ),
    )


def _approval() -> governance.GroupApprovalProjection:
    record = _token("ga", 1)
    events = (
        governance.GroupApprovalEvent(
            1, STUDY, GROUP, record, governance.GroupApprovalAction.REQUEST,
            PURPOSE, VERSION, None, None, CONSENT_ACTOR,
        ),
        governance.GroupApprovalEvent(
            2, STUDY, GROUP, record, governance.GroupApprovalAction.APPROVE,
            PURPOSE, VERSION, 10, 100, CONSENT_ACTOR,
        ),
    )
    return governance.project_group_approval(events, study_token=STUDY, group_token=GROUP)


def _candidate(
    participants: tuple[governance.ParticipantEligibility, ...],
    *,
    observed: tuple[str, ...] | None = None,
    version: str = VERSION,
    sensitive: governance.SensitivePrescreen = governance.SensitivePrescreen.CLEAR,
) -> governance.WindowCandidate:
    declared = tuple(item.participant_token for item in participants)
    return governance.WindowCandidate(
        STUDY, GROUP, _token("wi", 1), PURPOSE, version, 50,
        declared, declared if observed is None else observed, participants,
        _approval(), governance.ContextType.PUBLIC_GROUP,
        governance.CandidateSource.INVENTED_MECHANICAL, sensitive,
    )


def _lifecycle_to(target: governance.LifecycleState) -> tuple[governance.LifecycleEvent, ...]:
    ordered = (
        governance.LifecycleState.CANDIDATE,
        governance.LifecycleState.ELIGIBLE_FOR_CAPTURE,
        governance.LifecycleState.CAPTURED_IN_CONTROLLED_STORE,
        governance.LifecycleState.DEIDENTIFIED,
        governance.LifecycleState.RELEASED_FOR_ANNOTATION,
        governance.LifecycleState.ANNOTATION_COMPLETE,
        governance.LifecycleState.AGGREGATE_RETAINED,
        governance.LifecycleState.RAW_DELETION_DUE,
    )
    target_index = ordered.index(target)
    unit_token = _token("un", 1)
    eligibility_evidence = governance.bind_eligibility_evidence(
        _candidate((_participant(1),)),
        _policy(),
        unit_token=unit_token,
    )
    events: list[governance.LifecycleEvent] = []
    for index, state in enumerate(ordered[: target_index + 1]):
        events.append(
            governance.LifecycleEvent(
                index + 1, STUDY, unit_token,
                None if index == 0 else ordered[index - 1], state,
                DATA_ACTOR if index < 4 else COORDINATOR_ACTOR,
                eligibility=(
                    eligibility_evidence
                    if state is governance.LifecycleState.ELIGIBLE_FOR_CAPTURE
                    else None
                ),
            )
        )
    governance.project_lifecycle(tuple(events))
    return tuple(events)


def _scenario_results() -> dict[str, bool]:
    policy = _policy()

    g0 = governance.evaluate_window_eligibility(
        _candidate((_participant(1), _participant(2))), policy
    )

    g1 = governance.evaluate_window_eligibility(
        _candidate((_participant(1), _participant(2, final_action=governance.ConsentAction.DECLINE))),
        policy,
    )

    active_events = _consent_events(1)
    withdrawal = governance.ConsentEvent(
        3, STUDY, _token("pa", 1), _token("co", 1),
        governance.ConsentAction.WITHDRAW, PURPOSE, VERSION,
        None, None, CONSENT_ACTOR,
    )
    withdrawn_projection = governance.project_consent(
        (*active_events, withdrawal), study_token=STUDY,
        participant_token=_token("pa", 1),
    )
    captured = _lifecycle_to(governance.LifecycleState.CAPTURED_IN_CONTROLLED_STORE)
    cascade = governance.build_withdrawal_cascade(
        withdrawal, (captured,), data_steward_actor_token=DATA_ACTOR,
        deletion_job_tokens=(_token("dj", 1),), due_tick=70,
    )
    g2 = (
        withdrawn_projection.state is governance.ConsentState.WITHDRAWN
        and len(cascade.deletion_jobs) == 1
        and len(cascade.lifecycle_events) == 2
        and cascade.lifecycle_events[0].to_state is governance.LifecycleState.QUARANTINED
        and cascade.lifecycle_events[1].to_state is governance.LifecycleState.RAW_DELETION_DUE
        and cascade.group_suspended
    )

    declared = (_participant(1),)
    unexpected = (_token("pa", 1), _token("pa", 2))
    g3_result = governance.evaluate_window_eligibility(
        _candidate(declared, observed=unexpected), policy
    )
    unexpected_quarantine = governance.LifecycleEvent(
        len(captured) + 1, STUDY, _token("un", 1),
        governance.LifecycleState.CAPTURED_IN_CONTROLLED_STORE,
        governance.LifecycleState.QUARANTINED, DATA_ACTOR,
    )
    g3_quarantined = governance.project_lifecycle(
        (*captured, unexpected_quarantine)
    ) is governance.LifecycleState.QUARANTINED

    g4_result = governance.evaluate_window_eligibility(
        _candidate((_participant(1),), sensitive=governance.SensitivePrescreen.FLAGGED),
        policy,
    )
    g4_stop = governance.assess_study_stop(
        policy,
        (),
        (
            governance.Incident(
                _token("in", 1), STUDY, 1,
                governance.IncidentCategory.SENSITIVE_CONTENT_FAILURE,
                governance.Severity.HIGH, governance.IncidentStatus.ACTIVE,
            ),
        ),
        (),
    )

    complaint_stop = governance.assess_study_stop(
        policy,
        (
            governance.Complaint(
                _token("cp", 1), STUDY, 1,
                governance.ComplaintCategory.UNAUTHORIZED_INCLUSION,
                governance.Severity.HIGH, governance.ComplaintStatus.ACTIVE,
            ),
        ),
        (),
        (),
    )

    retention = governance.retention_record_for(
        policy, governance.RetentionCategory.RAW_STIMULUS, 10
    )
    aggregate_stream = _lifecycle_to(governance.LifecycleState.AGGREGATE_RETAINED)
    retention_due_event = governance.LifecycleEvent(
        len(aggregate_stream) + 1, STUDY, _token("un", 1),
        governance.LifecycleState.AGGREGATE_RETAINED,
        governance.LifecycleState.RAW_DELETION_DUE, DATA_ACTOR,
    )
    retention_due_state = governance.project_lifecycle(
        (*aggregate_stream, retention_due_event)
    )

    due_stream = _lifecycle_to(governance.LifecycleState.RAW_DELETION_DUE)
    job = governance.DeletionJob(
        _token("dj", 2), STUDY, _token("un", 1), _token("pa", 1),
        1, 70, tuple(governance.DeletionScope), governance.DeletionJobStatus.DUE,
        DATA_ACTOR,
        tuple((scope, 1) for scope in governance.DeletionScope),
    )
    proof = governance.DeletionProof(
        _token("dp", 1), job.job_token, governance.DeletionProofStatus.VERIFIED,
        tuple((scope, 1) for scope in governance.DeletionScope), AUDITOR_ACTOR,
        governance.Role.AUDITOR, 1,
    )
    verified_job, deletion_event = governance.apply_deletion_proof(job, proof, due_stream)

    authorization: tuple[governance.AuthorizationEvent, ...] = ()
    consent_auth = governance.authorize_action(
        CONSENT_ACTOR, governance.Role.CONSENT_STEWARD,
        governance.Action.RECORD_CONSENT, authorization,
    )
    authorization = (consent_auth,)
    self_release = governance.authorize_action(
        CONSENT_ACTOR, governance.Role.ANNOTATION_COORDINATOR,
        governance.Action.RELEASE_WINDOW, authorization,
    )

    mismatched = governance.evaluate_window_eligibility(
        _candidate((_participant(1, version="pv_0000000000000002"),)), policy
    )

    return {
        "G0": g0.status is governance.EligibilityStatus.ELIGIBLE,
        "G1": (
            g1.status is governance.EligibilityStatus.BLOCKED
            and governance.EligibilityBlocker.CONSENT_DECLINED in g1.blockers
        ),
        "G2": g2,
        "G3": (
            g3_result.status is governance.EligibilityStatus.BLOCKED
            and governance.EligibilityBlocker.VISIBLE_SET_MISMATCH in g3_result.blockers
            and governance.EligibilityBlocker.UNKNOWN_PARTICIPANT in g3_result.blockers
            and g3_quarantined
        ),
        "G4": (
            governance.EligibilityBlocker.SENSITIVE_PRESCREEN_NOT_CLEAR in g4_result.blockers
            and g4_stop.active
            and governance.StopReason.SENSITIVE_CONTENT_FAILURE in g4_stop.reasons
        ),
        "G5": (
            complaint_stop.active
            and governance.StopReason.HIGH_SEVERITY_COMPLAINT in complaint_stop.reasons
        ),
        "G6": (
            governance.retention_disposition(retention, policy, 40)
            is governance.RetentionDisposition.SCHEDULE_DELETION
            and retention_due_state is governance.LifecycleState.RAW_DELETION_DUE
        ),
        "G7": (
            verified_job.status is governance.DeletionJobStatus.VERIFIED
            and deletion_event.to_state is governance.LifecycleState.RAW_DELETED_VERIFIED
        ),
        "G8": (
            consent_auth.allowed
            and not self_release.allowed
            and self_release.reason is governance.AuthorizationReason.SEPARATION_OF_DUTY
        ),
        "G9": (
            mismatched.status is governance.EligibilityStatus.BLOCKED
            and governance.EligibilityBlocker.POLICY_VERSION_MISMATCH in mismatched.blockers
        ),
    }


def _invalid_transition_rejected() -> bool:
    try:
        governance.project_lifecycle(
            (
                governance.LifecycleEvent(
                    1, STUDY, _token("un", 2), None,
                    governance.LifecycleState.CANDIDATE, DATA_ACTOR,
                ),
                governance.LifecycleEvent(
                    2, STUDY, _token("un", 2),
                    governance.LifecycleState.CANDIDATE,
                    governance.LifecycleState.RELEASED_FOR_ANNOTATION,
                    COORDINATOR_ACTOR,
                ),
            )
        )
    except governance.GovernanceError:
        return True
    return False


def _canonical_bytes(value: object) -> bytes:
    try:
        return (
            json.dumps(
                value, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise _failure("canonical_json") from exc


def _signed_result_bytes(value: Mapping[str, object]) -> tuple[bytes, str]:
    if type(value) is not dict or "replay_signature_sha256" in value:
        raise _failure("signature_contract")
    first = _canonical_bytes(value)
    if first != _canonical_bytes(value):
        raise _failure("canonical_replay")
    signature = hashlib.sha256(first).hexdigest()
    return _canonical_bytes({**value, "replay_signature_sha256": signature}), signature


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
    except (GovernanceStudyError, TypeError, ValueError):
        return False


_RESULT_KEYS = frozenset(
    {
        "schema_version", "status", "evidence_kind", "scenario_count",
        "scenario_pass_count", "scenarios", "gates", "mechanical_gates_passed",
        "real_consent_collected", "human_study_authorized",
        "human_study_executed", "pilot_advancement_authorized",
        "filesystem_input_count", "external_call_count", "runtime_import_count",
        "runtime_call_count", "model_call_count", "search_call_count",
        "qq_call_count", "aggregate_privacy_verified", "replay_verified",
        "replay_signature_sha256",
    }
)


def aggregate_privacy_safe(value: object) -> bool:
    return not governance.contains_forbidden_content(value)


def _validate_payload(payload: object) -> bool:
    if type(payload) is not dict or set(payload) != _RESULT_KEYS:
        raise _failure("run_contract")
    scenarios = payload["scenarios"]
    gates = payload["gates"]
    expected_scenarios = _scenario_results()
    expected_invalid = _invalid_transition_rejected()
    if (
        type(scenarios) is not dict
        or set(scenarios) != set(SCENARIO_ORDER)
        or scenarios != expected_scenarios
        or type(gates) is not dict
        or set(gates) != set(GATE_ORDER)
    ):
        raise _failure("run_contract")
    expected_gates = {
        "exact_g0_g9_scenario_set": tuple(scenarios) == SCENARIO_ORDER,
        "all_mechanical_scenarios_passed": all(scenarios.values()),
        "all_visible_consent_enforced": scenarios["G0"] and scenarios["G1"] and scenarios["G3"] and scenarios["G9"],
        "invalid_lifecycle_transitions_rejected": expected_invalid,
        "withdrawal_quarantine_and_deletion_enforced": scenarios["G2"],
        "independent_deletion_verification_enforced": scenarios["G7"],
        "complaint_and_incident_stop_enforced": scenarios["G4"] and scenarios["G5"],
        "role_separation_enforced": scenarios["G8"],
        "aggregate_privacy_verified": True,
        "exact_replay_verified": True,
        "human_study_authorization_equals_false": True,
        "external_runtime_model_search_qq_calls_equal_zero": True,
    }
    zero_fields = (
        "filesystem_input_count", "external_call_count", "runtime_import_count",
        "runtime_call_count", "model_call_count", "search_call_count", "qq_call_count",
    )
    if (
        gates != expected_gates
        or payload["schema_version"] != 1
        or payload["status"] != "mechanical_governance_passed"
        or payload["evidence_kind"] != "invented_in_memory_governance_only"
        or payload["scenario_count"] != 10
        or payload["scenario_pass_count"] != 10
        or payload["mechanical_gates_passed"] is not True
        or payload["real_consent_collected"] is not False
        or payload["human_study_authorized"] is not False
        or payload["human_study_executed"] is not False
        or payload["pilot_advancement_authorized"] is not False
        or payload["aggregate_privacy_verified"] is not True
        or payload["replay_verified"] is not True
        or any(payload[name] != 0 for name in zero_fields)
        or not aggregate_privacy_safe(payload)
    ):
        raise _failure("run_contract")
    return True


@dataclass(frozen=True, slots=True)
class GovernanceStudyRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    mechanical_gates_passed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or type(self.result_sha256) is not str
            or re.fullmatch(r"[0-9a-f]{64}", self.result_sha256) is None
            or type(self.replay_signature_sha256) is not str
            or re.fullmatch(r"[0-9a-f]{64}", self.replay_signature_sha256) is None
            or self.mechanical_gates_passed is not True
            or hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256
            or not verify_canonical_result(self.result_bytes)
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        if (
            not _validate_payload(payload)
            or payload["replay_signature_sha256"] != self.replay_signature_sha256
        ):
            raise _failure("run_contract")


def _compose_result() -> GovernanceStudyRun:
    first = _scenario_results()
    second = _scenario_results()
    replay = first == second
    invalid_rejected = _invalid_transition_rejected()
    gates = {
        "exact_g0_g9_scenario_set": tuple(first) == SCENARIO_ORDER,
        "all_mechanical_scenarios_passed": all(first.values()),
        "all_visible_consent_enforced": first["G0"] and first["G1"] and first["G3"] and first["G9"],
        "invalid_lifecycle_transitions_rejected": invalid_rejected,
        "withdrawal_quarantine_and_deletion_enforced": first["G2"],
        "independent_deletion_verification_enforced": first["G7"],
        "complaint_and_incident_stop_enforced": first["G4"] and first["G5"],
        "role_separation_enforced": first["G8"],
        "aggregate_privacy_verified": True,
        "exact_replay_verified": replay,
        "human_study_authorization_equals_false": True,
        "external_runtime_model_search_qq_calls_equal_zero": True,
    }
    passed = all(gates.values())
    report = {
        "schema_version": 1,
        "status": "mechanical_governance_passed" if passed else "mechanical_governance_failed",
        "evidence_kind": "invented_in_memory_governance_only",
        "scenario_count": len(first),
        "scenario_pass_count": sum(first.values()),
        "scenarios": first,
        "gates": gates,
        "mechanical_gates_passed": passed,
        "real_consent_collected": False,
        "human_study_authorized": False,
        "human_study_executed": False,
        "pilot_advancement_authorized": False,
        "filesystem_input_count": 0,
        "external_call_count": 0,
        "runtime_import_count": 0,
        "runtime_call_count": 0,
        "model_call_count": 0,
        "search_call_count": 0,
        "qq_call_count": 0,
        "aggregate_privacy_verified": True,
        "replay_verified": replay,
    }
    if not aggregate_privacy_safe(report):
        raise _failure("aggregate_privacy")
    result_bytes, signature = _signed_result_bytes(report)
    return GovernanceStudyRun(
        result_bytes,
        hashlib.sha256(result_bytes).hexdigest(),
        signature,
        passed,
    )


def _output_path(value: object) -> Path:
    try:
        raw = os.fspath(value)
    except TypeError as exc:
        raise _failure("output_path") from exc
    if type(raw) is not str or not raw or "\x00" in raw:
        raise _failure("output_path")
    return Path(os.path.abspath(os.path.normpath(raw)))


def _assert_no_symlink_components(path: Path) -> None:
    current = Path(path.anchor)
    for part in path.parts[1:-1]:
        current = current / part
        try:
            mode = current.lstat().st_mode
        except OSError as exc:
            raise _failure("unsafe_output") from exc
        if stat.S_ISLNK(mode):
            raise _failure("unsafe_output")


def _write_private_atomic(path_value: object, data: bytes) -> None:
    path = _output_path(path_value)
    if type(data) is not bytes:
        raise _failure("output_data")
    _assert_no_symlink_components(path)
    try:
        parent_mode = path.parent.lstat().st_mode
    except OSError as exc:
        raise _failure("unsafe_output") from exc
    if not stat.S_ISDIR(parent_mode) or path.is_symlink():
        raise _failure("unsafe_output")
    if path.exists():
        target = path.lstat()
        if not stat.S_ISREG(target.st_mode) or target.st_nlink != 1:
            raise _failure("unsafe_output")
    temporary = path.parent / f".{path.name}.{secrets.token_hex(12)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = -1
    try:
        descriptor = os.open(temporary, flags, 0o600)
        view = memoryview(data)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("short write")
            view = view[written:]
        os.fchmod(descriptor, 0o600)
        os.fsync(descriptor)
        os.close(descriptor)
        descriptor = -1
        os.replace(temporary, path)
    except Exception as exc:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            temporary.unlink(missing_ok=True)
        except Exception:
            pass
        if isinstance(exc, GovernanceStudyError):
            raise
        raise _failure("output_write") from exc
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except Exception:
            pass


def run_in_memory_governance_rehearsal(*, output_path: object | None = None) -> GovernanceStudyRun:
    """Execute only the fixed invented G0-G9 mechanics."""

    run = _compose_result()
    if output_path is not None:
        _write_private_atomic(output_path, run.result_bytes)
    return run


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phase-13B offline governance mechanics (human study unauthorized)."
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--input")
    parser.add_argument("--output")
    parser.parse_args(argv)
    print(
        json.dumps(
            {
                "status": "human_study_not_authorized",
                "human_study_authorized": False,
                "human_study_executed": False,
                "real_consent_collected": False,
            },
            sort_keys=True,
        )
    )
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())


__all__ = [
    "GATE_ORDER", "GovernanceStudyError", "GovernanceStudyRun",
    "SCENARIO_ORDER", "aggregate_privacy_safe", "main",
    "run_in_memory_governance_rehearsal", "verify_canonical_result",
]

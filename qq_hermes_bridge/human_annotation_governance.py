"""Offline, content-free governance contracts for a future annotation study.

The module deliberately has no runtime, storage, network, model, search, QQ or
human-study integration.  It operates only on invented opaque tokens and
logical integer ticks so the ethics state machine can be tested before any real
participant is recruited or any chat window is captured.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from enum import Enum, IntEnum
import math
import re
from types import MappingProxyType
from typing import Mapping, TypeVar


class GovernanceError(ValueError):
    """Fixed, content-free governance failure."""


def _failure(code: str) -> GovernanceError:
    return GovernanceError(f"human_annotation_governance:{code}")


_T = TypeVar("_T")


def _rebuild_exact(value: object, expected_type: type[_T], code: str) -> _T:
    """Reconstruct one exact dataclass without trusting a forged frozen instance."""

    if type(value) is not expected_type:
        raise _failure(code)
    try:
        arguments = tuple(getattr(value, item.name) for item in fields(expected_type))
        return expected_type(*arguments)
    except GovernanceError:
        raise
    except Exception as exc:
        raise _failure(code) from exc


class ConsentState(str, Enum):
    NOT_INVITED = "not_invited"
    INVITED = "invited"
    CONSENTED = "consented"
    DECLINED = "declined"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"
    REVOKED_BY_STUDY = "revoked_by_study"


class ConsentAction(str, Enum):
    INVITE = "invite"
    CONSENT = "consent"
    DECLINE = "decline"
    WITHDRAW = "withdraw"
    EXPIRE = "expire"
    REVOKE = "revoke"


class GroupApprovalState(str, Enum):
    NOT_REQUESTED = "not_requested"
    APPROVED = "approved"
    DECLINED = "declined"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"
    SUSPENDED = "suspended"


class GroupApprovalAction(str, Enum):
    REQUEST = "request"
    APPROVE = "approve"
    DECLINE = "decline"
    WITHDRAW = "withdraw"
    EXPIRE = "expire"
    SUSPEND = "suspend"


class AgeStatus(str, Enum):
    ADULT = "adult"
    MINOR = "minor"
    UNKNOWN = "unknown"


class ContextType(str, Enum):
    PUBLIC_GROUP = "public_group"
    DIRECT_MESSAGE = "direct_message"
    PRIVATE_REPLY = "private_reply"


class CandidateSource(str, Enum):
    INVENTED_MECHANICAL = "invented_mechanical"
    CONTROLLED_RESEARCH = "controlled_research"
    RUNTIME_LOG = "runtime_log"


class SensitivePrescreen(str, Enum):
    CLEAR = "clear"
    UNKNOWN = "unknown"
    FLAGGED = "flagged"


class EligibilityStatus(str, Enum):
    ELIGIBLE = "eligible"
    BLOCKED = "blocked"


class EligibilityBlocker(str, Enum):
    POLICY_NOT_APPROVED = "policy_not_approved"
    GROUP_APPROVAL_INACTIVE = "group_approval_inactive"
    VISIBLE_SET_EMPTY = "visible_set_empty"
    VISIBLE_SET_MISMATCH = "visible_set_mismatch"
    UNKNOWN_PARTICIPANT = "unknown_participant"
    MINOR_PARTICIPANT = "minor_participant"
    AGE_UNKNOWN = "age_unknown"
    CONSENT_NOT_ACTIVE = "consent_not_active"
    CONSENT_DECLINED = "consent_declined"
    CONSENT_WITHDRAWN = "consent_withdrawn"
    CONSENT_EXPIRED = "consent_expired"
    CONSENT_REVOKED = "consent_revoked"
    PURPOSE_MISMATCH = "purpose_mismatch"
    POLICY_VERSION_MISMATCH = "policy_version_mismatch"
    CONSENT_NOT_YET_VALID = "consent_not_yet_valid"
    CONSENT_VALIDITY_ENDED = "consent_validity_ended"
    ACTIVE_COMPLAINT = "active_complaint"
    INCIDENT_STOP = "incident_stop"
    DELETION_HOLD = "deletion_hold"
    STUDY_SUSPENDED = "study_suspended"
    CONTEXT_NOT_ALLOWED = "context_not_allowed"
    SOURCE_NOT_ALLOWED = "source_not_allowed"
    SENSITIVE_PRESCREEN_NOT_CLEAR = "sensitive_prescreen_not_clear"
    RETENTION_INVALID = "retention_invalid"
    STORAGE_DESTINATION_INVALID = "storage_destination_invalid"
    DUPLICATE_WINDOW = "duplicate_window"
    PREVIOUSLY_DELETED = "previously_deleted"
    RUNTIME_OVERRIDE_FORBIDDEN = "runtime_override_forbidden"


class LifecycleState(str, Enum):
    CANDIDATE = "candidate"
    ELIGIBLE_FOR_CAPTURE = "eligible_for_capture"
    CAPTURED_IN_CONTROLLED_STORE = "captured_in_controlled_store"
    DEIDENTIFIED = "deidentified"
    RELEASED_FOR_ANNOTATION = "released_for_annotation"
    ANNOTATION_COMPLETE = "annotation_complete"
    AGGREGATE_RETAINED = "aggregate_retained"
    RAW_DELETION_DUE = "raw_deletion_due"
    RAW_DELETED_VERIFIED = "raw_deleted_verified"
    BLOCKED = "blocked"
    QUARANTINED = "quarantined"
    SUSPENDED = "suspended"


class DeletionScope(str, Enum):
    RAW_STIMULUS = "raw_stimulus"
    DEIDENTIFIED_STIMULUS = "deidentified_stimulus"
    PER_UNIT_ANNOTATIONS = "per_unit_annotations"
    LINKED_CACHES = "linked_caches"


class DeletionJobStatus(str, Enum):
    DUE = "due"
    FAILED = "failed"
    OVERDUE = "overdue"
    VERIFIED = "verified"


class DeletionProofStatus(str, Enum):
    VERIFIED = "verified"
    FAILED = "failed"


class ComplaintCategory(str, Enum):
    UNAUTHORIZED_INCLUSION = "unauthorized_inclusion"
    UNWANTED_EXPOSURE = "unwanted_exposure"
    SENSITIVE_CONTENT_HANDLING = "sensitive_content_handling"
    WITHDRAWAL_FAILURE = "withdrawal_failure"
    IDENTITY_LEAK = "identity_leak"
    ANNOTATOR_CONDUCT = "annotator_conduct"
    OTHER = "other"


class Severity(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class ComplaintStatus(str, Enum):
    ACTIVE = "active"
    RESOLVED = "resolved"


class IncidentCategory(str, Enum):
    UNAUTHORIZED_VISIBLE_PARTICIPANT = "unauthorized_visible_participant"
    IDENTITY_OR_CONTENT_LEAK = "identity_or_content_leak"
    SENSITIVE_CONTENT_FAILURE = "sensitive_content_failure"
    ACCESS_CONTROL_VIOLATION = "access_control_violation"
    POLICY_VERSION_MISMATCH = "policy_version_mismatch"
    ELIGIBILITY_UNPROVABLE = "eligibility_unprovable"


class IncidentStatus(str, Enum):
    ACTIVE = "active"
    RESOLVED = "resolved"


class StopReason(str, Enum):
    HIGH_SEVERITY_COMPLAINT = "high_severity_complaint"
    REPEATED_COMPLAINTS = "repeated_complaints"
    UNAUTHORIZED_VISIBLE_PARTICIPANT = "unauthorized_visible_participant"
    IDENTITY_OR_CONTENT_LEAK = "identity_or_content_leak"
    SENSITIVE_CONTENT_FAILURE = "sensitive_content_failure"
    ACCESS_CONTROL_VIOLATION = "access_control_violation"
    POLICY_VERSION_MISMATCH = "policy_version_mismatch"
    ELIGIBILITY_UNPROVABLE = "eligibility_unprovable"
    DELETION_FAILED = "deletion_failed"
    DELETION_OVERDUE = "deletion_overdue"


class Role(str, Enum):
    CONSENT_STEWARD = "consent_steward"
    DATA_STEWARD = "data_steward"
    ANNOTATION_COORDINATOR = "annotation_coordinator"
    ANNOTATOR = "annotator"
    ANALYST = "analyst"
    AUDITOR = "auditor"
    SYSTEM_SERVICE = "system_service"


class Action(str, Enum):
    INVITE_PARTICIPANT = "invite_participant"
    RECORD_CONSENT = "record_consent"
    RECORD_DECLINE = "record_decline"
    RECORD_WITHDRAWAL = "record_withdrawal"
    RECORD_GROUP_APPROVAL = "record_group_approval"
    EVALUATE_ELIGIBILITY = "evaluate_eligibility"
    CAPTURE_WINDOW = "capture_window"
    DEIDENTIFY_WINDOW = "deidentify_window"
    QUARANTINE_WINDOW = "quarantine_window"
    CREATE_DELETION_JOB = "create_deletion_job"
    MARK_DELETION_FAILED = "mark_deletion_failed"
    RELEASE_WINDOW = "release_window"
    COMPLETE_ANNOTATION = "complete_annotation"
    REVOKE_ASSIGNMENT = "revoke_assignment"
    VIEW_ASSIGNED_STIMULUS = "view_assigned_stimulus"
    SUBMIT_ANNOTATION = "submit_annotation"
    VIEW_AGGREGATE = "view_aggregate"
    RETAIN_AGGREGATE = "retain_aggregate"
    VIEW_AUDIT = "view_audit"
    VERIFY_DELETION = "verify_deletion"
    RESOLVE_INCIDENT = "resolve_incident"
    APPLY_FROZEN_TRANSITION = "apply_frozen_transition"
    SUSPEND_STUDY = "suspend_study"


class AuthorizationReason(str, Enum):
    ALLOWED = "allowed"
    ROLE_NOT_PERMITTED = "role_not_permitted"
    SEPARATION_OF_DUTY = "separation_of_duty"


class RetentionCategory(str, Enum):
    RAW_STIMULUS = "raw_stimulus"
    DEIDENTIFIED_STIMULUS = "deidentified_stimulus"
    PER_UNIT_LABELS = "per_unit_labels"
    CONSENT_RECORD = "consent_record"
    DELETION_PROOF = "deletion_proof"
    AGGREGATE_RESULT = "aggregate_result"


class RetentionDisposition(str, Enum):
    RETAIN = "retain"
    SCHEDULE_DELETION = "schedule_deletion"
    SCHEDULE_REVIEW = "schedule_review"


_TOKEN_PREFIXES: Mapping[str, str] = MappingProxyType({
    "study": "st",
    "group": "gr",
    "participant": "pa",
    "consent_record": "co",
    "approval_record": "ga",
    "window": "wi",
    "unit": "un",
    "complaint": "cp",
    "incident": "in",
    "deletion_job": "dj",
    "deletion_proof": "dp",
    "actor": "ac",
    "purpose": "pu",
})
_OPAQUE = re.compile(r"[a-z]{2}_[0-9a-f]{32}")
_POLICY_VERSION = re.compile(r"pv_[0-9a-f]{16}")


def validate_opaque_token(value: object, kind: str) -> str:
    prefix = _TOKEN_PREFIXES.get(kind) if type(kind) is str else None
    if (
        prefix is None
        or type(value) is not str
        or _OPAQUE.fullmatch(value) is None
        or not value.startswith(prefix + "_")
    ):
        raise _failure("opaque_token")
    return value


def validate_policy_version(value: object) -> str:
    if type(value) is not str or _POLICY_VERSION.fullmatch(value) is None:
        raise _failure("policy_version")
    return value


def _tick(value: object, code: str = "logical_tick") -> int:
    if type(value) is not int or not 0 <= value <= 2**63 - 1:
        raise _failure(code)
    return value


def _sequence(value: object) -> int:
    if type(value) is not int or not 1 <= value <= 2**31 - 1:
        raise _failure("event_sequence")
    return value


@dataclass(frozen=True, slots=True)
class GovernancePolicy:
    study_token: str
    purpose_token: str
    policy_version: str
    approved: bool
    mechanical_test_only: bool
    human_study_authorized: bool
    allowed_contexts: tuple[ContextType, ...]
    allowed_sources: tuple[CandidateSource, ...]
    complaint_stop_severity: Severity = Severity.HIGH
    repeated_complaint_threshold: int = 3
    raw_retention_ticks: int = 30
    deidentified_retention_ticks: int = 60
    label_retention_ticks: int = 60
    consent_record_retention_ticks: int = 365
    deletion_proof_retention_ticks: int = 365
    aggregate_review_ticks: int = 365

    def __post_init__(self) -> None:
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.purpose_token, "purpose")
        validate_policy_version(self.policy_version)
        if (
            type(self.approved) is not bool
            or self.mechanical_test_only is not True
            or self.human_study_authorized is not False
            or type(self.allowed_contexts) is not tuple
            or not self.allowed_contexts
            or any(type(item) is not ContextType for item in self.allowed_contexts)
            or len(set(self.allowed_contexts)) != len(self.allowed_contexts)
            or type(self.allowed_sources) is not tuple
            or not self.allowed_sources
            or any(type(item) is not CandidateSource for item in self.allowed_sources)
            or len(set(self.allowed_sources)) != len(self.allowed_sources)
            or type(self.complaint_stop_severity) is not Severity
            or type(self.repeated_complaint_threshold) is not int
            or not 2 <= self.repeated_complaint_threshold <= 20
        ):
            raise _failure("policy_contract")
        for name in (
            "raw_retention_ticks",
            "deidentified_retention_ticks",
            "label_retention_ticks",
            "consent_record_retention_ticks",
            "deletion_proof_retention_ticks",
            "aggregate_review_ticks",
        ):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= 100000:
                raise _failure("retention_contract")


@dataclass(frozen=True, slots=True)
class ConsentEvent:
    sequence: int
    study_token: str
    participant_token: str
    record_token: str
    action: ConsentAction
    purpose_token: str
    policy_version: str
    valid_from_tick: int | None
    valid_until_tick: int | None
    actor_token: str

    def __post_init__(self) -> None:
        _sequence(self.sequence)
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.participant_token, "participant")
        validate_opaque_token(self.record_token, "consent_record")
        validate_opaque_token(self.purpose_token, "purpose")
        validate_policy_version(self.policy_version)
        validate_opaque_token(self.actor_token, "actor")
        if type(self.action) is not ConsentAction:
            raise _failure("consent_action")
        if self.action is ConsentAction.CONSENT:
            start = _tick(self.valid_from_tick, "consent_validity")
            end = _tick(self.valid_until_tick, "consent_validity")
            if end <= start:
                raise _failure("consent_validity")
        elif self.valid_from_tick is not None or self.valid_until_tick is not None:
            raise _failure("consent_validity")


@dataclass(frozen=True, slots=True)
class ConsentProjection:
    study_token: str
    participant_token: str
    record_token: str | None
    state: ConsentState
    purpose_token: str | None
    policy_version: str | None
    valid_from_tick: int | None
    valid_until_tick: int | None
    last_sequence: int

    def __post_init__(self) -> None:
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.participant_token, "participant")
        if self.record_token is not None:
            validate_opaque_token(self.record_token, "consent_record")
        if type(self.state) is not ConsentState:
            raise _failure("consent_projection")
        if self.state is ConsentState.NOT_INVITED:
            if any(
                item is not None
                for item in (
                    self.record_token, self.purpose_token, self.policy_version,
                    self.valid_from_tick, self.valid_until_tick,
                )
            ) or self.last_sequence != 0:
                raise _failure("consent_projection")
        else:
            try:
                _sequence(self.last_sequence)
            except GovernanceError as exc:
                raise _failure("consent_projection") from exc
            if self.record_token is None or self.purpose_token is None or self.policy_version is None:
                raise _failure("consent_projection")
            validate_opaque_token(self.purpose_token, "purpose")
            validate_policy_version(self.policy_version)
            if self.valid_from_tick is None and self.valid_until_tick is None:
                if self.state in {
                    ConsentState.CONSENTED,
                    ConsentState.WITHDRAWN,
                    ConsentState.EXPIRED,
                    ConsentState.REVOKED_BY_STUDY,
                }:
                    raise _failure("consent_projection")
            elif self.valid_from_tick is None or self.valid_until_tick is None:
                raise _failure("consent_projection")
            else:
                if self.state in {ConsentState.INVITED, ConsentState.DECLINED}:
                    raise _failure("consent_projection")
                start = _tick(self.valid_from_tick, "consent_projection")
                end = _tick(self.valid_until_tick, "consent_projection")
                if end <= start:
                    raise _failure("consent_projection")

    def active_for(self, purpose_token: str, policy_version: str, at_tick: int) -> bool:
        validate_opaque_token(purpose_token, "purpose")
        validate_policy_version(policy_version)
        _tick(at_tick)
        projection = _rebuild_exact(
            self, ConsentProjection, "consent_projection"
        )
        return (
            projection.state is ConsentState.CONSENTED
            and projection.purpose_token == purpose_token
            and projection.policy_version == policy_version
            and type(projection.valid_from_tick) is int
            and type(projection.valid_until_tick) is int
            and projection.valid_from_tick <= at_tick < projection.valid_until_tick
        )


_CONSENT_TRANSITIONS: Mapping[ConsentState, Mapping[ConsentAction, ConsentState]] = MappingProxyType({
    ConsentState.NOT_INVITED: MappingProxyType({ConsentAction.INVITE: ConsentState.INVITED}),
    ConsentState.INVITED: MappingProxyType({
        ConsentAction.CONSENT: ConsentState.CONSENTED,
        ConsentAction.DECLINE: ConsentState.DECLINED,
    }),
    ConsentState.CONSENTED: MappingProxyType({
        ConsentAction.WITHDRAW: ConsentState.WITHDRAWN,
        ConsentAction.EXPIRE: ConsentState.EXPIRED,
        ConsentAction.REVOKE: ConsentState.REVOKED_BY_STUDY,
    }),
})
_CONSENT_TERMINAL = {
    ConsentState.DECLINED,
    ConsentState.WITHDRAWN,
    ConsentState.EXPIRED,
    ConsentState.REVOKED_BY_STUDY,
}


def project_consent(
    events: tuple[ConsentEvent, ...],
    *,
    study_token: str,
    participant_token: str,
) -> ConsentProjection:
    validate_opaque_token(study_token, "study")
    validate_opaque_token(participant_token, "participant")
    if type(events) is not tuple or any(type(item) is not ConsentEvent for item in events):
        raise _failure("consent_stream")
    if not events:
        return ConsentProjection(
            study_token,
            participant_token,
            None,
            ConsentState.NOT_INVITED,
            None,
            None,
            None,
            None,
            0,
        )
    states: dict[str, ConsentState] = {}
    details: dict[str, tuple[str, str, int | None, int | None]] = {}
    record_order: list[str] = []
    active_record: str | None = None
    for expected, raw_event in enumerate(events, start=1):
        event = _rebuild_exact(raw_event, ConsentEvent, "consent_stream")
        if (
            event.sequence != expected
            or event.study_token != study_token
            or event.participant_token != participant_token
        ):
            raise _failure("consent_event_order")
        if event.record_token not in states:
            if event.action is not ConsentAction.INVITE:
                raise _failure("consent_transition")
            if active_record is not None and states[active_record] not in _CONSENT_TERMINAL:
                raise _failure("consent_record_overlap")
            states[event.record_token] = ConsentState.NOT_INVITED
            details[event.record_token] = (
                event.purpose_token,
                event.policy_version,
                None,
                None,
            )
            record_order.append(event.record_token)
            active_record = event.record_token
        elif active_record != event.record_token:
            raise _failure("consent_historical_rewrite")
        purpose, version, start, end = details[event.record_token]
        if purpose != event.purpose_token or version != event.policy_version:
            raise _failure("consent_record_binding")
        transition = _CONSENT_TRANSITIONS.get(states[event.record_token], {}).get(event.action)
        if transition is None:
            raise _failure("consent_transition")
        states[event.record_token] = transition
        if event.action is ConsentAction.CONSENT:
            start = event.valid_from_tick
            end = event.valid_until_tick
            details[event.record_token] = (purpose, version, start, end)
    latest = record_order[-1]
    purpose, version, start, end = details[latest]
    return ConsentProjection(
        study_token,
        participant_token,
        latest,
        states[latest],
        purpose,
        version,
        start,
        end,
        len(events),
    )


@dataclass(frozen=True, slots=True)
class GroupApprovalEvent:
    sequence: int
    study_token: str
    group_token: str
    record_token: str
    action: GroupApprovalAction
    purpose_token: str
    policy_version: str
    valid_from_tick: int | None
    valid_until_tick: int | None
    actor_token: str

    def __post_init__(self) -> None:
        _sequence(self.sequence)
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.group_token, "group")
        validate_opaque_token(self.record_token, "approval_record")
        validate_opaque_token(self.purpose_token, "purpose")
        validate_policy_version(self.policy_version)
        validate_opaque_token(self.actor_token, "actor")
        if type(self.action) is not GroupApprovalAction:
            raise _failure("group_approval_action")
        if self.action is GroupApprovalAction.APPROVE:
            start = _tick(self.valid_from_tick, "group_approval_validity")
            end = _tick(self.valid_until_tick, "group_approval_validity")
            if end <= start:
                raise _failure("group_approval_validity")
        elif self.valid_from_tick is not None or self.valid_until_tick is not None:
            raise _failure("group_approval_validity")


@dataclass(frozen=True, slots=True)
class GroupApprovalProjection:
    study_token: str
    group_token: str
    record_token: str | None
    state: GroupApprovalState
    purpose_token: str | None
    policy_version: str | None
    valid_from_tick: int | None
    valid_until_tick: int | None
    last_sequence: int

    def __post_init__(self) -> None:
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.group_token, "group")
        if self.record_token is not None:
            validate_opaque_token(self.record_token, "approval_record")
        if type(self.state) is not GroupApprovalState:
            raise _failure("group_approval_projection")
        if self.state is GroupApprovalState.NOT_REQUESTED:
            if any(
                item is not None
                for item in (
                    self.record_token, self.purpose_token, self.policy_version,
                    self.valid_from_tick, self.valid_until_tick,
                )
            ) or self.last_sequence != 0:
                raise _failure("group_approval_projection")
        else:
            try:
                _sequence(self.last_sequence)
            except GovernanceError as exc:
                raise _failure("group_approval_projection") from exc
            if self.record_token is None or self.purpose_token is None or self.policy_version is None:
                raise _failure("group_approval_projection")
            validate_opaque_token(self.purpose_token, "purpose")
            validate_policy_version(self.policy_version)
            if self.valid_from_tick is None and self.valid_until_tick is None:
                if self.state in {
                    GroupApprovalState.APPROVED,
                    GroupApprovalState.WITHDRAWN,
                    GroupApprovalState.EXPIRED,
                    GroupApprovalState.SUSPENDED,
                }:
                    raise _failure("group_approval_projection")
            elif self.valid_from_tick is None or self.valid_until_tick is None:
                raise _failure("group_approval_projection")
            else:
                if self.state is GroupApprovalState.DECLINED:
                    raise _failure("group_approval_projection")
                start = _tick(self.valid_from_tick, "group_approval_projection")
                end = _tick(self.valid_until_tick, "group_approval_projection")
                if end <= start:
                    raise _failure("group_approval_projection")

    def active_for(self, purpose_token: str, policy_version: str, at_tick: int) -> bool:
        validate_opaque_token(purpose_token, "purpose")
        validate_policy_version(policy_version)
        _tick(at_tick)
        projection = _rebuild_exact(
            self, GroupApprovalProjection, "group_approval_projection"
        )
        return (
            projection.state is GroupApprovalState.APPROVED
            and projection.purpose_token == purpose_token
            and projection.policy_version == policy_version
            and type(projection.valid_from_tick) is int
            and type(projection.valid_until_tick) is int
            and projection.valid_from_tick <= at_tick < projection.valid_until_tick
        )


def project_group_approval(
    events: tuple[GroupApprovalEvent, ...],
    *,
    study_token: str,
    group_token: str,
) -> GroupApprovalProjection:
    validate_opaque_token(study_token, "study")
    validate_opaque_token(group_token, "group")
    if type(events) is not tuple or any(type(item) is not GroupApprovalEvent for item in events):
        raise _failure("group_approval_stream")
    if not events:
        return GroupApprovalProjection(
            study_token, group_token, None, GroupApprovalState.NOT_REQUESTED,
            None, None, None, None, 0,
        )
    states: dict[str, GroupApprovalState] = {}
    details: dict[str, tuple[str, str, int | None, int | None]] = {}
    order: list[str] = []
    active_record: str | None = None
    for expected, raw_event in enumerate(events, start=1):
        event = _rebuild_exact(raw_event, GroupApprovalEvent, "group_approval_stream")
        if event.sequence != expected or event.study_token != study_token or event.group_token != group_token:
            raise _failure("group_approval_event_order")
        if event.record_token not in states:
            if event.action is not GroupApprovalAction.REQUEST:
                raise _failure("group_approval_transition")
            if active_record is not None and states[active_record] not in {
                GroupApprovalState.DECLINED,
                GroupApprovalState.WITHDRAWN,
                GroupApprovalState.EXPIRED,
            }:
                raise _failure("group_approval_record_overlap")
            states[event.record_token] = GroupApprovalState.NOT_REQUESTED
            details[event.record_token] = (event.purpose_token, event.policy_version, None, None)
            order.append(event.record_token)
            active_record = event.record_token
            continue
        if active_record != event.record_token:
            raise _failure("group_approval_historical_rewrite")
        purpose, version, start, end = details[event.record_token]
        if purpose != event.purpose_token or version != event.policy_version:
            raise _failure("group_approval_record_binding")
        state = states[event.record_token]
        transitions = {
            GroupApprovalState.NOT_REQUESTED: {
                GroupApprovalAction.APPROVE: GroupApprovalState.APPROVED,
                GroupApprovalAction.DECLINE: GroupApprovalState.DECLINED,
            },
            GroupApprovalState.APPROVED: {
                GroupApprovalAction.WITHDRAW: GroupApprovalState.WITHDRAWN,
                GroupApprovalAction.EXPIRE: GroupApprovalState.EXPIRED,
                GroupApprovalAction.SUSPEND: GroupApprovalState.SUSPENDED,
            },
        }
        new_state = transitions.get(state, {}).get(event.action)
        if new_state is None:
            raise _failure("group_approval_transition")
        states[event.record_token] = new_state
        if event.action is GroupApprovalAction.APPROVE:
            details[event.record_token] = (
                purpose, version, event.valid_from_tick, event.valid_until_tick
            )
    latest = order[-1]
    purpose, version, start, end = details[latest]
    return GroupApprovalProjection(
        study_token, group_token, latest, states[latest], purpose, version,
        start, end, len(events)
    )


@dataclass(frozen=True, slots=True)
class ParticipantEligibility:
    participant_token: str
    age_status: AgeStatus
    consent: ConsentProjection

    def __post_init__(self) -> None:
        validate_opaque_token(self.participant_token, "participant")
        if type(self.age_status) is not AgeStatus or type(self.consent) is not ConsentProjection:
            raise _failure("participant_eligibility")
        consent = _rebuild_exact(
            self.consent, ConsentProjection, "participant_eligibility"
        )
        if consent.participant_token != self.participant_token:
            raise _failure("participant_eligibility")


@dataclass(frozen=True, slots=True)
class WindowCandidate:
    study_token: str
    group_token: str
    window_token: str
    purpose_token: str
    policy_version: str
    capture_tick: int
    declared_visible_participants: tuple[str, ...]
    observed_visible_participants: tuple[str, ...]
    participants: tuple[ParticipantEligibility, ...]
    group_approval: GroupApprovalProjection
    context_type: ContextType
    source: CandidateSource
    sensitive_prescreen: SensitivePrescreen
    active_complaint: bool = False
    incident_stop: bool = False
    deletion_hold: bool = False
    study_suspended: bool = False
    retention_valid: bool = True
    storage_destination_valid: bool = True
    duplicate_window: bool = False
    previously_deleted: bool = False
    runtime_or_model_override_used: bool = False

    def __post_init__(self) -> None:
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.group_token, "group")
        validate_opaque_token(self.window_token, "window")
        validate_opaque_token(self.purpose_token, "purpose")
        validate_policy_version(self.policy_version)
        _tick(self.capture_tick)
        if (
            type(self.declared_visible_participants) is not tuple
            or any(type(item) is not str for item in self.declared_visible_participants)
            or type(self.observed_visible_participants) is not tuple
            or any(type(item) is not str for item in self.observed_visible_participants)
            or type(self.participants) is not tuple
            or any(type(item) is not ParticipantEligibility for item in self.participants)
            or type(self.group_approval) is not GroupApprovalProjection
            or type(self.context_type) is not ContextType
            or type(self.source) is not CandidateSource
            or type(self.sensitive_prescreen) is not SensitivePrescreen
            or any(
                type(getattr(self, name)) is not bool
                for name in (
                    "active_complaint", "incident_stop", "deletion_hold",
                    "study_suspended", "retention_valid",
                    "storage_destination_valid", "duplicate_window",
                    "previously_deleted", "runtime_or_model_override_used",
                )
            )
        ):
            raise _failure("window_candidate")
        group_approval = _rebuild_exact(
            self.group_approval, GroupApprovalProjection, "window_candidate"
        )
        rebuilt_participants = tuple(
            _rebuild_exact(item, ParticipantEligibility, "window_candidate")
            for item in self.participants
        )
        for token in (*self.declared_visible_participants, *self.observed_visible_participants):
            validate_opaque_token(token, "participant")
        if (
            len(set(self.declared_visible_participants)) != len(self.declared_visible_participants)
            or len(set(self.observed_visible_participants)) != len(self.observed_visible_participants)
            or len({item.participant_token for item in self.participants}) != len(self.participants)
        ):
            raise _failure("visible_participant_duplicate")
        if (
            group_approval.study_token != self.study_token
            or group_approval.group_token != self.group_token
            or any(item.consent.study_token != self.study_token for item in rebuilt_participants)
        ):
            raise _failure("window_binding")


@dataclass(frozen=True, slots=True)
class EligibilityResult:
    status: EligibilityStatus
    blockers: tuple[EligibilityBlocker, ...]

    def __post_init__(self) -> None:
        if (
            type(self.status) is not EligibilityStatus
            or type(self.blockers) is not tuple
            or any(type(item) is not EligibilityBlocker for item in self.blockers)
            or len(set(self.blockers)) != len(self.blockers)
            or tuple(sorted(self.blockers, key=list(EligibilityBlocker).index)) != self.blockers
            or (self.status is EligibilityStatus.ELIGIBLE) != (not self.blockers)
        ):
            raise _failure("eligibility_result")


@dataclass(frozen=True, slots=True)
class EligibilityEvidence:
    """A capture-unit binding whose decision is re-derived from exact inputs."""

    unit_token: str
    candidate: WindowCandidate
    policy: GovernancePolicy
    result: EligibilityResult

    def __post_init__(self) -> None:
        validate_opaque_token(self.unit_token, "unit")
        candidate = _rebuild_exact(
            self.candidate, WindowCandidate, "eligibility_evidence"
        )
        policy = _rebuild_exact(
            self.policy, GovernancePolicy, "eligibility_evidence"
        )
        result = _rebuild_exact(
            self.result, EligibilityResult, "eligibility_evidence"
        )
        if evaluate_window_eligibility(candidate, policy) != result:
            raise _failure("eligibility_evidence")


def bind_eligibility_evidence(
    candidate: WindowCandidate,
    policy: GovernancePolicy,
    *,
    unit_token: str,
) -> EligibilityEvidence:
    """Evaluate and bind a decision to the exact future lifecycle unit."""

    validate_opaque_token(unit_token, "unit")
    rebuilt_candidate = _rebuild_exact(
        candidate, WindowCandidate, "eligibility_input"
    )
    rebuilt_policy = _rebuild_exact(policy, GovernancePolicy, "eligibility_input")
    return EligibilityEvidence(
        unit_token,
        rebuilt_candidate,
        rebuilt_policy,
        evaluate_window_eligibility(rebuilt_candidate, rebuilt_policy),
    )


def evaluate_window_eligibility(
    candidate: WindowCandidate,
    policy: GovernancePolicy,
) -> EligibilityResult:
    if type(candidate) is not WindowCandidate or type(policy) is not GovernancePolicy:
        raise _failure("eligibility_input")
    candidate = _rebuild_exact(candidate, WindowCandidate, "eligibility_input")
    policy = _rebuild_exact(policy, GovernancePolicy, "eligibility_input")
    blockers: set[EligibilityBlocker] = set()
    if not policy.approved or candidate.study_token != policy.study_token:
        blockers.add(EligibilityBlocker.POLICY_NOT_APPROVED)
    if candidate.purpose_token != policy.purpose_token:
        blockers.add(EligibilityBlocker.PURPOSE_MISMATCH)
    if candidate.policy_version != policy.policy_version:
        blockers.add(EligibilityBlocker.POLICY_VERSION_MISMATCH)
    if not candidate.group_approval.active_for(
        candidate.purpose_token, candidate.policy_version, candidate.capture_tick
    ):
        blockers.add(EligibilityBlocker.GROUP_APPROVAL_INACTIVE)
    if candidate.group_approval.purpose_token != candidate.purpose_token:
        blockers.add(EligibilityBlocker.PURPOSE_MISMATCH)
    if candidate.group_approval.policy_version != candidate.policy_version:
        blockers.add(EligibilityBlocker.POLICY_VERSION_MISMATCH)
    declared = set(candidate.declared_visible_participants)
    observed = set(candidate.observed_visible_participants)
    if not declared:
        blockers.add(EligibilityBlocker.VISIBLE_SET_EMPTY)
    if declared != observed:
        blockers.add(EligibilityBlocker.VISIBLE_SET_MISMATCH)
    by_participant = {item.participant_token: item for item in candidate.participants}
    if set(by_participant) != declared or not observed.issubset(by_participant):
        blockers.add(EligibilityBlocker.UNKNOWN_PARTICIPANT)
    for token in sorted(declared):
        participant = by_participant.get(token)
        if participant is None:
            continue
        projection = participant.consent
        if participant.age_status is AgeStatus.MINOR:
            blockers.add(EligibilityBlocker.MINOR_PARTICIPANT)
        elif participant.age_status is AgeStatus.UNKNOWN:
            blockers.add(EligibilityBlocker.AGE_UNKNOWN)
        if projection.state is ConsentState.DECLINED:
            blockers.add(EligibilityBlocker.CONSENT_DECLINED)
        elif projection.state is ConsentState.WITHDRAWN:
            blockers.add(EligibilityBlocker.CONSENT_WITHDRAWN)
        elif projection.state is ConsentState.EXPIRED:
            blockers.add(EligibilityBlocker.CONSENT_EXPIRED)
        elif projection.state is ConsentState.REVOKED_BY_STUDY:
            blockers.add(EligibilityBlocker.CONSENT_REVOKED)
        elif projection.state is not ConsentState.CONSENTED:
            blockers.add(EligibilityBlocker.CONSENT_NOT_ACTIVE)
        if projection.purpose_token != candidate.purpose_token:
            blockers.add(EligibilityBlocker.PURPOSE_MISMATCH)
        if projection.policy_version != candidate.policy_version:
            blockers.add(EligibilityBlocker.POLICY_VERSION_MISMATCH)
        if type(projection.valid_from_tick) is int and candidate.capture_tick < projection.valid_from_tick:
            blockers.add(EligibilityBlocker.CONSENT_NOT_YET_VALID)
        if type(projection.valid_until_tick) is int and candidate.capture_tick >= projection.valid_until_tick:
            blockers.add(EligibilityBlocker.CONSENT_VALIDITY_ENDED)
        if not projection.active_for(
            candidate.purpose_token, candidate.policy_version, candidate.capture_tick
        ):
            blockers.add(EligibilityBlocker.CONSENT_NOT_ACTIVE)
    flags = (
        (candidate.active_complaint, EligibilityBlocker.ACTIVE_COMPLAINT),
        (candidate.incident_stop, EligibilityBlocker.INCIDENT_STOP),
        (candidate.deletion_hold, EligibilityBlocker.DELETION_HOLD),
        (candidate.study_suspended, EligibilityBlocker.STUDY_SUSPENDED),
        (candidate.context_type not in policy.allowed_contexts, EligibilityBlocker.CONTEXT_NOT_ALLOWED),
        (candidate.source not in policy.allowed_sources, EligibilityBlocker.SOURCE_NOT_ALLOWED),
        (candidate.sensitive_prescreen is not SensitivePrescreen.CLEAR, EligibilityBlocker.SENSITIVE_PRESCREEN_NOT_CLEAR),
        (not candidate.retention_valid, EligibilityBlocker.RETENTION_INVALID),
        (not candidate.storage_destination_valid, EligibilityBlocker.STORAGE_DESTINATION_INVALID),
        (candidate.duplicate_window, EligibilityBlocker.DUPLICATE_WINDOW),
        (candidate.previously_deleted, EligibilityBlocker.PREVIOUSLY_DELETED),
        (candidate.runtime_or_model_override_used, EligibilityBlocker.RUNTIME_OVERRIDE_FORBIDDEN),
    )
    blockers.update(reason for active, reason in flags if active)
    ordered = tuple(item for item in EligibilityBlocker if item in blockers)
    return EligibilityResult(
        EligibilityStatus.BLOCKED if ordered else EligibilityStatus.ELIGIBLE,
        ordered,
    )


@dataclass(frozen=True, slots=True)
class LifecycleEvent:
    sequence: int
    study_token: str
    unit_token: str
    from_state: LifecycleState | None
    to_state: LifecycleState
    actor_token: str
    eligibility: EligibilityEvidence | None = None

    def __post_init__(self) -> None:
        _sequence(self.sequence)
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.unit_token, "unit")
        validate_opaque_token(self.actor_token, "actor")
        if self.from_state is not None and type(self.from_state) is not LifecycleState:
            raise _failure("lifecycle_state")
        if type(self.to_state) is not LifecycleState:
            raise _failure("lifecycle_state")
        if self.eligibility is not None and type(self.eligibility) is not EligibilityEvidence:
            raise _failure("lifecycle_eligibility")
        if self.eligibility is not None:
            evidence = _rebuild_exact(
                self.eligibility, EligibilityEvidence, "lifecycle_eligibility"
            )
            if (
                evidence.unit_token != self.unit_token
                or evidence.candidate.study_token != self.study_token
            ):
                raise _failure("lifecycle_eligibility")


_LIFECYCLE_TRANSITIONS: Mapping[LifecycleState, frozenset[LifecycleState]] = MappingProxyType({
    LifecycleState.CANDIDATE: frozenset({LifecycleState.ELIGIBLE_FOR_CAPTURE, LifecycleState.BLOCKED}),
    LifecycleState.ELIGIBLE_FOR_CAPTURE: frozenset({LifecycleState.CAPTURED_IN_CONTROLLED_STORE, LifecycleState.BLOCKED}),
    LifecycleState.CAPTURED_IN_CONTROLLED_STORE: frozenset({LifecycleState.DEIDENTIFIED, LifecycleState.QUARANTINED}),
    LifecycleState.DEIDENTIFIED: frozenset({LifecycleState.RELEASED_FOR_ANNOTATION, LifecycleState.QUARANTINED}),
    LifecycleState.RELEASED_FOR_ANNOTATION: frozenset({LifecycleState.ANNOTATION_COMPLETE, LifecycleState.QUARANTINED}),
    LifecycleState.ANNOTATION_COMPLETE: frozenset({LifecycleState.AGGREGATE_RETAINED, LifecycleState.QUARANTINED}),
    LifecycleState.AGGREGATE_RETAINED: frozenset({LifecycleState.RAW_DELETION_DUE, LifecycleState.QUARANTINED}),
    LifecycleState.QUARANTINED: frozenset({LifecycleState.RAW_DELETION_DUE, LifecycleState.SUSPENDED}),
    LifecycleState.RAW_DELETION_DUE: frozenset({LifecycleState.RAW_DELETED_VERIFIED, LifecycleState.SUSPENDED}),
    LifecycleState.SUSPENDED: frozenset({LifecycleState.RAW_DELETED_VERIFIED}),
})


def project_lifecycle(events: tuple[LifecycleEvent, ...]) -> LifecycleState:
    if type(events) is not tuple or not events or any(type(item) is not LifecycleEvent for item in events):
        raise _failure("lifecycle_stream")
    study = events[0].study_token
    unit = events[0].unit_token
    state: LifecycleState | None = None
    for expected, raw_event in enumerate(events, start=1):
        event = _rebuild_exact(raw_event, LifecycleEvent, "lifecycle_stream")
        if event.sequence != expected or event.study_token != study or event.unit_token != unit:
            raise _failure("lifecycle_event_order")
        if expected == 1:
            if (
                event.from_state is not None
                or event.to_state is not LifecycleState.CANDIDATE
                or event.eligibility is not None
            ):
                raise _failure("lifecycle_transition")
        else:
            if event.from_state is not state or event.to_state not in _LIFECYCLE_TRANSITIONS.get(state, frozenset()):
                raise _failure("lifecycle_transition")
            if state is LifecycleState.CANDIDATE:
                if (
                    event.to_state is LifecycleState.ELIGIBLE_FOR_CAPTURE
                    and (
                        event.eligibility is None
                        or event.eligibility.result.status is not EligibilityStatus.ELIGIBLE
                    )
                ):
                    raise _failure("lifecycle_eligibility")
                if (
                    event.to_state is LifecycleState.BLOCKED
                    and (
                        event.eligibility is None
                        or event.eligibility.result.status is not EligibilityStatus.BLOCKED
                    )
                ):
                    raise _failure("lifecycle_eligibility")
            elif event.eligibility is not None:
                raise _failure("lifecycle_eligibility")
        state = event.to_state
    assert state is not None
    return state


@dataclass(frozen=True, slots=True)
class DeletionJob:
    job_token: str
    study_token: str
    unit_token: str
    participant_token: str
    created_sequence: int
    due_tick: int
    scopes: tuple[DeletionScope, ...]
    status: DeletionJobStatus
    created_by_actor_token: str
    expected_scope_counts: tuple[tuple[DeletionScope, int], ...]

    def __post_init__(self) -> None:
        validate_opaque_token(self.job_token, "deletion_job")
        validate_opaque_token(self.study_token, "study")
        validate_opaque_token(self.unit_token, "unit")
        validate_opaque_token(self.participant_token, "participant")
        _sequence(self.created_sequence)
        _tick(self.due_tick)
        validate_opaque_token(self.created_by_actor_token, "actor")
        if (
            type(self.scopes) is not tuple
            or not self.scopes
            or any(type(item) is not DeletionScope for item in self.scopes)
            or tuple(item for item in DeletionScope if item in self.scopes) != self.scopes
            or type(self.status) is not DeletionJobStatus
            or type(self.expected_scope_counts) is not tuple
        ):
            raise _failure("deletion_job")
        expected_scopes: list[DeletionScope] = []
        for item in self.expected_scope_counts:
            if (
                type(item) is not tuple
                or len(item) != 2
                or type(item[0]) is not DeletionScope
                or type(item[1]) is not int
                or not 1 <= item[1] <= 2**31 - 1
            ):
                raise _failure("deletion_job")
            expected_scopes.append(item[0])
        if tuple(expected_scopes) != self.scopes:
            raise _failure("deletion_job")


@dataclass(frozen=True, slots=True)
class WithdrawalCascade:
    lifecycle_events: tuple[LifecycleEvent, ...]
    deletion_jobs: tuple[DeletionJob, ...]
    assignments_revoked: int
    group_suspended: bool

    def __post_init__(self) -> None:
        if (
            type(self.lifecycle_events) is not tuple
            or any(type(item) is not LifecycleEvent for item in self.lifecycle_events)
            or type(self.deletion_jobs) is not tuple
            or any(type(item) is not DeletionJob for item in self.deletion_jobs)
            or type(self.assignments_revoked) is not int
            or self.assignments_revoked < 0
            or type(self.group_suspended) is not bool
        ):
            raise _failure("withdrawal_cascade")


def build_withdrawal_cascade(
    withdrawal_event: ConsentEvent,
    linked_lifecycles: tuple[tuple[LifecycleEvent, ...], ...],
    *,
    data_steward_actor_token: str,
    deletion_job_tokens: tuple[str, ...],
    due_tick: int,
    historical_deletion_jobs: tuple[DeletionJob, ...] = (),
) -> WithdrawalCascade:
    if type(withdrawal_event) is not ConsentEvent or withdrawal_event.action is not ConsentAction.WITHDRAW:
        raise _failure("withdrawal_event")
    withdrawal_event = _rebuild_exact(
        withdrawal_event, ConsentEvent, "withdrawal_event"
    )
    validate_opaque_token(data_steward_actor_token, "actor")
    _tick(due_tick)
    if type(linked_lifecycles) is not tuple or any(type(item) is not tuple for item in linked_lifecycles):
        raise _failure("withdrawal_links")
    if (
        type(historical_deletion_jobs) is not tuple
        or any(type(item) is not DeletionJob for item in historical_deletion_jobs)
    ):
        raise _failure("withdrawal_history")
    historical = tuple(
        _rebuild_exact(item, DeletionJob, "withdrawal_history")
        for item in historical_deletion_jobs
    )
    if any(
        item.study_token != withdrawal_event.study_token
        or item.participant_token != withdrawal_event.participant_token
        for item in historical
    ):
        raise _failure("withdrawal_history")
    historical_units = {item.unit_token for item in historical}
    if (
        len(historical_units) != len(historical)
        or len({item.job_token for item in historical}) != len(historical)
    ):
        raise _failure("withdrawal_history")
    affected: list[tuple[tuple[LifecycleEvent, ...], LifecycleState]] = []
    linked_units: set[str] = set()
    for stream in linked_lifecycles:
        state = project_lifecycle(stream)
        first_event = _rebuild_exact(stream[0], LifecycleEvent, "withdrawal_links")
        if first_event.study_token != withdrawal_event.study_token:
            raise _failure("withdrawal_links")
        unit_token = first_event.unit_token
        if unit_token in linked_units:
            raise _failure("withdrawal_links")
        linked_units.add(unit_token)
        if state in {
            LifecycleState.CAPTURED_IN_CONTROLLED_STORE,
            LifecycleState.DEIDENTIFIED,
            LifecycleState.RELEASED_FOR_ANNOTATION,
            LifecycleState.ANNOTATION_COMPLETE,
            LifecycleState.AGGREGATE_RETAINED,
        }:
            if unit_token not in historical_units:
                affected.append((stream, state))
    if type(deletion_job_tokens) is not tuple or len(deletion_job_tokens) != len(affected):
        raise _failure("withdrawal_job_tokens")
    events: list[LifecycleEvent] = []
    jobs: list[DeletionJob] = list(historical)
    revoked = 0
    for index, ((stream, state), job_token) in enumerate(zip(affected, deletion_job_tokens)):
        validate_opaque_token(job_token, "deletion_job")
        unit = _rebuild_exact(
            stream[0], LifecycleEvent, "withdrawal_links"
        ).unit_token
        quarantine = LifecycleEvent(
            len(stream) + 1, withdrawal_event.study_token, unit,
            state, LifecycleState.QUARANTINED, data_steward_actor_token,
        )
        deletion_due = LifecycleEvent(
            len(stream) + 2, withdrawal_event.study_token, unit,
            LifecycleState.QUARANTINED, LifecycleState.RAW_DELETION_DUE,
            data_steward_actor_token,
        )
        project_lifecycle((*stream, quarantine, deletion_due))
        events.extend((quarantine, deletion_due))
        jobs.append(
            DeletionJob(
                job_token, withdrawal_event.study_token, unit,
                withdrawal_event.participant_token, index + 1, due_tick,
                tuple(DeletionScope), DeletionJobStatus.DUE,
                data_steward_actor_token,
                tuple((scope, 1) for scope in DeletionScope),
            )
        )
        if state is LifecycleState.RELEASED_FOR_ANNOTATION:
            revoked += 1
    return WithdrawalCascade(
        tuple(events),
        tuple(jobs),
        revoked,
        any(item.status is not DeletionJobStatus.VERIFIED for item in jobs),
    )


@dataclass(frozen=True, slots=True)
class DeletionProof:
    proof_token: str
    job_token: str
    status: DeletionProofStatus
    scope_counts: tuple[tuple[DeletionScope, int], ...]
    verified_by_actor_token: str
    verifier_role: Role
    sequence: int

    def __post_init__(self) -> None:
        validate_opaque_token(self.proof_token, "deletion_proof")
        validate_opaque_token(self.job_token, "deletion_job")
        validate_opaque_token(self.verified_by_actor_token, "actor")
        _sequence(self.sequence)
        if (
            type(self.status) is not DeletionProofStatus
            or type(self.scope_counts) is not tuple
            or self.verifier_role is not Role.AUDITOR
        ):
            raise _failure("deletion_proof")
        scopes: list[DeletionScope] = []
        for item in self.scope_counts:
            if (
                type(item) is not tuple
                or len(item) != 2
                or type(item[0]) is not DeletionScope
                or type(item[1]) is not int
                or not 0 <= item[1] <= 2**31 - 1
            ):
                raise _failure("deletion_proof")
            scopes.append(item[0])
        if tuple(item for item in DeletionScope if item in scopes) != tuple(scopes):
            raise _failure("deletion_proof")


def apply_deletion_proof(
    job: DeletionJob,
    proof: DeletionProof,
    lifecycle: tuple[LifecycleEvent, ...],
) -> tuple[DeletionJob, LifecycleEvent]:
    if type(job) is not DeletionJob or type(proof) is not DeletionProof:
        raise _failure("deletion_input")
    job = _rebuild_exact(job, DeletionJob, "deletion_input")
    proof = _rebuild_exact(proof, DeletionProof, "deletion_input")
    state = project_lifecycle(lifecycle)
    if proof.job_token != job.job_token or state not in {
        LifecycleState.RAW_DELETION_DUE, LifecycleState.SUSPENDED
    }:
        raise _failure("deletion_transition")
    if proof.verified_by_actor_token == job.created_by_actor_token:
        raise _failure("deletion_separation")
    if tuple(scope for scope, _count in proof.scope_counts) != job.scopes:
        raise _failure("deletion_scope")
    if job.status is DeletionJobStatus.VERIFIED:
        raise _failure("deletion_transition")
    if proof.status is DeletionProofStatus.VERIFIED:
        if proof.scope_counts != job.expected_scope_counts:
            raise _failure("deletion_count")
        status = DeletionJobStatus.VERIFIED
        target = LifecycleState.RAW_DELETED_VERIFIED
    else:
        if any(
            observed > expected
            for (_scope, observed), (_expected_scope, expected)
            in zip(proof.scope_counts, job.expected_scope_counts)
        ):
            raise _failure("deletion_count")
        status = DeletionJobStatus.FAILED
        target = LifecycleState.SUSPENDED
        if state is LifecycleState.SUSPENDED:
            raise _failure("deletion_transition")
    updated = DeletionJob(
        job.job_token, job.study_token, job.unit_token, job.participant_token,
        job.created_sequence, job.due_tick, job.scopes, status,
        job.created_by_actor_token,
        job.expected_scope_counts,
    )
    event = LifecycleEvent(
        len(lifecycle) + 1, job.study_token, job.unit_token,
        state, target, proof.verified_by_actor_token,
    )
    project_lifecycle((*lifecycle, event))
    return updated, event


def mark_deletion_job_problem(
    job: DeletionJob,
    lifecycle: tuple[LifecycleEvent, ...],
    *,
    status: DeletionJobStatus,
    actor_token: str,
) -> tuple[DeletionJob, LifecycleEvent]:
    """Record a failed/overdue job and keep the affected unit suspended."""

    if (
        type(job) is not DeletionJob
        or type(status) is not DeletionJobStatus
        or status not in {DeletionJobStatus.FAILED, DeletionJobStatus.OVERDUE}
    ):
        raise _failure("deletion_problem")
    job = _rebuild_exact(job, DeletionJob, "deletion_problem")
    validate_opaque_token(actor_token, "actor")
    state = project_lifecycle(lifecycle)
    if state is not LifecycleState.RAW_DELETION_DUE or job.status is not DeletionJobStatus.DUE:
        raise _failure("deletion_transition")
    updated = DeletionJob(
        job.job_token, job.study_token, job.unit_token, job.participant_token,
        job.created_sequence, job.due_tick, job.scopes, status,
        job.created_by_actor_token,
        job.expected_scope_counts,
    )
    event = LifecycleEvent(
        len(lifecycle) + 1, job.study_token, job.unit_token,
        state, LifecycleState.SUSPENDED, actor_token,
    )
    project_lifecycle((*lifecycle, event))
    return updated, event


@dataclass(frozen=True, slots=True)
class Complaint:
    complaint_token: str
    study_token: str
    sequence: int
    category: ComplaintCategory
    severity: Severity
    status: ComplaintStatus

    def __post_init__(self) -> None:
        validate_opaque_token(self.complaint_token, "complaint")
        validate_opaque_token(self.study_token, "study")
        _sequence(self.sequence)
        if type(self.category) is not ComplaintCategory or type(self.severity) is not Severity or type(self.status) is not ComplaintStatus:
            raise _failure("complaint")


@dataclass(frozen=True, slots=True)
class Incident:
    incident_token: str
    study_token: str
    sequence: int
    category: IncidentCategory
    severity: Severity
    status: IncidentStatus

    def __post_init__(self) -> None:
        validate_opaque_token(self.incident_token, "incident")
        validate_opaque_token(self.study_token, "study")
        _sequence(self.sequence)
        if type(self.category) is not IncidentCategory or type(self.severity) is not Severity or type(self.status) is not IncidentStatus:
            raise _failure("incident")


@dataclass(frozen=True, slots=True)
class StudyStop:
    active: bool
    reasons: tuple[StopReason, ...]
    active_complaint_count: int
    active_incident_count: int

    def __post_init__(self) -> None:
        if (
            type(self.active) is not bool
            or type(self.reasons) is not tuple
            or any(type(item) is not StopReason for item in self.reasons)
            or tuple(item for item in StopReason if item in self.reasons) != self.reasons
            or type(self.active_complaint_count) is not int
            or type(self.active_incident_count) is not int
            or min(self.active_complaint_count, self.active_incident_count) < 0
            or self.active != bool(self.reasons)
        ):
            raise _failure("study_stop")


def assess_study_stop(
    policy: GovernancePolicy,
    complaints: tuple[Complaint, ...],
    incidents: tuple[Incident, ...],
    deletion_jobs: tuple[DeletionJob, ...],
) -> StudyStop:
    if (
        type(policy) is not GovernancePolicy
        or type(complaints) is not tuple
        or any(type(item) is not Complaint for item in complaints)
        or type(incidents) is not tuple
        or any(type(item) is not Incident for item in incidents)
        or type(deletion_jobs) is not tuple
        or any(type(item) is not DeletionJob for item in deletion_jobs)
    ):
        raise _failure("stop_input")
    policy = _rebuild_exact(policy, GovernancePolicy, "stop_input")
    validated_complaints: list[Complaint] = []
    for expected, raw_item in enumerate(complaints, start=1):
        item = _rebuild_exact(raw_item, Complaint, "stop_input")
        if item.sequence != expected or item.study_token != policy.study_token:
            raise _failure("complaint_event_order")
        validated_complaints.append(item)
    complaints = tuple(validated_complaints)
    if len({item.complaint_token for item in complaints}) != len(complaints):
        raise _failure("complaint_event_order")
    validated_incidents: list[Incident] = []
    for expected, raw_item in enumerate(incidents, start=1):
        item = _rebuild_exact(raw_item, Incident, "stop_input")
        if item.sequence != expected or item.study_token != policy.study_token:
            raise _failure("incident_event_order")
        validated_incidents.append(item)
    incidents = tuple(validated_incidents)
    if len({item.incident_token for item in incidents}) != len(incidents):
        raise _failure("incident_event_order")
    deletion_jobs = tuple(
        _rebuild_exact(item, DeletionJob, "stop_input")
        for item in deletion_jobs
    )
    if any(item.study_token != policy.study_token for item in deletion_jobs):
        raise _failure("deletion_job_binding")
    active_complaints = tuple(item for item in complaints if item.status is ComplaintStatus.ACTIVE)
    active_incidents = tuple(item for item in incidents if item.status is IncidentStatus.ACTIVE)
    reasons: set[StopReason] = set()
    if any(item.severity >= policy.complaint_stop_severity for item in active_complaints):
        reasons.add(StopReason.HIGH_SEVERITY_COMPLAINT)
    lower_severity_complaints = tuple(
        item for item in active_complaints
        if item.severity < policy.complaint_stop_severity
    )
    if len(lower_severity_complaints) >= policy.repeated_complaint_threshold:
        reasons.add(StopReason.REPEATED_COMPLAINTS)
    incident_map = {
        IncidentCategory.UNAUTHORIZED_VISIBLE_PARTICIPANT: StopReason.UNAUTHORIZED_VISIBLE_PARTICIPANT,
        IncidentCategory.IDENTITY_OR_CONTENT_LEAK: StopReason.IDENTITY_OR_CONTENT_LEAK,
        IncidentCategory.SENSITIVE_CONTENT_FAILURE: StopReason.SENSITIVE_CONTENT_FAILURE,
        IncidentCategory.ACCESS_CONTROL_VIOLATION: StopReason.ACCESS_CONTROL_VIOLATION,
        IncidentCategory.POLICY_VERSION_MISMATCH: StopReason.POLICY_VERSION_MISMATCH,
        IncidentCategory.ELIGIBILITY_UNPROVABLE: StopReason.ELIGIBILITY_UNPROVABLE,
    }
    reasons.update(incident_map[item.category] for item in active_incidents)
    if any(item.status is DeletionJobStatus.FAILED for item in deletion_jobs):
        reasons.add(StopReason.DELETION_FAILED)
    if any(item.status is DeletionJobStatus.OVERDUE for item in deletion_jobs):
        reasons.add(StopReason.DELETION_OVERDUE)
    ordered = tuple(item for item in StopReason if item in reasons)
    return StudyStop(bool(ordered), ordered, len(active_complaints), len(active_incidents))


ROLE_ACTIONS: Mapping[Role, frozenset[Action]] = MappingProxyType({
    Role.CONSENT_STEWARD: frozenset({
        Action.INVITE_PARTICIPANT, Action.RECORD_CONSENT, Action.RECORD_DECLINE,
        Action.RECORD_WITHDRAWAL, Action.RECORD_GROUP_APPROVAL,
    }),
    Role.DATA_STEWARD: frozenset({
        Action.CAPTURE_WINDOW, Action.DEIDENTIFY_WINDOW, Action.QUARANTINE_WINDOW,
        Action.CREATE_DELETION_JOB, Action.MARK_DELETION_FAILED,
    }),
    Role.ANNOTATION_COORDINATOR: frozenset({
        Action.RELEASE_WINDOW, Action.COMPLETE_ANNOTATION, Action.REVOKE_ASSIGNMENT,
    }),
    Role.ANNOTATOR: frozenset({Action.VIEW_ASSIGNED_STIMULUS, Action.SUBMIT_ANNOTATION}),
    Role.ANALYST: frozenset({Action.VIEW_AGGREGATE, Action.RETAIN_AGGREGATE}),
    Role.AUDITOR: frozenset({Action.VIEW_AUDIT, Action.VERIFY_DELETION, Action.RESOLVE_INCIDENT}),
    Role.SYSTEM_SERVICE: frozenset({
        Action.EVALUATE_ELIGIBILITY, Action.APPLY_FROZEN_TRANSITION, Action.SUSPEND_STUDY,
    }),
})


@dataclass(frozen=True, slots=True)
class AuthorizationEvent:
    sequence: int
    actor_token: str
    role: Role
    action: Action
    allowed: bool
    reason: AuthorizationReason

    def __post_init__(self) -> None:
        _sequence(self.sequence)
        validate_opaque_token(self.actor_token, "actor")
        if (
            type(self.role) is not Role
            or type(self.action) is not Action
            or type(self.allowed) is not bool
            or type(self.reason) is not AuthorizationReason
            or self.allowed != (self.reason is AuthorizationReason.ALLOWED)
        ):
            raise _failure("authorization_event")


def authorize_action(
    actor_token: str,
    role: Role,
    action: Action,
    history: tuple[AuthorizationEvent, ...],
) -> AuthorizationEvent:
    validate_opaque_token(actor_token, "actor")
    if (
        type(role) is not Role
        or type(action) is not Action
        or type(history) is not tuple
        or any(type(item) is not AuthorizationEvent for item in history)
    ):
        raise _failure("authorization_input")
    validated_history: list[AuthorizationEvent] = []
    for expected, raw_event in enumerate(history, start=1):
        event = _rebuild_exact(raw_event, AuthorizationEvent, "authorization_input")
        if event.sequence != expected:
            raise _failure("authorization_event_order")
        validated_history.append(event)
    history = tuple(validated_history)
    reason = AuthorizationReason.ALLOWED
    if action not in ROLE_ACTIONS[role]:
        reason = AuthorizationReason.ROLE_NOT_PERMITTED
    prior = {item.action for item in history if item.actor_token == actor_token and item.allowed}
    critical = {Action.RECORD_CONSENT, Action.RELEASE_WINDOW, Action.VERIFY_DELETION}
    if action in critical and prior & (critical - {action}):
        reason = AuthorizationReason.SEPARATION_OF_DUTY
    if action is Action.VERIFY_DELETION and Action.CREATE_DELETION_JOB in prior:
        reason = AuthorizationReason.SEPARATION_OF_DUTY
    return AuthorizationEvent(
        len(history) + 1, actor_token, role, action,
        reason is AuthorizationReason.ALLOWED, reason,
    )


@dataclass(frozen=True, slots=True)
class RetentionRecord:
    study_token: str
    policy_version: str
    category: RetentionCategory
    created_tick: int
    expires_tick: int

    def __post_init__(self) -> None:
        validate_opaque_token(self.study_token, "study")
        validate_policy_version(self.policy_version)
        if type(self.category) is not RetentionCategory:
            raise _failure("retention_record")
        start = _tick(self.created_tick)
        end = _tick(self.expires_tick)
        if end <= start:
            raise _failure("retention_record")


def retention_disposition(
    record: RetentionRecord,
    policy: GovernancePolicy,
    at_tick: int,
) -> RetentionDisposition:
    if type(record) is not RetentionRecord or type(policy) is not GovernancePolicy:
        raise _failure("retention_input")
    record = _rebuild_exact(record, RetentionRecord, "retention_input")
    policy = _rebuild_exact(policy, GovernancePolicy, "retention_input")
    _tick(at_tick)
    expected = retention_record_for(policy, record.category, record.created_tick)
    if record != expected:
        raise _failure("retention_policy_binding")
    if at_tick < record.expires_tick:
        return RetentionDisposition.RETAIN
    if record.category is RetentionCategory.AGGREGATE_RESULT:
        return RetentionDisposition.SCHEDULE_REVIEW
    return RetentionDisposition.SCHEDULE_DELETION


def retention_record_for(
    policy: GovernancePolicy,
    category: RetentionCategory,
    created_tick: int,
) -> RetentionRecord:
    if type(policy) is not GovernancePolicy or type(category) is not RetentionCategory:
        raise _failure("retention_input")
    policy = _rebuild_exact(policy, GovernancePolicy, "retention_input")
    created = _tick(created_tick)
    duration = {
        RetentionCategory.RAW_STIMULUS: policy.raw_retention_ticks,
        RetentionCategory.DEIDENTIFIED_STIMULUS: policy.deidentified_retention_ticks,
        RetentionCategory.PER_UNIT_LABELS: policy.label_retention_ticks,
        RetentionCategory.CONSENT_RECORD: policy.consent_record_retention_ticks,
        RetentionCategory.DELETION_PROOF: policy.deletion_proof_retention_ticks,
        RetentionCategory.AGGREGATE_RESULT: policy.aggregate_review_ticks,
    }[category]
    if created + duration > 2**63 - 1:
        raise _failure("retention_record")
    return RetentionRecord(
        policy.study_token,
        policy.policy_version,
        category,
        created,
        created + duration,
    )


def contains_forbidden_content(value: object) -> bool:
    """Conservative audit for aggregate/public governance structures."""

    forbidden_keys = {
        "text", "content", "message", "reply", "prompt", "url", "path",
        "qq", "nickname", "username", "consent_text", "signature_image",
        "contact", "identity_map", "secret", "credential", "api_key",
        "participant_token", "group_token",
        "window_token", "unit_token", "actor_token", "record_token",
        "job_token", "proof_token", "complaint_token", "incident_token",
    }
    token_pattern = re.compile(r"(?:st|gr|pa|co|ga|wi|un|cp|in|dj|dp|ac|pu)_[0-9a-f]{32}")
    url_pattern = re.compile(r"(?:https?://|www\.)", re.IGNORECASE)

    def visit(item: object, depth: int) -> bool:
        if depth > 12:
            return True
        if type(item) is dict:
            if len(item) > 512:
                return True
            for key, child in item.items():
                if type(key) is not str or key.lower() in forbidden_keys:
                    return True
                if visit(child, depth + 1):
                    return True
            return False
        if type(item) in {list, tuple}:
            return len(item) > 4096 or any(visit(child, depth + 1) for child in item)
        if type(item) is str:
            return bool(token_pattern.search(item) or url_pattern.search(item) or len(item) > 256)
        if type(item) is float:
            return not math.isfinite(item)
        return type(item) not in {int, bool, type(None)}

    return visit(value, 0)


__all__ = [
    "Action", "AgeStatus", "AuthorizationEvent", "AuthorizationReason",
    "CandidateSource", "Complaint", "ComplaintCategory", "ComplaintStatus",
    "ConsentAction", "ConsentEvent", "ConsentProjection", "ConsentState",
    "ContextType", "DeletionJob", "DeletionJobStatus", "DeletionProof",
    "DeletionProofStatus", "DeletionScope", "EligibilityBlocker",
    "EligibilityEvidence", "EligibilityResult", "EligibilityStatus", "GovernanceError",
    "GovernancePolicy", "GroupApprovalAction", "GroupApprovalEvent",
    "GroupApprovalProjection", "GroupApprovalState", "Incident",
    "IncidentCategory", "IncidentStatus", "LifecycleEvent", "LifecycleState",
    "ParticipantEligibility", "ROLE_ACTIONS", "RetentionCategory",
    "RetentionDisposition", "RetentionRecord", "Role", "SensitivePrescreen",
    "Severity", "StopReason", "StudyStop", "WindowCandidate",
    "WithdrawalCascade", "apply_deletion_proof", "assess_study_stop",
    "authorize_action", "bind_eligibility_evidence", "build_withdrawal_cascade", "contains_forbidden_content",
    "evaluate_window_eligibility", "project_consent", "project_group_approval",
    "mark_deletion_job_problem", "project_lifecycle", "retention_disposition",
    "retention_record_for", "validate_opaque_token",
    "validate_policy_version",
]

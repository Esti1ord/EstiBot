from __future__ import annotations

from dataclasses import replace

import pytest

from qq_hermes_bridge import human_annotation_governance as governance


def _token(prefix: str, index: int) -> str:
    return f"{prefix}_{index:032x}"


STUDY = _token("st", 1)
GROUP = _token("gr", 1)
PURPOSE = _token("pu", 1)
VERSION = "pv_0000000000000001"
ACTOR = _token("ac", 1)
DATA_ACTOR = _token("ac", 2)
AUDITOR = _token("ac", 3)


def _policy() -> governance.GovernancePolicy:
    return governance.GovernancePolicy(
        STUDY,
        PURPOSE,
        VERSION,
        True,
        True,
        False,
        (governance.ContextType.PUBLIC_GROUP,),
        (governance.CandidateSource.INVENTED_MECHANICAL,),
    )


def _consent_events(
    participant: int,
    *,
    action: governance.ConsentAction = governance.ConsentAction.CONSENT,
    version: str = VERSION,
) -> tuple[governance.ConsentEvent, ...]:
    token = _token("pa", participant)
    record = _token("co", participant)
    first = governance.ConsentEvent(
        1, STUDY, token, record, governance.ConsentAction.INVITE,
        PURPOSE, version, None, None, ACTOR,
    )
    second = governance.ConsentEvent(
        2, STUDY, token, record, action, PURPOSE, version,
        10 if action is governance.ConsentAction.CONSENT else None,
        100 if action is governance.ConsentAction.CONSENT else None,
        ACTOR,
    )
    return first, second


def _participant(
    index: int,
    *,
    action: governance.ConsentAction = governance.ConsentAction.CONSENT,
    age: governance.AgeStatus = governance.AgeStatus.ADULT,
    version: str = VERSION,
) -> governance.ParticipantEligibility:
    token = _token("pa", index)
    projection = governance.project_consent(
        _consent_events(index, action=action, version=version),
        study_token=STUDY,
        participant_token=token,
    )
    return governance.ParticipantEligibility(token, age, projection)


def _approval() -> governance.GroupApprovalProjection:
    record = _token("ga", 1)
    return governance.project_group_approval(
        (
            governance.GroupApprovalEvent(
                1, STUDY, GROUP, record, governance.GroupApprovalAction.REQUEST,
                PURPOSE, VERSION, None, None, ACTOR,
            ),
            governance.GroupApprovalEvent(
                2, STUDY, GROUP, record, governance.GroupApprovalAction.APPROVE,
                PURPOSE, VERSION, 10, 100, ACTOR,
            ),
        ),
        study_token=STUDY,
        group_token=GROUP,
    )


def _candidate(
    participants: tuple[governance.ParticipantEligibility, ...] | None = None,
) -> governance.WindowCandidate:
    participants = (_participant(1), _participant(2)) if participants is None else participants
    visible = tuple(item.participant_token for item in participants)
    return governance.WindowCandidate(
        STUDY,
        GROUP,
        _token("wi", 1),
        PURPOSE,
        VERSION,
        50,
        visible,
        visible,
        participants,
        _approval(),
        governance.ContextType.PUBLIC_GROUP,
        governance.CandidateSource.INVENTED_MECHANICAL,
        governance.SensitivePrescreen.CLEAR,
    )


def _lifecycle_to(target: governance.LifecycleState) -> tuple[governance.LifecycleEvent, ...]:
    states = (
        governance.LifecycleState.CANDIDATE,
        governance.LifecycleState.ELIGIBLE_FOR_CAPTURE,
        governance.LifecycleState.CAPTURED_IN_CONTROLLED_STORE,
        governance.LifecycleState.DEIDENTIFIED,
        governance.LifecycleState.RELEASED_FOR_ANNOTATION,
        governance.LifecycleState.ANNOTATION_COMPLETE,
        governance.LifecycleState.AGGREGATE_RETAINED,
        governance.LifecycleState.RAW_DELETION_DUE,
    )
    end = states.index(target)
    unit_token = _token("un", 1)
    eligibility_evidence = governance.bind_eligibility_evidence(
        _candidate(), _policy(), unit_token=unit_token
    )
    return tuple(
        governance.LifecycleEvent(
            index + 1,
            STUDY,
            unit_token,
            None if index == 0 else states[index - 1],
            state,
            DATA_ACTOR,
            eligibility=(
                eligibility_evidence
                if state is governance.LifecycleState.ELIGIBLE_FOR_CAPTURE
                else None
            ),
        )
        for index, state in enumerate(states[: end + 1])
    )


def test_exact_enums_tokens_versions_and_policy_boundary() -> None:
    assert tuple(item.value for item in governance.ConsentState) == (
        "not_invited", "invited", "consented", "declined", "withdrawn",
        "expired", "revoked_by_study",
    )
    assert tuple(item.value for item in governance.LifecycleState) == (
        "candidate", "eligible_for_capture", "captured_in_controlled_store",
        "deidentified", "released_for_annotation", "annotation_complete",
        "aggregate_retained", "raw_deletion_due", "raw_deleted_verified",
        "blocked", "quarantined", "suspended",
    )
    assert governance.validate_opaque_token(_token("pa", 1), "participant") == _token("pa", 1)
    assert governance.validate_policy_version(VERSION) == VERSION
    for value in ("pa_1", _token("gr", 1), "pa_" + "g" * 32, 12):
        with pytest.raises(governance.GovernanceError, match="opaque_token"):
            governance.validate_opaque_token(value, "participant")
    with pytest.raises(governance.GovernanceError, match="policy_version"):
        governance.validate_policy_version("v1")
    assert _policy().human_study_authorized is False


def test_consent_projection_order_transition_validity_and_reconsent_history() -> None:
    participant = _token("pa", 1)
    initial = governance.project_consent((), study_token=STUDY, participant_token=participant)
    assert initial.state is governance.ConsentState.NOT_INVITED
    active = governance.project_consent(
        _consent_events(1), study_token=STUDY, participant_token=participant
    )
    assert active.active_for(PURPOSE, VERSION, 50)
    assert not active.active_for(PURPOSE, VERSION, 100)

    withdrawal = governance.ConsentEvent(
        3, STUDY, participant, _token("co", 1),
        governance.ConsentAction.WITHDRAW, PURPOSE, VERSION, None, None, ACTOR,
    )
    new_invite = governance.ConsentEvent(
        4, STUDY, participant, _token("co", 2),
        governance.ConsentAction.INVITE, PURPOSE, VERSION, None, None, ACTOR,
    )
    new_consent = governance.ConsentEvent(
        5, STUDY, participant, _token("co", 2),
        governance.ConsentAction.CONSENT, PURPOSE, VERSION, 110, 200, ACTOR,
    )
    history = (*_consent_events(1), withdrawal, new_invite, new_consent)
    renewed = governance.project_consent(
        history, study_token=STUDY, participant_token=participant
    )
    assert renewed.record_token == _token("co", 2)
    assert renewed.active_for(PURPOSE, VERSION, 150)
    assert history[2].action is governance.ConsentAction.WITHDRAW

    with pytest.raises(governance.GovernanceError, match="consent_event_order"):
        governance.project_consent(
            (replace(_consent_events(1)[0], sequence=2),),
            study_token=STUDY,
            participant_token=participant,
        )
    with pytest.raises(governance.GovernanceError, match="consent_historical_rewrite"):
        governance.project_consent(
            (*history, replace(withdrawal, sequence=6)),
            study_token=STUDY,
            participant_token=participant,
        )
    with pytest.raises(governance.GovernanceError, match="consent_record_binding"):
        governance.project_consent(
            (_consent_events(1)[0], replace(_consent_events(1)[1], policy_version="pv_0000000000000002")),
            study_token=STUDY,
            participant_token=participant,
        )


def test_group_approval_is_separate_versioned_and_admin_never_substitutes_consent() -> None:
    approval = _approval()
    assert approval.active_for(PURPOSE, VERSION, 50)
    candidate = _candidate(())
    result = governance.evaluate_window_eligibility(candidate, _policy())
    assert result.status is governance.EligibilityStatus.BLOCKED
    assert governance.EligibilityBlocker.VISIBLE_SET_EMPTY in result.blockers
    with pytest.raises(governance.GovernanceError, match="opaque_token"):
        replace(_candidate(), declared_visible_participants=(GROUP,))

    record = _token("ga", 2)
    suspended_events = (
        governance.GroupApprovalEvent(
            1, STUDY, GROUP, record, governance.GroupApprovalAction.REQUEST,
            PURPOSE, VERSION, None, None, ACTOR,
        ),
        governance.GroupApprovalEvent(
            2, STUDY, GROUP, record, governance.GroupApprovalAction.APPROVE,
            PURPOSE, VERSION, 10, 100, ACTOR,
        ),
        governance.GroupApprovalEvent(
            3, STUDY, GROUP, record, governance.GroupApprovalAction.SUSPEND,
            PURPOSE, VERSION, None, None, ACTOR,
        ),
        governance.GroupApprovalEvent(
            4, STUDY, GROUP, _token("ga", 3), governance.GroupApprovalAction.REQUEST,
            PURPOSE, VERSION, None, None, ACTOR,
        ),
    )
    with pytest.raises(governance.GovernanceError, match="group_approval_record_overlap"):
        governance.project_group_approval(
            suspended_events, study_token=STUDY, group_token=GROUP
        )


def test_hostile_projection_dataclasses_fail_with_fixed_governance_errors() -> None:
    hostile_consent = object.__new__(governance.ConsentProjection)
    object.__setattr__(hostile_consent, "study_token", STUDY)
    with pytest.raises(governance.GovernanceError, match="consent_projection"):
        hostile_consent.active_for(PURPOSE, VERSION, 50)
    with pytest.raises(governance.GovernanceError, match="participant_eligibility"):
        governance.ParticipantEligibility(
            _token("pa", 1), governance.AgeStatus.ADULT, hostile_consent
        )

    hostile_approval = object.__new__(governance.GroupApprovalProjection)
    object.__setattr__(hostile_approval, "study_token", STUDY)
    with pytest.raises(governance.GovernanceError, match="group_approval_projection"):
        hostile_approval.active_for(PURPOSE, VERSION, 50)
    with pytest.raises(governance.GovernanceError, match="window_candidate"):
        replace(_candidate(), group_approval=hostile_approval)

    with pytest.raises(governance.GovernanceError, match="consent_projection"):
        governance.ConsentProjection(
            STUDY, _token("pa", 1), _token("co", 1),
            governance.ConsentState.INVITED, PURPOSE, VERSION, 10, 100, 2,
        )
    with pytest.raises(governance.GovernanceError, match="group_approval_projection"):
        governance.GroupApprovalProjection(
            STUDY, GROUP, _token("ga", 1),
            governance.GroupApprovalState.NOT_REQUESTED,
            PURPOSE, VERSION, None, None, 1,
        )


@pytest.mark.parametrize(
    ("mutator", "blocker"),
    (
        (lambda value: replace(value, policy_version="pv_0000000000000002"), governance.EligibilityBlocker.POLICY_VERSION_MISMATCH),
        (lambda value: replace(value, observed_visible_participants=(_token("pa", 1),)), governance.EligibilityBlocker.VISIBLE_SET_MISMATCH),
        (lambda value: replace(value, participants=(_participant(1),)), governance.EligibilityBlocker.UNKNOWN_PARTICIPANT),
        (lambda value: _candidate((_participant(1, age=governance.AgeStatus.MINOR),)), governance.EligibilityBlocker.MINOR_PARTICIPANT),
        (lambda value: _candidate((_participant(1, age=governance.AgeStatus.UNKNOWN),)), governance.EligibilityBlocker.AGE_UNKNOWN),
        (lambda value: _candidate((_participant(1, action=governance.ConsentAction.DECLINE),)), governance.EligibilityBlocker.CONSENT_DECLINED),
        (lambda value: replace(value, active_complaint=True), governance.EligibilityBlocker.ACTIVE_COMPLAINT),
        (lambda value: replace(value, incident_stop=True), governance.EligibilityBlocker.INCIDENT_STOP),
        (lambda value: replace(value, deletion_hold=True), governance.EligibilityBlocker.DELETION_HOLD),
        (lambda value: replace(value, study_suspended=True), governance.EligibilityBlocker.STUDY_SUSPENDED),
        (lambda value: replace(value, context_type=governance.ContextType.DIRECT_MESSAGE), governance.EligibilityBlocker.CONTEXT_NOT_ALLOWED),
        (lambda value: replace(value, source=governance.CandidateSource.RUNTIME_LOG), governance.EligibilityBlocker.SOURCE_NOT_ALLOWED),
        (lambda value: replace(value, sensitive_prescreen=governance.SensitivePrescreen.UNKNOWN), governance.EligibilityBlocker.SENSITIVE_PRESCREEN_NOT_CLEAR),
        (lambda value: replace(value, retention_valid=False), governance.EligibilityBlocker.RETENTION_INVALID),
        (lambda value: replace(value, storage_destination_valid=False), governance.EligibilityBlocker.STORAGE_DESTINATION_INVALID),
        (lambda value: replace(value, duplicate_window=True), governance.EligibilityBlocker.DUPLICATE_WINDOW),
        (lambda value: replace(value, previously_deleted=True), governance.EligibilityBlocker.PREVIOUSLY_DELETED),
        (lambda value: replace(value, runtime_or_model_override_used=True), governance.EligibilityBlocker.RUNTIME_OVERRIDE_FORBIDDEN),
    ),
)
def test_all_fixed_eligibility_blockers_fail_closed(mutator: object, blocker: governance.EligibilityBlocker) -> None:
    candidate = mutator(_candidate())  # type: ignore[operator]
    result = governance.evaluate_window_eligibility(candidate, _policy())
    assert result.status is governance.EligibilityStatus.BLOCKED
    assert blocker in result.blockers
    assert tuple(result.blockers) == tuple(
        item for item in governance.EligibilityBlocker if item in result.blockers
    )


def test_all_visible_active_consent_is_exact_and_eligible_without_authorizing_capture() -> None:
    result = governance.evaluate_window_eligibility(_candidate(), _policy())
    assert result == governance.EligibilityResult(governance.EligibilityStatus.ELIGIBLE, ())
    assert _policy().human_study_authorized is False


def test_capture_lifecycle_requires_rederived_candidate_policy_and_unit_binding() -> None:
    candidate = _candidate()
    evidence = governance.bind_eligibility_evidence(
        candidate, _policy(), unit_token=_token("un", 1)
    )
    assert evidence.result.status is governance.EligibilityStatus.ELIGIBLE

    blocked_candidate = replace(candidate, active_complaint=True)
    with pytest.raises(governance.GovernanceError, match="eligibility_evidence"):
        governance.EligibilityEvidence(
            _token("un", 1), blocked_candidate, _policy(), evidence.result
        )
    with pytest.raises(governance.GovernanceError, match="lifecycle_eligibility"):
        governance.LifecycleEvent(
            2, STUDY, _token("un", 2), governance.LifecycleState.CANDIDATE,
            governance.LifecycleState.ELIGIBLE_FOR_CAPTURE, DATA_ACTOR,
            eligibility=evidence,
        )

    forged = object.__new__(governance.EligibilityEvidence)
    object.__setattr__(forged, "unit_token", _token("un", 1))
    with pytest.raises(governance.GovernanceError, match="lifecycle_eligibility"):
        replace(_lifecycle_to(governance.LifecycleState.ELIGIBLE_FOR_CAPTURE)[1], eligibility=forged)


@pytest.mark.parametrize(
    ("action", "blocker"),
    (
        (governance.ConsentAction.WITHDRAW, governance.EligibilityBlocker.CONSENT_WITHDRAWN),
        (governance.ConsentAction.EXPIRE, governance.EligibilityBlocker.CONSENT_EXPIRED),
        (governance.ConsentAction.REVOKE, governance.EligibilityBlocker.CONSENT_REVOKED),
    ),
)
def test_terminal_consent_states_are_fixed_blockers(
    action: governance.ConsentAction, blocker: governance.EligibilityBlocker
) -> None:
    token = _token("pa", 1)
    event = governance.ConsentEvent(
        3, STUDY, token, _token("co", 1), action,
        PURPOSE, VERSION, None, None, ACTOR,
    )
    projection = governance.project_consent(
        (*_consent_events(1), event),
        study_token=STUDY,
        participant_token=token,
    )
    candidate = _candidate((
        governance.ParticipantEligibility(token, governance.AgeStatus.ADULT, projection),
    ))
    result = governance.evaluate_window_eligibility(candidate, _policy())
    assert blocker in result.blockers
    assert governance.EligibilityBlocker.CONSENT_NOT_ACTIVE in result.blockers


def test_not_yet_valid_and_ended_consent_are_not_coerced_active() -> None:
    token = _token("pa", 1)
    invite = _consent_events(1)[0]
    for start, end, blocker in (
        (60, 100, governance.EligibilityBlocker.CONSENT_NOT_YET_VALID),
        (10, 40, governance.EligibilityBlocker.CONSENT_VALIDITY_ENDED),
    ):
        consent = governance.ConsentEvent(
            2, STUDY, token, _token("co", 1), governance.ConsentAction.CONSENT,
            PURPOSE, VERSION, start, end, ACTOR,
        )
        projection = governance.project_consent(
            (invite, consent), study_token=STUDY, participant_token=token
        )
        candidate = _candidate((
            governance.ParticipantEligibility(token, governance.AgeStatus.ADULT, projection),
        ))
        result = governance.evaluate_window_eligibility(candidate, _policy())
        assert blocker in result.blockers
        assert governance.EligibilityBlocker.CONSENT_NOT_ACTIVE in result.blockers


def test_lifecycle_rejects_skips_reversals_and_event_reordering() -> None:
    valid = _lifecycle_to(governance.LifecycleState.AGGREGATE_RETAINED)
    assert governance.project_lifecycle(valid) is governance.LifecycleState.AGGREGATE_RETAINED
    with pytest.raises(governance.GovernanceError, match="lifecycle_transition"):
        governance.project_lifecycle(
            (
                valid[0],
                governance.LifecycleEvent(
                    2, STUDY, _token("un", 1), governance.LifecycleState.CANDIDATE,
                    governance.LifecycleState.RELEASED_FOR_ANNOTATION, DATA_ACTOR,
                ),
            )
        )
    with pytest.raises(governance.GovernanceError, match="lifecycle_transition"):
        governance.project_lifecycle(
            (*valid, governance.LifecycleEvent(
                len(valid) + 1, STUDY, _token("un", 1),
                governance.LifecycleState.AGGREGATE_RETAINED,
                governance.LifecycleState.DEIDENTIFIED, DATA_ACTOR,
            ))
        )
    with pytest.raises(governance.GovernanceError, match="lifecycle_event_order"):
        governance.project_lifecycle((valid[0], replace(valid[1], sequence=3)))
    with pytest.raises(governance.GovernanceError, match="lifecycle_eligibility"):
        governance.project_lifecycle(
            (
                valid[0],
                replace(valid[1], eligibility=None),
            )
        )
    blocked = governance.EligibilityResult(
        governance.EligibilityStatus.BLOCKED,
        (governance.EligibilityBlocker.CONSENT_DECLINED,),
    )
    blocked_candidate = _candidate((
        _participant(1, action=governance.ConsentAction.DECLINE),
    ))
    blocked_evidence = governance.EligibilityEvidence(
        _token("un", 1), blocked_candidate, _policy(),
        governance.evaluate_window_eligibility(blocked_candidate, _policy()),
    )
    assert blocked_evidence.result != blocked
    with pytest.raises(governance.GovernanceError, match="lifecycle_eligibility"):
        governance.project_lifecycle(
            (
                valid[0],
                replace(valid[1], eligibility=blocked_evidence),
            )
        )


def test_withdrawal_cascade_quarantines_schedules_deletion_and_reconsent_does_not_cancel_job() -> None:
    participant = _token("pa", 1)
    withdrawal = governance.ConsentEvent(
        3, STUDY, participant, _token("co", 1), governance.ConsentAction.WITHDRAW,
        PURPOSE, VERSION, None, None, ACTOR,
    )
    lifecycle = _lifecycle_to(governance.LifecycleState.RELEASED_FOR_ANNOTATION)
    cascade = governance.build_withdrawal_cascade(
        withdrawal,
        (lifecycle,),
        data_steward_actor_token=DATA_ACTOR,
        deletion_job_tokens=(_token("dj", 1),),
        due_tick=75,
    )
    assert tuple(item.to_state for item in cascade.lifecycle_events) == (
        governance.LifecycleState.QUARANTINED,
        governance.LifecycleState.RAW_DELETION_DUE,
    )
    assert cascade.assignments_revoked == 1
    assert cascade.deletion_jobs[0].scopes == tuple(governance.DeletionScope)
    historical_job = cascade.deletion_jobs[0]
    renewed = governance.project_consent(
        (
            *_consent_events(1),
            withdrawal,
            governance.ConsentEvent(
                4, STUDY, participant, _token("co", 2), governance.ConsentAction.INVITE,
                PURPOSE, VERSION, None, None, ACTOR,
            ),
            governance.ConsentEvent(
                5, STUDY, participant, _token("co", 2), governance.ConsentAction.CONSENT,
                PURPOSE, VERSION, 110, 200, ACTOR,
            ),
        ),
        study_token=STUDY,
        participant_token=participant,
    )
    assert renewed.active_for(PURPOSE, VERSION, 150)
    assert cascade.deletion_jobs[0] == historical_job

    repeated = governance.build_withdrawal_cascade(
        withdrawal,
        (lifecycle,),
        data_steward_actor_token=DATA_ACTOR,
        deletion_job_tokens=(),
        due_tick=90,
        historical_deletion_jobs=(historical_job,),
    )
    assert repeated.deletion_jobs == (historical_job,)
    assert repeated.lifecycle_events == ()
    assert repeated.group_suspended
    with pytest.raises(governance.GovernanceError, match="withdrawal_links"):
        governance.build_withdrawal_cascade(
            withdrawal,
            (lifecycle, lifecycle),
            data_steward_actor_token=DATA_ACTOR,
            deletion_job_tokens=(_token("dj", 2),),
            due_tick=90,
        )


def test_deletion_proof_is_count_only_independent_and_failure_or_overdue_suspends() -> None:
    lifecycle = _lifecycle_to(governance.LifecycleState.RAW_DELETION_DUE)
    job = governance.DeletionJob(
        _token("dj", 1), STUDY, _token("un", 1), _token("pa", 1), 1, 70,
        tuple(governance.DeletionScope), governance.DeletionJobStatus.DUE, DATA_ACTOR,
        tuple((scope, 1) for scope in governance.DeletionScope),
    )
    proof = governance.DeletionProof(
        _token("dp", 1), job.job_token, governance.DeletionProofStatus.VERIFIED,
        tuple((scope, 1) for scope in governance.DeletionScope), AUDITOR,
        governance.Role.AUDITOR, 1,
    )
    updated, event = governance.apply_deletion_proof(job, proof, lifecycle)
    assert updated.status is governance.DeletionJobStatus.VERIFIED
    assert event.to_state is governance.LifecycleState.RAW_DELETED_VERIFIED
    assert set(governance.DeletionProof.__dataclass_fields__) == {
        "proof_token", "job_token", "status", "scope_counts",
        "verified_by_actor_token", "verifier_role", "sequence",
    }
    with pytest.raises(governance.GovernanceError, match="deletion_separation"):
        governance.apply_deletion_proof(
            job, replace(proof, verified_by_actor_token=DATA_ACTOR), lifecycle
        )
    with pytest.raises(governance.GovernanceError, match="deletion_count"):
        governance.apply_deletion_proof(
            job,
            replace(
                proof,
                scope_counts=tuple(
                    (scope, 0) for scope in governance.DeletionScope
                ),
            ),
            lifecycle,
        )
    overdue, suspended = governance.mark_deletion_job_problem(
        job,
        lifecycle,
        status=governance.DeletionJobStatus.OVERDUE,
        actor_token=DATA_ACTOR,
    )
    assert overdue.status is governance.DeletionJobStatus.OVERDUE
    assert suspended.to_state is governance.LifecycleState.SUSPENDED
    assert governance.StopReason.DELETION_OVERDUE in governance.assess_study_stop(
        _policy(), (), (), (overdue,)
    ).reasons


def test_roles_separation_authorization_audit_and_incident_thresholds() -> None:
    history: tuple[governance.AuthorizationEvent, ...] = ()
    consent = governance.authorize_action(
        ACTOR, governance.Role.CONSENT_STEWARD,
        governance.Action.RECORD_CONSENT, history,
    )
    assert consent.allowed
    release = governance.authorize_action(
        ACTOR, governance.Role.ANNOTATION_COORDINATOR,
        governance.Action.RELEASE_WINDOW, (consent,),
    )
    assert not release.allowed
    assert release.reason is governance.AuthorizationReason.SEPARATION_OF_DUTY
    self_verify = governance.authorize_action(
        ACTOR, governance.Role.AUDITOR,
        governance.Action.VERIFY_DELETION, (consent, release),
    )
    assert not self_verify.allowed
    assert self_verify.reason is governance.AuthorizationReason.SEPARATION_OF_DUTY
    wrong_role = governance.authorize_action(
        AUDITOR, governance.Role.ANNOTATOR,
        governance.Action.VERIFY_DELETION, (consent, release, self_verify),
    )
    assert wrong_role.reason is governance.AuthorizationReason.ROLE_NOT_PERMITTED
    with pytest.raises(governance.GovernanceError, match="authorization_event_order"):
        governance.authorize_action(
            AUDITOR, governance.Role.AUDITOR, governance.Action.VIEW_AUDIT,
            (replace(consent, sequence=2),),
        )

    complaints = tuple(
        governance.Complaint(
            _token("cp", index), STUDY, index,
            governance.ComplaintCategory.OTHER, governance.Severity.LOW,
            governance.ComplaintStatus.ACTIVE,
        )
        for index in (1, 2, 3)
    )
    repeated = governance.assess_study_stop(_policy(), complaints, (), ())
    assert governance.StopReason.REPEATED_COMPLAINTS in repeated.reasons
    high = governance.assess_study_stop(
        _policy(),
        (replace(complaints[0], severity=governance.Severity.CRITICAL),),
        (), (),
    )
    assert governance.StopReason.HIGH_SEVERITY_COMPLAINT in high.reasons
    mixed = governance.assess_study_stop(
        _policy(),
        (
            replace(complaints[0], severity=governance.Severity.HIGH),
            complaints[1],
            complaints[2],
        ),
        (), (),
    )
    assert governance.StopReason.HIGH_SEVERITY_COMPLAINT in mixed.reasons
    assert governance.StopReason.REPEATED_COMPLAINTS not in mixed.reasons
    incident = governance.assess_study_stop(
        _policy(), (),
        (
            governance.Incident(
                _token("in", 1), STUDY, 1,
                governance.IncidentCategory.ACCESS_CONTROL_VIOLATION,
                governance.Severity.HIGH, governance.IncidentStatus.ACTIVE,
            ),
        ), (),
    )
    assert governance.StopReason.ACCESS_CONTROL_VIOLATION in incident.reasons


def test_retention_expiry_never_silently_extends_and_aggregate_requires_review() -> None:
    raw = governance.retention_record_for(
        _policy(), governance.RetentionCategory.RAW_STIMULUS, 1
    )
    aggregate = governance.retention_record_for(
        _policy(), governance.RetentionCategory.AGGREGATE_RESULT, 1
    )
    assert raw.expires_tick == 31
    assert aggregate.expires_tick == 366
    assert governance.retention_disposition(raw, _policy(), 30) is governance.RetentionDisposition.RETAIN
    assert governance.retention_disposition(raw, _policy(), 31) is governance.RetentionDisposition.SCHEDULE_DELETION
    assert governance.retention_disposition(aggregate, _policy(), 366) is governance.RetentionDisposition.SCHEDULE_REVIEW
    with pytest.raises(governance.GovernanceError, match="retention_policy_binding"):
        governance.retention_disposition(
            replace(raw, expires_tick=raw.expires_tick + 1), _policy(), 31
        )
    with pytest.raises(governance.GovernanceError, match="retention_policy_binding"):
        governance.retention_disposition(
            replace(raw, policy_version="pv_0000000000000002"), _policy(), 31
        )


def test_aggregate_privacy_audit_rejects_tokens_content_paths_and_urls() -> None:
    assert not governance.contains_forbidden_content({"count": 3, "status": "passed"})
    for payload in (
        {"participant_token": _token("pa", 1)},
        {"safe": _token("pa", 1)},
        {"path": "/private/location"},
        {"safe": "https://example.invalid"},
        {"content": "invented-but-still-forbidden"},
        {"count": float("nan")},
        {"count": float("inf")},
    ):
        assert governance.contains_forbidden_content(payload)

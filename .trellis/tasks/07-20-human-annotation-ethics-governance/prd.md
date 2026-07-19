# Human Annotation Ethics, Opt-in and Controlled Data-lifecycle Governance

## Goal

Build an offline, fail-closed governance layer that can determine whether a future group-chat window is
ethically eligible for human annotation, track consent/withdrawal/complaint/deletion state, and prove
through invented mechanical scenarios that unauthorized or unsafe windows cannot advance.

This task does not collect real consent, recruit participants, read chat content, capture stimuli,
launch a human study or authorize production integration. It only freezes governance rules and
implements content-free state contracts, validators, aggregate audits and mechanical tests.

## Motivation

Phase-12 completed the annotation ontology and offline agreement tooling. The CLI remains disabled
because annotation correctness is not enough: a technically valid label export may still be unethical
if a visible participant did not consent, withdrew, complained, appears unexpectedly, or if sensitive
content should never have entered the study.

The next question is:

> Can the platform prove, before any stimulus is captured or shown to an annotator, that every visible
> participant and the group satisfy a frozen opt-in policy, and can later withdrawal, incident or
> retention events reliably quarantine and delete affected units without leaking content?

## Conservative consent model

The initial protocol adopts a conservative all-visible-participants rule:

- group administrator approval is necessary but not sufficient;
- every person whose message would be visible in a stimulus must have active, unexpired consent;
- consent is purpose-specific to the named annotation study and cannot be inferred from ordinary bot
  use, group membership, silence or previous studies;
- consent must be recorded before capture eligibility;
- a participant may decline without losing normal bot access;
- a participant may withdraw later without justification;
- newly visible or previously unseen participants make a window ineligible until independently
  consented;
- minors or unknown-age participants are ineligible in this prototype unless a separately approved
  policy exists;
- direct messages, private replies and sensitive categories are outside scope by default.

No rule may infer consent from QQ roles, nicknames, admin status, participation frequency or model
prediction.

## Typed governance identities

Repository and aggregate artifacts use opaque tokens only:

- study token;
- group token;
- participant token;
- consent record token;
- window/unit token;
- complaint token;
- incident token;
- deletion job/proof token;
- actor-role token.

No QQ number, username, raw message, URL, exact timestamp, consent text, signature image, contact
information or reversible identity map may be committed. Identity/consent mappings belong to a future
external controlled store.

## Consent states

Participant consent is an immutable event stream projected into one current state:

- `not_invited`;
- `invited`;
- `consented`;
- `declined`;
- `withdrawn`;
- `expired`;
- `revoked_by_study`.

Only `consented` with the correct study purpose, policy version and validity interval is active.
Transitions must be explicit and monotone by event sequence. A later consent after withdrawal creates
a new record/version; it must not rewrite the historical withdrawal.

Group approval states are separate:

- `not_requested`;
- `approved`;
- `declined`;
- `withdrawn`;
- `expired`;
- `suspended`.

## Window eligibility

A content-free candidate window is eligible only if all are true:

- study policy is approved but real execution is separately authorized;
- group approval is active;
- visible participant set is non-empty and exactly declared;
- every visible participant has active purpose/version-matching consent at capture time;
- no participant is unknown, minor/age-unknown under the conservative policy, declined, withdrawn,
  expired or revoked;
- no active complaint, incident stop, deletion hold or study suspension applies;
- context type and source are allowlisted;
- sensitive-content prescreen status is `clear`;
- retention budget and storage destination are valid;
- the same window was not previously captured or deleted;
- no runtime/model/Phase-11 score is used to override consent.

Eligibility returns typed `eligible` or `blocked` with a fixed content-free reason set. It never returns
a probability or silently drops blockers.

## Lifecycle state machine

Future stimulus units move through a content-free state machine:

```text
candidate
  -> eligible_for_capture
  -> captured_in_controlled_store
  -> deidentified
  -> released_for_annotation
  -> annotation_complete
  -> aggregate_retained
  -> raw_deletion_due
  -> raw_deleted_verified
```

Any pre-release blocker goes to `blocked`. Withdrawal, complaint, unexpected participant, sensitive
content, access violation or policy mismatch moves a captured/released unit to `quarantined`; the unit
cannot be shown or analyzed until resolved. Withdrawal and deletion requests create a deletion job.

State transitions are append-only events. Current state is derived, never directly overwritten.

## Withdrawal and deletion

- withdrawal immediately blocks future capture and release;
- all affected non-aggregate units are quarantined;
- deletion scope includes raw and de-identified stimuli, per-unit annotations and caches when linkage
  exists;
- already published irreversible aggregate statistics are recorded as not individually reversible,
  and this limitation must appear in consent materials;
- a deletion proof records opaque scope/counts/status, not content or storage paths;
- deletion failure or timeout keeps the study suspended for affected groups;
- re-consent never cancels an outstanding deletion job for historical data.

This task implements state and audit contracts, not actual storage deletion.

## Complaint and incident stop

Complaint categories are fixed, content-free codes such as unauthorized inclusion, unwanted exposure,
sensitive-content handling, withdrawal failure, identity leak, annotator conduct and other.

Incident stop conditions include:

- any unauthorized visible participant;
- identity or raw-content leakage into an aggregate artifact;
- sensitive-content prescreen failure;
- deletion job overdue or failed;
- access-control violation;
- complaint severity at or above a frozen stop threshold;
- repeated lower-severity complaints crossing a frozen count threshold;
- policy/consent version mismatch;
- inability to prove current eligibility.

Stop is fail closed. Only an independently authorized resolution event may resume a study; the code in
this task must keep `human_study_authorized=false` regardless.

## Access roles

Typed roles and least-privilege actions:

- consent steward: manages invitation/consent/withdrawal records, cannot view annotation labels;
- data steward: manages controlled stimuli and deletion jobs, cannot alter labels or consent decisions;
- annotation coordinator: manages randomized assignments, sees de-identified stimuli only;
- annotator: sees assigned de-identified stimuli only;
- analyst: sees aggregate or de-identified label exports, not identity mapping;
- auditor: sees content-free event/audit records;
- system service: performs frozen mechanical transitions, no discretionary override.

No single role may both create consent, release a window and mark deletion verified.

## Retention policy contract

The implementation supports a manifest with explicit durations and bounds, but this task does not
choose final human-study durations. Mechanical tests use invented policy values only.

Retention events must distinguish raw stimuli, de-identified stimuli, per-unit labels, consent records,
deletion proofs and aggregate results. Expiry schedules deletion or review; it does not silently extend.

## Offline implementation scope

Implement standard-library immutable contracts for:

- policy manifest and version binding;
- consent/group approval event streams and projections;
- participant visibility declarations;
- candidate window eligibility;
- lifecycle transition validation;
- complaint/incident/stop events;
- withdrawal/deletion jobs and proofs;
- role/action authorization matrix;
- aggregate-only governance audit and gates;
- canonical signed replay and `0600` atomic output;
- default-disabled CLI that returns `human_study_not_authorized` before input probes.

No filesystem stimulus reader, QQ/runtime integration or real consent store is allowed.

## Invented governance scenarios

Mechanical tests and a later frozen rehearsal should cover:

- G0 all approvals/consents active: eligibility true;
- G1 one visible participant declined: capture blocked;
- G2 one visible participant withdrawn after capture: quarantine + deletion due;
- G3 unexpected visible participant: blocked/quarantine;
- G4 sensitive prescreen fail: study stop;
- G5 complaint severity stop: study stop;
- G6 retention expiry: deletion due;
- G7 deletion verified by independent role: terminal deleted state;
- G8 role conflict/self-approval attempt: rejected;
- G9 policy-version mismatch: blocked.

These scenarios are invented mechanics only and do not represent real consent rates or incidents.

## Tests

Tests must cover exact enums/schemas, invalid transitions, event ordering, version mismatch, re-consent
history, all-visible consent, unexpected participants, withdrawal cascade, deletion proof separation,
role conflicts, incident thresholds, retention expiry, aggregate privacy, canonical forgery rejection,
atomic output, CLI pre-probe, import isolation and Phase-11/12 immutability.

## Ethics boundary

Passing this task means only that governance state mechanics fail closed. Real use still requires an
identified responsible investigator/data controller, approved consent language, jurisdiction-specific
legal/ethics review, real storage/access controls, incident response staffing and explicit user
authorization.

## Standalone research records

Create separate records for:

1. Phase-13A governance/consent protocol freeze;
2. Phase-13B offline state-machine implementation;
3. invented governance rehearsal protocol/result if executed;
4. real ethics approval and pilot authorization only after external authority exists.

## Completion criteria

This task completes when protocol precedes implementation, contracts/state machine/audits are
implemented, invented tests/rehearsal pass, docs/specs are updated, and real execution remains disabled.
It does not complete the overall research or authorize a human pilot.

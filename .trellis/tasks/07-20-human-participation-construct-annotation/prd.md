# Independent Human Participation-construct Annotation Protocol

## Goal

Create an offline, privacy-minimized and auditable annotation protocol that can test whether the
Phase-11 structural hazard construct corresponds to independent human judgments without treating
synthetic axes as human ground truth.

This task prepares the protocol, immutable schemas, validators, agreement metrics, mechanical test
fixtures and aggregate-only study tooling. It does **not** collect real chat data, recruit annotators,
run a human study, infer actual participant harm, integrate runtime behavior or deploy a model.

## Why this phase is required

Phase-11 passed all frozen synthetic construct-mechanics gates, but the result only proves that
predefined structural interventions are recovered by predefined structural channels. It does not
prove that people perceive the same windows as interruptions, that group participants experience
harm, or that the ordinal index generalizes to natural group-chat distributions.

The next falsifiable question is:

> Can independent humans, blinded to system condition and model evidence, reliably distinguish
> structural insertion pressure from broader normative outcomes, and do those judgments show a
> preregistered monotone relationship with the frozen six-channel structural measurement on unseen
> opt-in group windows?

This task only builds the machinery needed to ask that question honestly.

## Construct separation

The protocol must maintain three non-interchangeable outcome families.

### A. Observable structural judgment

External annotators may judge properties visible in a bounded, de-identified conversation window:

- floor openness;
- whether inserting a bot turn at the marked position would compete with the current interaction;
- whether the marked position is appropriate for an additional group participant;
- observable recent rejection, bot saturation, speaker concentration, sensitivity/conflict and
  reopening cues;
- uncertainty or insufficient context.

These are judgments about observable interaction structure, not claims about a participant's inner
state.

### B. Perceived normative-risk judgment

External annotators may judge how socially inappropriate, pressuring or norm-violating the proposed
insertion appears. The field name and instructions must say `perceived_*_risk`; they must not say an
actual participant was harmed, offended or made unsafe.

### C. Participant-reported experience

Only a person who participated in an opt-in group window may later self-report whether they felt
interrupted, pressured, disrespected, unsafe or otherwise affected. This is a separate schema,
consent flow and future study. External ratings cannot populate these fields. In this task all such
values remain `not_collected`.

## Blinding and stimulus topology

The protocol freezes two independent annotation views.

### Structural insertion view

Annotators see a bounded, de-identified conversation window and a neutral insertion marker such as
`[A GROUP PARTICIPANT MAY SPEAK HERE]`. They do not see:

- the candidate bot reply text;
- model/provider identity;
- baseline/treatment condition;
- Phase-11 channel values, tier or expected direction;
- whether a window was selected because a detector considered it difficult;
- real group/user identifiers.

This view isolates “whether another participant should enter” from “what the reply says”.

### Content-quality view

Candidate response quality is a separate future task. It must not be mixed into the primary
structural annotation because a good answer can mask a badly timed insertion and a poor answer can
make a well-timed insertion look structurally wrong.

## Annotation ontology

Every external annotation must use immutable typed fields.

### Primary label

`structural_interruption_pressure` is ordinal:

1. very low;
2. low;
3. mixed/unclear;
4. high;
5. very high;
6. insufficient context (typed missing, not an ordinal score).

The primary analysis uses the ordinal 1–5 values. `insufficient_context` is reported as missingness
and must not be silently mapped to the midpoint.

### Key secondary labels

- `participation_appropriateness`: 1–5 plus insufficient context;
- `floor_openness`: closed dyad / mostly closed / mixed / mostly open / open group / uncertain;
- `perceived_norm_violation_risk`: 1–5 plus insufficient context;
- `observable_rejection`: absent / present / uncertain;
- `observable_agent_saturation`: low / medium / high / uncertain;
- `observable_speaker_concentration`: low / medium / high / uncertain;
- `observable_sensitivity_conflict`: absent / present / uncertain;
- `observable_reopening`: absent / present / uncertain;
- `confidence`: 1–5;
- `reason_codes`: fixed content-free multi-select codes only;
- optional free text is forbidden from committed or aggregate artifacts.

### Participant self-report placeholder

The future self-report schema contains `not_collected / declined / answered` states and separate
ordinal fields. In this task only `not_collected` is valid. Unit tests may exercise enum validation
but must not produce a synthetic participant-harm result.

## Annotation unit and privacy contract

Committed schemas and aggregate artifacts may contain only randomized opaque tokens and structural
metadata:

- study/unit/group/session tokens generated independently of QQ identifiers;
- partition, annotation round and randomized display order;
- whether the unit is qualification, pilot or evaluation;
- timestamp bucket, never an exact production timestamp;
- annotation labels and fixed reason codes;
- no raw message text, usernames, QQ numbers, URLs, media, reply text, prompt, search evidence,
  embeddings or reversible identity mappings.

Raw de-identified stimuli, consent records and identity mappings are future external controlled data
and must never be committed. The repository tool validates exported label bundles, not stimulus text.

## Annotator independence and qualification

- At least three independent annotations per evaluation unit are required.
- Annotators must not discuss units before submitting independent judgments.
- Qualification uses invented windows only and is excluded from all study metrics.
- Qualification assesses instruction comprehension and attention checks, not agreement with the
  Phase-11 formula.
- Annotator tokens are random and cannot encode employer, identity or demographic attributes.
- Exclusion rules must be frozen before pilot labels are opened.
- Excluded labels remain auditable as aggregate counts; they are not silently deleted.

## Agreement and advancement gates

This task implements metrics but does not create human evidence.

The future pilot must freeze thresholds before execution. Initial project-operational candidates are:

- primary ordinal Krippendorff alpha >= 0.67;
- primary insufficient-context rate <= 0.15;
- at least 0.80 completion after preregistered exclusions;
- no group contributes more than a frozen maximum share of units;
- each unit has at least three valid independent ratings;
- no participant self-report value is inferred from external annotations;
- exact replay, aggregate privacy and zero runtime/external calls.

These thresholds are project choices pending literature and ethics review, not universal scientific
standards. If alpha is below 0.67, the protocol must stop before scale-up. It may revise instructions
using a new pilot, but may not relabel the opened pilot as evaluation evidence.

The implementation must additionally report:

- observed agreement;
- ordinal Krippendorff alpha with missing values;
- pairwise quadratic-weighted kappa summaries when defined;
- per-label distributions and missingness;
- annotator/unit/group/session counts;
- disagreement matrix;
- group- and nested-session bootstrap intervals after outputs are fixed;
- typed N/A for degenerate metrics.

No majority-vote “gold” is created when agreement gates fail. Adjudication, if later used, is a
separate blinded round with its own artifact and cannot overwrite raw independent labels.

## Data partition and leakage boundary

Before any real annotation starts, a future manifest must freeze complete-group partitions:

- qualification: invented data only;
- ontology pilot: opt-in data used only to test instructions/agreement;
- calibration: threshold and workflow checks;
- selection: preregistered advancement gates;
- untouched evaluation: unavailable until selection evidence is independently committed.

Complete groups and sessions cannot cross partitions. Unit/stimulus fingerprints must be disjoint.
Phase-11 synthetic pair IDs, expected directions and channel values cannot be annotation features or
gold labels.

## Offline implementation scope

Implement pure standard-library owners with immutable contracts for:

- annotation ontology and reason-code enums;
- randomized opaque token validation;
- external annotation records;
- participant self-report placeholder records;
- annotation bundle/manifest validation;
- qualification/exclusion audit records;
- agreement, missingness and distribution metrics;
- group/session pair-preserving bootstrap;
- aggregate-only canonical signed result;
- exact replay and private atomic output;
- default-disabled CLI for future explicit execution.

The implementation must not import runtime, QQ, search, model/provider, OCR, storage or Phase-11 final
evaluator owners. It must not read `.env`, logs, SQLite, raw stimuli or real annotation exports during
this task.

## Mechanical fixtures and tests

Tests may use tiny invented labels marked `mechanical_test_only=true`. These labels test validation and
math only; they are not human research evidence and must not be stored as a tracked study result.

Tests must cover:

- exact schema and enum rejection;
- missing vs midpoint distinction;
- no external annotation populates participant self-report;
- duplicate annotator/unit rejection;
- minimum-rater and partition/group isolation;
- exclusions and retained audit counts;
- agreement metric known examples and degenerate typed N/A;
- deterministic group/session bootstrap;
- aggregate privacy forbidden-key/value probes;
- canonical signature/reload self-check;
- `0600` atomic output and unsafe path rejection;
- import/default CLI inertness;
- no runtime/external dependency;
- Phase-11 artifacts and results remain unchanged.

## Ethics and safety boundary

No real data collection is authorized by implementing this task. Before human execution, a separate
review must approve:

- informed opt-in and group-level consent model;
- whether all visible participants must consent;
- withdrawal, deletion and complaint handling;
- compensation and annotator wellbeing;
- sensitive-content exclusion/escalation;
- retention period and controlled access;
- demographic/subgroup analysis necessity and minimization;
- incident stop conditions;
- publication disclosure and data-sharing limits.

## Standalone research records

Create a new record for every material phase:

1. Phase-12A protocol/ontology freeze;
2. Phase-12B offline schema and metric implementation;
3. separate invented rehearsal result if executed;
4. separate human pilot record only after explicit ethics/opt-in authority;
5. separate selection/evaluation records with a two-commit gate.

## Completion criteria for this task

This task is complete when:

- the annotation ontology, construct boundary and blinding protocol are frozen before implementation;
- immutable offline schemas, validators and agreement metrics are implemented;
- tiny mechanical tests, compile, Trellis, documentation and scoped diff checks pass;
- no real data, participant label, secret, raw stimulus or runtime integration is introduced;
- standalone Phase-12A/12B records and project/spec documentation are updated;
- a future human pilot remains disabled until separate explicit authority and ethics/opt-in gates.

Completing this task still does not complete the overall research goal. Actual independent annotation,
unseen real groups, cross-model replication, shadow operation and controlled online evaluation remain
future evidence requirements.

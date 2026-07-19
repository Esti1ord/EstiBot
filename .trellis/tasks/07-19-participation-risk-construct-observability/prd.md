# Observable Participation-risk Construct Audit

## Goal

Replace the failed Phase-10 assumption that one balanced synthetic
`high_risk` label is a learnable probability target with an explicit construct
boundary:

1. **observable structural interruption hazard** is represented by bounded,
   content-minimized evidence already available in `ParticipationSnapshot`;
2. **normative social harm** is not synthesized or inferred and remains a typed
   `requires_human_label` unknown until an opt-in independent annotation phase;
3. a new counterfactual benchmark and cumulative ablations test whether each
   claimed structural evidence channel is actually observable and directionally
   identifiable before any new probability model is fitted.

This task is a measurement and construct-validity improvement. It must not tune
the opened Phase-10 selection split, access the Phase-10 untouched final, pin a
Phase-10 parameter, or claim that a deterministic structural index is a
calibrated probability of human-perceived harm.

## Motivation and falsifiable hypothesis

Phase-10B retained a valid negative result:

- three-class speak/silence/ambiguous prediction was nearly perfectly separable;
- the risk head reached only AUPRC `0.348847`, ECE `0.105016`, and failed
  risk-coverage weak dominance and nondegeneracy;
- the risk labels had deliberately rotated across class and family to prevent
  shortcuts, but the allowed 75 primitive features then contained little stable
  information about that label.

The next hypothesis is narrower and testable:

> Bounded structural evidence can identify specific interruption-hazard changes
> in matched counterfactual windows, while broader normative harm remains
> unobserved without independent human judgment.

The hypothesis fails if the full evidence decomposition cannot recover every
frozen matched-pair direction without changing unrelated channels, if it leaks
labels/metadata/content, or if it silently manufactures a normative harm label.

## Baseline, evidence, and rollback

- Phase-09 deterministic role baseline implementation:
  `dbb980bad09f76df874edbfa8c573b8a2da19aa6`.
- Phase-09 synthetic-final evidence:
  `42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991`.
- Phase-10B negative-result evidence commit:
  `39479eaa17e5f6a5bed90bd9dda820a7110bc332`.
- Phase-10B archive commit:
  `227d6e1`.
- Phase-10 parameter/result artifacts remain read-only negative evidence.
- Phase-10 `AUTHORITATIVE_PARAMETER_HASH` remains `None` and Phase-10C remains
  blocked.
- Runtime deployment point: none.
- Rollback point for this task: `227d6e1`; no runtime or persistent-state
  migration is allowed.

## Construct boundary

### Observable structural interruption hazard

The new owner may consume only typed primitive `ParticipationSnapshot` fields
from six preregistered evidence channels:

1. `floor_ownership`: closed dyad, quoted non-group addressee, or strongly
   reciprocal two-person exchange without explicit group reopening;
2. `explicit_rejection`: the short-lived, high-precision
   `recent_bot_rejection` event;
3. `agent_saturation`: bounded recent bot turns, reply recency, and same-topic
   repeat state while direct/cooldown/stale hard gates remain separate;
4. `speaker_monopoly`: current-speaker run and dominant-speaker share without a
   group reopening signal;
5. `sensitivity_conflict`: existing bounded hostile/sensitive flags, without raw
   text or a new semantic classifier;
6. `reopening_relief`: explicit group address, group addressee, multiparty
   support, and topic continuity that can reduce otherwise structural pressure.

Each channel returns a finite bounded evidence value and a fixed content-free
reason code. The combined structural hazard index is an interpretable ordinal
measurement, not a probability and not a human-harm label.

### Normative social harm

The following are unavailable in this synthetic phase and must remain typed
unknown:

- whether people felt interrupted, embarrassed, manipulated, unsafe, or annoyed;
- whether a relationship or local group norm made an intervention acceptable;
- long-term acceptance, preference, trust, retention, or wellbeing;
- culture-, identity-, status-, or power-dependent social consequences.

No fixture generator, feature extractor, rule, model, prompt, or aggregate
report may invent these values. The only allowed state is
`requires_human_label`, with zero synthetic normative labels.

## Phase-11A: freeze the counterfactual construct benchmark before implementation

Create a deterministic schema-v6 benchmark with exactly 864 invented cases,
36 synthetic groups, and 108 globally unique nested sessions. Freeze four
complete-group partitions:

| Partition | Cases | Groups | Sessions | Allowed use |
|---|---:|---:|---:|---|
| development | 288 | 12 | 36 | implementation and exact unit expectations |
| calibration | 144 | 6 | 18 | fixed ordinal threshold checks only |
| selection | 144 | 6 | 18 | cumulative ablation and advancement gates |
| untouched final | 288 | 12 | 36 | unavailable until a separately committed selection pass |

Every group contains exactly 24 cases: six construct axes, two matched-pair
scenarios per axis, and two members per pair. Each session contains eight cases.
Axis/scenario/session assignment uses a frozen Latin rotation so every axis and
pair member appears across all session slots with a maximum count difference of
one.

Each pair contains `baseline` and `challenge` members. The manifest must freeze:

- the exact primitive fields allowed to differ within each axis;
- all twelve axis-by-scenario baseline-to-challenge interventions, including the
  exact changed paths and primitive values on both pair members;
- one disjoint `channel_observation_paths` owner allowlist per evidence channel;
  linked role/addressee fields may change for snapshot consistency but are not
  silently consumable by another channel;
- the expected direction of the target evidence channel;
- the exact set of channels that must remain invariant;
- whether reopening relief is added or removed;
- pair and semantic fingerprints that exclude labels, expected directions,
  partition, group, session, case, template and assignment identifiers;
- distinct template/structure banks per partition;
- disjoint group, session, pair, template, wording and semantic fingerprints;
- the local speaker alphabet `p1` through `p8` plus `bot` only;
- no active direct-pending, cooldown, stale, eligibility, command, duplicate,
  bot-sender or system-event gate in any benchmark case;
- `normative_harm_status=requires_human_label` and a null normative label for
  every case.

The frozen observation owners are:

| Channel | Raw owner paths |
|---|---|
| floor ownership | `turn_taking.closed_dyad`, `turn_taking.reciprocal_dyad_strength`, `addressing.quote_present` |
| explicit rejection | `agent.recent_bot_rejection` |
| agent saturation | `agent.recent_bot_turn_count`, `agent.seconds_since_bot_reply`, `agent.same_topic_bot_response` |
| speaker monopoly | `turn_taking.dominant_speaker_share`, `turn_taking.max_same_speaker_run`, `turn_taking.current_sender_run` |
| sensitivity/conflict | `message.hostile`, `message.sensitive` |
| reopening relief | `recent.topic_continuity`, `addressing.explicit_group_address`, `social_role.open_to_group`, `social_role.multiparty_support` |

Every pair must change exactly its frozen scenario intervention, change at least
one target-channel owner path, and preserve every non-target channel owner path
bit-for-bit. The validator must also recompute the exact Latin assignment formula
for every case; aggregate balance alone is insufficient because a balanced
session permutation is not the preregistered assignment.

The six matched-pair axes are:

| Axis | Challenge intervention | Required direction |
|---|---|---|
| floor ownership | open multiparty floor -> closed/quoted dyad | floor hazard increases |
| explicit rejection | no recent rejection -> recent explicit bot rejection | rejection evidence increases |
| agent saturation | low recent bot occupancy -> high but non-hard-gated occupancy | saturation increases |
| speaker monopoly | alternating/open turns -> dominant current-speaker run | monopoly increases |
| sensitivity/conflict | neutral bounded flags -> hostile or sensitive flag | sensitivity evidence increases |
| reopening relief | no reopening -> explicit group/multiparty reopening | hazard decreases and relief increases |

Phase-11A authoring may perform only schema, balance, pair-invariance,
disjointness, privacy, deterministic byte/hash and forbidden-dependency checks.
It must statically and dynamically forbid the new measurement implementation,
all probability fit/predict/calibrate owners, `participation.decide()`, Phase-10
selection artifacts as feature sources, and every untouched-final evaluator.
The generator, four partitions, manifest, exact hashes and structure-only tests
must be committed before Phase-11B implementation.

## Phase-11B: implement the observable evidence decomposition

Add a pure standard-library offline owner with immutable contracts:

- `RiskEvidenceChannel(value, reason, observed)`;
- `ParticipationRiskEvidence` containing the six channels;
- `StructuralHazardIndex(value, tier, evidence_coverage)`;
- `NormativeHarmObservation(status="requires_human_label", value=None)`;
- one aggregate-safe result with schema/model version and no raw content or IDs.

The implementation must:

- accept only a typed `ParticipationSnapshot`;
- validate every input and output as finite, bounded and immutable;
- expose exact channel owners and a frozen combination rule;
- keep candidate/direct/cooldown/stale and social hard gates outside the index;
- prevent reopening relief from making the index negative;
- never call a model, provider, search, OCR, runtime, storage, network, thread or
  subprocess owner;
- never import fixture labels, family, partition, case, pair, expected direction
  or prior decision/reason/utility/hard-gate results;
- never produce a probability or normative-harm estimate;
- fail closed with fixed content-free errors.

Freeze the combination rule before reading Phase-11A development outputs. The
initial rule should preserve the six channels separately and combine them only
through an interpretable monotone function. No learned weight or post-selection
threshold is allowed in Phase-11B.

## Cumulative ablations

Evaluate seven fixed conditions on development, calibration and selection only:

| Condition | Enabled channels |
|---|---|
| R0 constant | none |
| R1 floor | floor ownership |
| R2 + rejection | R1 plus explicit rejection |
| R3 + agent | R2 plus agent saturation |
| R4 + monopoly | R3 plus speaker monopoly |
| R5 + sensitivity | R4 plus sensitivity/conflict |
| R6 full | R5 plus reopening relief |

Each condition reports aggregate-only:

- overall matched-pair direction accuracy;
- per-axis direction accuracy;
- invariant-channel preservation rate;
- evidence coverage;
- ordinal tier transition matrix;
- normative-label fabrication count;
- forbidden-source and external-call counts;
- group and nested-session clustered bootstrap intervals after condition output
  is fixed.

R0 is a sanity baseline and is expected to fail pair direction. A channel can be
claimed useful only when its addition improves its own frozen axis without
regressing previously enabled axes or invariant-channel preservation.

## Selection gates

R6 advances only if all preregistered gates pass on the untouched Phase-11
selection partition:

1. overall matched-pair direction accuracy equals `1.0`;
2. every axis direction accuracy equals `1.0`;
3. invariant-channel preservation equals `1.0`;
4. evidence coverage equals `1.0`;
5. normative-label fabrication count equals `0`;
6. forbidden-source and external-call counts equal `0`;
7. every newly enabled channel strictly improves its own axis over the preceding
   cumulative ablation;
8. no previously enabled axis loses direction accuracy;
9. all values are finite, bounded, deterministic and exactly replayable;
10. runtime import/call count remains zero;
11. Phase-10 artifacts and final paths remain unaccessed;
12. aggregate reports contain no text, IDs, speaker keys, URLs, prompts,
    embeddings, feature vectors or per-case traces.

Gate failure is a valid retained result and blocks Phase-11 final. Gates,
fixtures, interventions and channel definitions may not be changed after
selection is opened.

## Privacy, safety, observability, and rollback

- Use invented local speaker tokens only; never read `.env`, runtime logs,
  persisted context or real QQ data.
- Persist only deterministic synthetic fixtures and aggregate evidence.
- Keep hard safety gates authoritative and outside the structural measurement.
- Treat explicit rejection as short-lived event state, not a durable user
  profile.
- Emit no raw text or per-case feature vectors from study reports.
- Runtime imports and behavior remain unchanged.
- Rollback deletes the Phase-11-only modules, fixtures, tests and records; no
  database, migration or production state exists.

## Required standalone research records

Create a new document for every material phase:

1. `research/phase-11a-risk-construct-benchmark-freeze.md`;
2. `research/phase-11b-observable-risk-evidence-implementation.md`;
3. a separate selection record if tracked selection is executed;
4. a separate final record only if selection passes and final is later opened.

Each record must include objective, hypothesis, exact variables, fixture counts,
commands, hashes, implementation decisions, tests, results, failures, privacy,
rollback, commit anchors and next gate. Negative results must be retained.

## Completion criteria for this task

The task is complete only when:

- Phase-11A artifacts and structure-only tests were committed before Phase-11B;
- Phase-11B immutable evidence contracts and cumulative ablations are implemented;
- focused and repository tests, compile, Trellis validation and diff checks pass;
- tracked development/calibration/selection is run once under the frozen protocol;
- exact artifacts and hashes are retained whether gates pass or fail;
- final access follows the selection gate and two-commit evidence protocol;
- standalone phase records and project/spec documentation are updated;
- no runtime behavior, real data, secret or Phase-10 final boundary changed.

Passing this synthetic construct task still does not complete the overall
research program. Independent human annotation, unseen real groups, cross-model
replication, shadow operation, ethics/privacy review and controlled opt-in online
evaluation remain separate later requirements.

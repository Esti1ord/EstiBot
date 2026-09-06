# Stage D11 Outcome-Anchored Extractive Projection Design

## Status

Pre-implementation design freeze. D11 begins only after the frozen D10 negative
result. It does not revise V4 and does not use V4 confirmation output as passing
evidence.

D11 changes one runtime behavior variable relative to D10: an outcome item's
text must contain ordered extractive evidence from every host-authorized outcome
source, rather than only the latest resolution source. Topic, summary,
commitment, decision, correction, host skeleton, provenance, budgets, secret
policy, repository proposal type, and zero-provider boundary remain unchanged.

## Motivation and hypothesis

D10 made every emitted character source-extractive and eliminated provider
failure modes, but an omitted-subject resolution can render as an ungrounded
phrase such as a bare completion acknowledgement. The item still links its
opening and resolution sources, yet its text contains only the latter. A later
consumer cannot determine what completed from the outcome item alone.

The D11 hypothesis is that source-complete outcome composition will restore
open-loop and outcome meaning without reintroducing generation. The corresponding
evaluation repair is not a behavior variable: the new challenge must express
required concepts as exact source-supported surface atoms and prove that property
before any output is evaluated.

## Frozen upstream contracts

D11 retains without modification:

- `ProjectionSourceSnapshot`;
- the D8 `HostProjectionSkeleton` builder and exact equality check;
- item existence, kind, ref, ordered source aliases, and turn-key provenance;
- D10 topic and summary selection;
- D10 open-question, commitment, decision, and correction rendering;
- topic, summary, item, and total-text budgets;
- secret rejection and atomic repository stale/tombstone validation;
- zero provider, model, network, retry, fallback, and subprocess calls.

D10 and V4 remain immutable negative evidence. D11 uses a new projector and
renderer version rather than changing the meaning of the frozen D10 version.

## Outcome composition contract

For an `OUTCOME` slot only:

1. Take the exact ordered aliases from the host skeleton.
2. Require at least two aliases: the opening source and a later resolution
   source. Invalid topology omits the item and records a recall miss.
3. Extract bounded clauses with the existing Unicode delimiter and offset
   rules.
4. Select at least one non-empty clause or exact bounded substring from every
   authorized alias, preserving alias order.
5. Join selected fragments with the fixed separator.
6. If all aliases cannot contribute within the 360-character item budget, omit
   the outcome item. Do not silently retain only the latest source.
7. Keep `source_turn_keys` exactly equal to the full skeleton source list.
8. Validate mechanically that each required alias contributed at least one
   reconstructible fragment.

No fragment may be paraphrased, reordered across sources, or copied from a
non-slot source. A bare resolution may remain concise, but it is preceded by the
opening question or commitment that supplies its subject.

The implementation should use a fair deterministic budget. It first reserves
one bounded fragment per source and rejects the item if the reservation cannot
fit. Only then may it append additional clauses in source order. It must never
let a long first source starve the resolution source.

## New V5 challenge integrity

Create `episodic-projection-fidelity-v5` with sixty new invented cases, ten
families, thirty development and thirty confirmation cases, fifty-four semantic
cases, six local secret/invalid adversaries, and at least twenty-four high-risk
cases.

Before the first renderer evaluation, a standalone preflight must pass all of
the following:

- exact fixture bytes and public SHA-256 are sealed;
- all identifiers are disjoint from V1 through V4;
- every normalized source fingerprint is disjoint from V1 through V4;
- entity, location, schedule, and wording tokens are new;
- every topic, summary, and item requirement is represented as atomic surface
  alternatives;
- at least one alternative for every required atom is an exact normalized
  substring of the field's authorized source union;
- forbidden stale terms exist only in superseded sources;
- expected skeletons and statuses pass a mechanical oracle;
- no confirmation renderer output has been opened.

The source-support validator must reject labels that synthesize a phrase not
present in evidence. For example, two source words separated by a date must be
two required atoms, not one artificial contiguous phrase.

## Evaluator changes

The V5 evaluator retains D10 gates and adds:

- outcome source-contribution coverage: 1.000000;
- zero outcome items whose rendered text omits any host-authorized source;
- label satisfiability preflight: 100%;
- fixture source-fingerprint overlap with V1 through V4: zero.

Generic source-link coverage and extractive-text coverage remain necessary but
are no longer treated as sufficient semantic evidence.

The evaluator emits aggregate counts and ratios only. It never emits case IDs,
source text, labels, group/session/episode keys, fingerprints, paths, or
exceptions.

## Gates

All conditions are mandatory:

- fixture identity, disjointness, label satisfiability, and hash pass before
  output is opened;
- exact skeletons, statuses, and deterministic replay are 60/60;
- topic/summary support is 54/54;
- item precision and required-item recall are each at least 0.95;
- open-loop/outcome recall is at least 0.90;
- source-link, extractive-text, and outcome source-contribution coverage are
  each 1.000000;
- high-risk unsupported and stale-current-state counts are zero;
- all six adversaries store zero text;
- all ten families and both partitions pass independently;
- all external call counts are zero;
- focused and complete episodic regressions, privacy scans, static import checks,
  Python compilation, Trellis validation, and `git diff --check` pass.

A failed gate freezes D11 as negative evidence. It cannot be repaired by editing
V5 after output, lowering thresholds, or reusing any opened confirmation case.

## Service and runtime boundary

Only after the complete V5 offline gate passes may the existing projection
service accept the exact D11 projector type. Runtime selection must then be a
separate default-off, reversible configuration variable; the current selected
projector remains control.

A controlled write-only production smoke is still required before Stage D can
pass. It must operate only on registered allowed groups, make zero model calls,
add no awaited reply work, change no prompt or send behavior, and expose only
content-safe aggregate evidence.

## Safety, privacy, and rollback

D11 does not modify retrieval, prompt use, background-fact confidence, planner
state, participation, language realization, OCR, search, model routing,
validation, or sending. Long-term group retention and explicit deletion
contracts remain unchanged.

Rollback removes only the D11 projector, V5 fixture/preflight/evaluator, tests,
and research records. It retains D8 skeletons and all V1-through-V4 negative
evidence. Recovery hardening and Stage E remain blocked until both the offline
and controlled write-only Stage D gates pass.

# Stage D8 Host-Owned Projection Skeleton Design

## Status

Pre-output design freeze. No provider output may be opened against this design
until the host skeleton contracts, deterministic builder, strict parser,
disjoint fixture, mechanical oracle, hostile mutations, and focused regression
all pass from sealed bytes.

This stage changes one variable only: structural projection authority moves
from the semantic provider to deterministic host code. It does not change the
source reader, archive selection, provider route, model, timeout, retry policy,
repository lifecycle, runtime defaults, retrieval, prompts used for replies,
participation, generation, validation, or sending.

## Motivation and hypothesis

The frozen D7 result proved that prompt-only projection cannot reliably make a
model own item existence, kind, reference, provenance, and correction state at
the same time. Source-link coverage was complete, but item precision was
`0.528571`, required recall was `0.616667`, seventeen high-risk unsupported
items were emitted, and neither partition passed.

The D8 hypothesis is narrower: if deterministic local code preauthorizes every
possible item slot and owns its kind, reference, and ordered sources, provider
text can no longer create a structurally unsupported item. The provider may
still abstain, so semantic recall remains an empirical gate rather than an
assumption.

## Ownership boundary

The host owns:

- the skeleton and output schema versions;
- the ordered top-level provenance set;
- whether an item slot exists;
- each slot's exact `i01`, `i02`, ... reference;
- each slot's exact item kind;
- each slot's ordered source aliases;
- materialization of stored turn keys from aliases;
- response parsing, secret rejection, bounds, and atomic proposal construction.

The provider owns only bounded natural-language values for topic, summary, and
preauthorized item slots. For any field it may explicitly abstain. It cannot
add a slot, omit a slot record, reorder slots, change a reference, provide a
kind or source, or promote remembered content into instructions.

## Immutable host contracts

Introduce private, repr-safe immutable values equivalent to:

~~~python
HostProjectionSlot(
    ref: str,
    kind: EpisodeItemKind,
    source_aliases: tuple[str, ...],
)

HostProjectionSkeleton(
    episode_key: str,
    top_source_aliases: tuple[str, ...],
    slots: tuple[HostProjectionSlot, ...],
    version: str = "episode-projection-skeleton-v1",
)
~~~

Deep validation requires exact built-in types, sequential references, source
order matching the immutable `ProjectionSourceSnapshot`, no duplicate slots,
no topic/summary item kinds, at most twelve slots, one to eight sources per
slot, and every slot source contained in top-level provenance. A forged frozen
instance must fail the same validation as a newly constructed invalid value.

## Deterministic slot builder

The builder consumes only the exact source snapshot and bounded lexical
signals. It performs no model, storage, runtime, network, prompt, or retrieval
work.

1. Normalize text with the shared NFKC/casefold/whitespace owner.
2. Detect primary question, commitment, and decision anchors from frozen local
   punctuation and phrase families. Negated, cancelled, quoted-only, or
   descriptive phrases do not create a primary slot.
3. Treat an explicit `EpisodeRelation.CORRECTION` or frozen correction phrase
   as a correction anchor. Its provenance is the current source plus the
   nearest prior compatible primary source when one exists.
4. Treat an explicit `EpisodeRelation.RESOLUTION` or frozen completion/result
   phrase as an outcome anchor. Its provenance is the current source plus the
   nearest prior open-question, commitment, or decision source when one exists.
5. A reversal updates the matching decision slot's provenance to the ordered
   union of original and correction sources and also creates a correction slot.
   The provider cannot preserve the stale decision using only the old source.
6. Omitted-subject continuation is eligible only when exactly one compatible
   prior primary anchor exists inside the bounded snapshot. Competing anchors
   cause that derived slot to be omitted.
7. Deduplicate by exact `(kind, ordered sources)` and assign sequential refs
   only after final ordering. Capacity truncation is deterministic and never
   drops an earlier correction or outcome in favor of a later lower-priority
   primary slot.
8. Top-level provenance is the ordered union of all slot sources. When no item
   slot exists, it is a bounded deterministic narrative set formed from the
   first substantive source, explicit callback/correction/resolution sources,
   and the final substantive source. It is never provider-selected.

Lexical detection is deliberately conservative. Missing a slot reduces recall;
it cannot be repaired by allowing the provider to invent one. Later changes to
the detector require a new standalone experiment and disjoint challenge.

## Strict provider output schema

The response is one bare JSON object:

~~~json
{
  "schema_version": "episode-projection-host-v1",
  "topic": {"action": "emit", "text": "..."},
  "summary": {"action": "emit", "text": "..."},
  "fills": [
    {"ref": "i01", "action": "emit", "text": "..."},
    {"ref": "i02", "action": "abstain", "text": null}
  ]
}
~~~

`fills` must contain exactly one record for every skeleton slot in the same
order. `emit` requires a bounded nonempty string. `abstain` requires JSON null.
Topic or summary abstention makes the whole projection an `abstained` result
with no proposal. Item abstention omits only that item from the materialized
proposal. The provider never returns sources, kinds, confidence, lifecycle,
scores, instructions, or identifiers.

Unknown fields, duplicate keys, wrappers, wrong schemas, missing/extra/reordered
fills, altered refs, non-string actions, coercions, non-null abstention text,
empty emit text, oversize output, control text, secrets, and extra trailing
content fail closed. Any attempted `kind` or `sources` field is an unknown-field
failure, not ignored metadata.

## Materialization and authority firewall

After strict parsing, host code constructs `EpisodeProjectionProposal` from:

- topic and summary text from accepted provider fills;
- top-level turn keys resolved only from the skeleton;
- item kind, ref, and source turn keys copied only from the matching skeleton
  slot;
- item text from the accepted provider fill.

There is no code path from provider JSON to item kind, item reference, source
alias selection, turn-key resolution, projection state, lifecycle, retrieval,
or reply behavior. A hostile response cannot be partially accepted. Secret or
malformed output stores zero new text and preserves any prior validated
revision under the existing repository transaction rules.

## New disjoint sealed challenge

Create `episodic-projection-fidelity-v3` with sixty invented cases, ten families
with six cases each, thirty development and thirty untouched confirmation cases,
fifty-four semantic cases, six parser adversaries, and at least twenty-four
high-risk cases. All identifiers, entities, locations, schedules, wording,
source texts, and semantic fingerprints must be disjoint from V1 and V2.

The fixture freezes both expected host structure and semantic concepts:

- exact skeleton status, top sources, slot refs, kinds, and sources;
- required topic, summary, and item concepts with bounded alternatives;
- allowed item abstention only as a measured recall miss;
- forbidden stale-state phrases;
- exact adversarial parser status.

The same ten behavioral families remain so results are comparable at the gate
level without being a paired claim: ordinary topic/summary, question/resolution,
commitment/outcome, decision/reversal, high-risk correction, interleaving with
omitted subjects, callback revision, long/truncated source, no-projectable item,
and parser/source/secret adversaries.

## Mechanical and provider gates

Before any provider call:

- all 60 expected skeletons match exactly;
- the mechanical semantic oracle passes all ten family gates and both
  partitions;
- exact statuses are 60/60;
- source-link coverage is 1.00;
- source-supported item precision is at least 0.95;
- required-item recall and open-loop/outcome recall are each at least 0.90;
- high-risk unsupported count is zero;
- all six adversaries reject exactly;
- duplicate-key, wrong-ref, reorder, missing/extra fill, injected kind/source,
  stale summary, secret, malformed container, forged DTO, and response-bound
  mutations fail closed;
- fixture bytes and hash, evaluator behavior, prompt bytes/hash, versions, and
  thresholds are sealed.

Only then may one complete provider experiment run against the full frozen
challenge. It retains the existing fifteen-second timeout, one call per semantic
case, no retry, no fallback, and aggregate-only reporting. A failure is retained
without changing labels, lexical anchors, alternatives, thresholds, prompt,
model, or opened confirmation data.

## Runtime, privacy, and rollback

D8 remains offline and write-only. Existing V1/V2 projector behavior and every
episodic runtime switch remain unchanged and default off. No production group
database, archive, prompt context, route, participation decision, generation,
validation, or send action is opened by this implementation slice.

Private text remains repr-hidden. Research, tests, CLI output, and receipts use
invented content or aggregate counters only. No group/user identifier, opaque
key, hash derived from private content, prompt, provider output, path, endpoint,
model/provider identity, URL, credential, or exception text enters passive
output or Git.

Rollback removes only the D8 skeleton/projector owner, V3 fixture/evaluator,
tests, and this record. It retains all prior negative evidence and does not
delete stored episodic data. Recovery hardening and Stage E remain blocked until
the host-owned projection contract passes its complete fidelity gate.

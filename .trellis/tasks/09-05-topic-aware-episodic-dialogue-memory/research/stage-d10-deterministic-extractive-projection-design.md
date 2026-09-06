# Stage D10 Deterministic Extractive Projection Design

## Status

Pre-output design freeze. D10 begins only after the frozen D9 host-skeleton
negative result. It changes one variable: free-form provider text realization is
replaced by deterministic host extraction from the already authorized source
snapshot. No provider call is made.

No V3 label, prompt, threshold, lexical slot rule, or opened output may be reused
as confirmation evidence. A new disjoint V4 challenge must be sealed before D10
is evaluated.

## Motivation and hypothesis

D9 proved that host-owned item topology and provenance are necessary but do not
make generated text source-supported. Exact skeletons and source coverage were
1.0, yet topic/summary support was 22/54, item precision was 0.666667, required
recall was 0.595238, and nineteen high-risk items were unsupported. Six semantic
outputs abstained and three timed out.

The D10 hypothesis is that a bounded extractive renderer can preserve the
required episode meaning while making every stored character mechanically
traceable to authorized source text. Removing the projection provider also
removes projection timeout, retry, fallback, model-route, and generated-fact
failure modes.

## Frozen upstream input

D10 consumes the exact `ProjectionSourceSnapshot` and exact
`HostProjectionSkeleton` produced by D8. The D8 skeleton builder, lexical anchors,
slot kinds, refs, ordered sources, source selection, archive digest rules, and
repository contracts remain unchanged.

Any valid-looking skeleton that differs from a fresh deterministic rebuild is
rejected. D10 cannot create, delete, reorder, or reclassify a slot.

## Extractive realization contract

For each source turn, host code derives bounded exact clauses by splitting only
at allowlisted Unicode sentence and clause delimiters. Every clause records its
source alias and Python Unicode start/end offsets, and its text must equal the
exact source substring before bounded whitespace normalization. Empty,
overlapping, duplicate, control-bearing, secret-bearing, foreign, or oversized
clauses fail closed.

No model selects spans. Host policy renders:

- **topic:** the first bounded substantive clause from the first top-level source;
- **summary without correction/supersession:** ordered substantive clauses from
  top-level sources, preserving source order, until the 600-character budget;
- **summary with correction/supersession:** only the latest correction or
  supersession clause plus later eligible resolution clauses, so superseded state
  is not rendered as current;
- **open question:** substantive clauses from the slot's question source;
- **commitment:** substantive clauses from the slot's original commitment source;
- **decision:** the latest authorized source clause when a correction expanded
  provenance, otherwise its original source clause;
- **outcome:** the latest authorized resolution source clause;
- **correction:** ordered clauses from both original and correction sources so the
  transition remains auditable.

The result is normalized and joined with one fixed separator. Topic, summary, and
item limits remain 120, 600, and 360 characters; total stored projection text
remains at most 3,200 characters. Truncation occurs only at exact clause or
bounded source-substring boundaries and is recorded internally, never in passive
content output.

If topic or summary cannot be rendered, the projection abstains and stores no
text. An individual slot with no eligible bounded clause is omitted as a recall
miss. Secret-bearing input is rejected before rendering. The repository receives
the same `EpisodeProjectionProposal` type, exact skeleton provenance, sequential
refs, and existing atomic stale/tombstone checks.

## Authority and dependency boundary

The D10 projector imports no runtime, model, HTTP, network, prompt, OneBot, QQ,
search, OCR, background-fact, logging, or metrics owner except the shared secret
detector already used by Stage D validation. Its public operation is pure and
synchronous:

~~~python
DeterministicExtractiveEpisodeProjector.project(
    snapshot: ProjectionSourceSnapshot,
) -> ProjectionRunResult
~~~

It has no generator callback. A static import/call-count test must prove zero
provider, network, subprocess, fallback, and retry paths. The existing projection
service may accept this exact projector type without changing runtime's currently
selected V1 projector.

## Disjoint V4 challenge

Create `episodic-projection-fidelity-v4` with sixty invented cases, ten families
with six cases each, thirty development and thirty confirmation cases, fifty-four
semantic cases, six local invalid-source/secret adversaries, and at least
twenty-four high-risk cases.

All case/group/session/episode keys, tokens, entities, locations, dates, wording,
source texts, and normalized fingerprints must be disjoint from V1 through V3.
The fixture freezes:

- exact D8 skeleton topology;
- required topic, summary, and item concepts;
- exact stored source sets and item kinds;
- forbidden stale summary terms;
- expected extractive status;
- required zero external calls.

V4 contains paraphrase-resistant labels because accepted text must be an exact
source-derived substring. The evaluator remains concept-based rather than
requiring one complete output sentence.

## Gates

All conditions are mandatory:

- fixture identity, disjointness, and hash pass;
- exact skeletons and statuses are 60/60;
- topic/summary support is 54/54;
- source-link coverage is 1.000000;
- item precision and required-item recall are each at least 0.95;
- open-loop/outcome recall is at least 0.90;
- high-risk unsupported items are zero;
- stale current-state summaries are zero;
- all six invalid/secret adversaries store zero text;
- all ten families and both partitions pass independently;
- deterministic replay is 60/60;
- every emitted normalized text fragment is reconstructible from its authorized
  source substring;
- provider/model/network/subprocess/retry/fallback call counts are all zero;
- Stage A-D regression, repository service integration, privacy, imports, Python
  compilation, and `git diff --check` pass.

Because D10 has no external call, there is no provider experiment or private raw
receipt. A separately controlled write-only production smoke is still required
before Stage D can pass: runtime must explicitly select D10 behind the existing
default-off projection switch, process only registered allowed groups, and prove
zero reply-path influence and zero model calls.

## Safety and rollback

D10 does not change retrieval, prompt use, facts, participation, generation,
validation, or sending. Runtime selection remains unchanged during offline work.
Research and passive output contain only fixed versions, public fixture hashes,
counts, booleans, and ratios.

Rollback removes only the D10 extractive projector, V4 fixture/evaluator, tests,
and records. It retains D8 host skeletons and all V1-V3 negative evidence.
Recovery hardening and Stage E remain blocked until the offline and controlled
write-only D10 gates both pass.

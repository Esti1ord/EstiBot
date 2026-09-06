# Stage D10 Deterministic Extractive Projection: Frozen Negative Result

## Status

The sealed V4 challenge was opened once against
`episodic-projector-v4-deterministic-extractive`. Stage D10 did not pass and
must not be integrated into the projection service or selected by runtime.

This record freezes both the challenge-validity failure and the observed
aggregate projection result. V4 source text, labels, thresholds, hashes, and
confirmation cases must not be edited or rerun to manufacture a passing result.
No production group archive or episodic database was read or written, no
provider was called, and no reply behavior changed.

## Goal and hypothesis

D10 tested whether removing the semantic provider and deterministically
extracting text from the D8 host-authorized source skeleton could preserve
episode meaning while making every stored character mechanically attributable
to source text.

The safety and authority half of the hypothesis passed. The semantic fidelity
and challenge-integrity half did not.

## Frozen inputs

- Dataset: `episodic-projection-fidelity-v4`.
- Fixture SHA-256:
  `f6daf0eef096d65b74acbb25996b2678b5957427476ec92d77fee023edfeecf2`.
- Projector: `episodic-projector-v4-deterministic-extractive`.
- Skeleton: `episode-projection-skeleton-v1`.
- Renderer: `episode-extractive-renderer-v1`.
- Sixty invented cases in ten six-case families.
- Thirty development and thirty confirmation cases.
- Fifty-four semantic cases and six local secret adversaries.
- At least twenty-four high-risk cases.
- Zero provider, model, network, retry, fallback, or subprocess calls.

## Challenge-integrity failure

The required V1-through-V3 source-fingerprint disjointness check was missing
before the fixture was sealed and first evaluated. The later complete fixture
test found:

- 132 unique V4 normalized source fingerprints;
- 370 unique normalized source fingerprints across V1 through V3;
- six exact fingerprint overlaps.

Case, group, session, and episode identifiers are disjoint, and the new entity
tokens remain absent from earlier fixtures, but source-text overlap alone fails
the mandatory disjointness gate. V4 therefore cannot serve as valid positive
confirmation evidence. The six overlaps are frozen; they must not be removed
from V4 after output was observed.

## Frozen aggregate result

The first complete local evaluation and the post-helper-regression replay
produced the same aggregate result:

- overall gate: failed;
- exact host skeletons: 60/60;
- exact statuses: 60/60;
- deterministic replays: 60/60;
- supported topic and summary: 36/54;
- projected items: 84;
- source-supported required items: 66/84;
- item precision: 0.785714;
- required-item recall: 0.785714;
- open-loop and outcome recall: 30/48, or 0.625000;
- source-link coverage: 1.000000;
- extractive-text coverage: 1.000000;
- high-risk unsupported items: six;
- secret adversaries rejected: 6/6;
- families passed: 7/10;
- partitions passed: 0/2;
- provider, network, retry, and fallback calls: zero.

The failed families were exactly:

- open question and resolution;
- commitment and outcome;
- interleaved omitted subject.

## Root-cause analysis

Two separate problems were exposed.

First, the V4 scoring contract contains surface-label errors. Some expected
alternatives combine words that are not contiguous in the authorized source,
such as a verb pair separated by a date or a completion phrase separated by
another particle. The evaluator performs normalized substring matching, so
those labels cannot be satisfied by a correct extractive renderer. Because the
confirmation partition was already opened, the labels cannot now be repaired.

Second, D10 has a real architectural completeness gap. An outcome slot links
both the original open item and the later resolution, but D10 renders outcome
text from only the latest resolution source. In an omitted-subject resolution
such as an isolated completion acknowledgement, the item text loses what was
completed even though its provenance still lists the earlier source. Structural
source links and generic extractive coverage therefore overstate semantic
completeness.

A separate implementation defect was also corrected: the clause-selection
helper retained only the first clause from each authorized source, contrary to
the frozen D10 design. A regression now requires all clauses to remain in source
order. The V4 aggregate result did not change after this correction, so it is
not the cause of the eighteen required-item misses.

## Architectural conclusion

D10 proves useful safety properties but cannot authorize Stage D:

- local deterministic extraction removes provider and timeout risk;
- every emitted unit is source-extractive;
- skeleton and source authority remain exact;
- secrets fail closed;
- but source links do not prove every semantically required source contributed
  to the rendered item;
- and the V4 confirmation challenge is invalid for a positive decision.

Do not weaken the substring scorer, rewrite V4 labels, remove overlapping
sources, lower fidelity gates, or proceed to service/runtime integration.

The next eligible variable is D11 outcome-anchored extractive composition. It
retains D10 for all fields except outcome item rendering: every outcome must
include bounded ordered evidence from both its opening source and its resolution
source. A new V5 challenge must validate source-fingerprint disjointness and
surface-label satisfiability before any renderer output is opened.

## Tests and commands

The evidence is reproduced with:

~~~bash
./venv/bin/python -m pytest \
  tests/test_episodic_memory_extractive_projector.py \
  tests/test_episodic_memory_projection_fixture_v4.py \
  tests/test_episodic_memory_projection_replay_v4.py -q

./venv/bin/python -m \
  qq_hermes_bridge.episodic_memory_projection_replay_v4 \
  tests/fixtures/episodic_memory_projection_fidelity_v4.json
~~~

The replay CLI intentionally exits one because the frozen gate failed. Its
stdout contains aggregate fields only.

## Safety and rollback

- Runtime still selects the earlier projector type; D10 is not service-wired.
- Projection, reconciliation, retrieval Shadow, and prompt use remain blocked.
- No private identifier, raw production content, provider output, prompt,
  credential, URL, or filesystem path is recorded here.
- `report.txt` and unrelated dirty files remain untouched.
- Rollback removes only the D10 projector, V4 fixture/evaluator, focused tests,
  and D10 records while retaining all earlier negative evidence.

# Stage B Deterministic Segmentation Replay

## Phase goal

Implement and verify the pure deterministic boundary between accepted group
turn candidates and episode assignments. The stage must improve structural
topic assignment over the legacy capacity control without importing runtime,
provider, prompt, archive-write, or send behavior.

## Hypothesis

Explicit reply anchors, bounded local topic features, active-window state,
correction and resolution markers, and mandatory ambiguity abstention can
recover the intended episode relation for interleaved and returning topics more
reliably than assigning every turn to the most recent capacity bucket.

## Frozen baseline and variable

- Control: `legacy_capacity_assignment`, which continues the newest active
  episode and otherwise creates a new seed episode.
- Treatment: `deterministic-segmenter-v1`.
- Sole variable: deterministic episode assignment and relation selection.
- Fixed: invented inputs, group scope, source order, timestamps, lexical
  normalization, fixture labels, timing constants, and evaluator gates.
- Provider, network, runtime, archive write, prompt, generation, and send calls:
  zero.

The frozen timing constants are a 20-minute active gap, six-hour maximum
uninterrupted episode span, and 365-day ordinary callback horizon.

## Implementation

Added:

- `qq_hermes_bridge/episodic_memory_lexical.py`;
- `qq_hermes_bridge/episodic_memory_segmenter.py`;
- `qq_hermes_bridge/episodic_memory_replay.py`;
- `tests/fixtures/episodic_memory_segmentation_v1.json`;
- `tests/test_episodic_memory_segmenter.py`;
- `tests/test_episodic_memory_replay.py`.

The segmenter is pure and receives only an immutable turn candidate plus an
immutable, same-group tuple of episode snapshots. It applies the following
ordered policy:

1. reject cross-group, reordered, missing-anchor, and ineligible-anchor input;
2. honor one explicit reply anchor, continuing an active episode or creating a
   linked callback episode for dormant or closed history;
3. attach correction or resolution only when one candidate is uniquely best;
4. allow a short omitted-subject continuation only when exactly one active
   thread exists;
5. rank bounded lexical topic and unresolved-item overlap with participant
   support;
6. abstain when competing candidates fall within the frozen score margin;
7. otherwise continue an active episode, create a linked callback episode, or
   seed a deterministic new episode.

Ordinary active continuation carries no historical `related_episode_key`.
Correction and resolution within an active episode carry an explicit self-link,
while a callback, dormant correction, or dormant resolution creates a new
episode linked to its historical source. This keeps repository temporal links
distinct from ordinary same-episode membership.

## Frozen invented challenge

The fixture is SHA-256 pinned as:

~~~text
feed6cfcaa446379aaa1b3cac2d28085f8956e5abc8576fbd5a53779d5abccaa
~~~

It contains 18 required templates with four disjoint replicas each, for 72
cases total. Families cover immediate continuation, topic switch callbacks,
long-range callbacks, explicit replies, unique and ambiguous short follow-ups,
shared vocabulary, active and dormant corrections, question and commitment
resolution, decision reversal, interleaving, bot-human continuation, media
placeholders, cross-group input, ineligible history, and restart/order
equivalence.

The evaluator rejects hash drift, duplicate JSON keys, schema drift, wrong
fixture or segmenter versions, malformed labels, missing families, and invalid
replica bounds. Public CLI output contains aggregate counts, rates, fixed
versions, the invented fixture hash, and fixed error reasons only.

## Preserved negative evidence

The first frozen replay did not pass:

~~~text
treatment exact: 52 / 72
control exact: 8 / 72
passed: false
~~~

All 20 mismatches were in five active topic-continuation families. Topic,
episode, relation, quality, and status selection were correct, but the treatment
incorrectly emitted a self-valued `related_episode_key` for ordinary
continuation. The fixture and thresholds were not changed. The implementation
was corrected so only temporal transition relations carry the link.

## Final replay result

~~~text
cases: 72
families: 18
minimum cases per family: 4
treatment exact: 72 / 72 (1.000000)
control exact: 8 / 72 (0.111111)
callback exact: 16 / 16
correction or resolution exact: 20 / 20
ambiguity abstention exact: 4 / 4
reversed-order deterministic: 72 / 72
cross-group contamination: 0
ineligible-history links: 0
passed: true
~~~

This establishes the Stage B assignment gate only. It does not establish the
later retrieval Recall@1, open-loop F1, retrieval latency, production Shadow,
or human relevance gates.

## Privacy, safety, and behavior invariants

- Every replay case is invented.
- Candidate text, speaker keys, turn keys, episode keys, and paths are hidden
  from result objects and public CLI output.
- The segmenter and evaluator import no runtime, model, network, archive-write,
  prompt, generation, or outbound owner.
- No database, environment, service, provider, prompt, or send state is read or
  changed.
- Ambiguous membership is returned as abstention and cannot be persisted by the
  Stage A repository.
- Cross-group, deleted, disabled, superseded, missing-anchor, and reordered
  inputs fail closed.

## Verification

Executed with the project virtual environment:

~~~text
python -m py_compile \
  qq_hermes_bridge/episodic_memory_contracts.py \
  qq_hermes_bridge/episodic_memory_repository.py \
  qq_hermes_bridge/episodic_memory_lexical.py \
  qq_hermes_bridge/episodic_memory_segmenter.py \
  qq_hermes_bridge/episodic_memory_replay.py

python -m qq_hermes_bridge.episodic_memory_replay \
  tests/fixtures/episodic_memory_segmentation_v1.json

python -m pytest \
  tests/test_episodic_memory_repository.py \
  tests/test_episodic_memory_segmenter.py \
  tests/test_episodic_memory_replay.py \
  tests/test_background_facts.py \
  tests/test_background_facts_runtime.py -q

git diff --check
~~~

Result: 53 tests passed, compilation passed, the frozen replay passed, and the
diff check passed.

## Known limitations

- The segmenter is not connected to accepted production ingress.
- Episode snapshots are assembled only by tests; no runtime snapshot adapter or
  bounded coordinator exists yet.
- The treatment has no semantic projection and cannot create summary, outcome,
  or open-loop items.
- Repository retrieval remains offline and is not evaluated by this assignment
  challenge.
- The lexical policy is intentionally local and conservative; later evidence
  must measure false merge, false split, and weak-topic prevalence without
  silently lowering abstention safeguards.

## Rollback

Stage B rollback removes the lexical, segmenter, replay, fixture, and their
focused tests, while retaining the inert Stage A contracts and repository. No
production data or visible behavior currently depends on Stage B.

## Commit status

The cumulative Stage A-through-D implementation was committed at 45122e9.
The Stage B rollback boundary is the lexical, segmenter, replay, segmentation
fixture, and focused tests within that commit.

## Next gate

Stage C may add write-only runtime structural learning. It must schedule derived
work only after the accepted-event, deduplication, self-echo, command, secret,
and raw-archive-attempt boundaries; use independent bounded per-group capacity;
and prove exact route, output, provider-call, prompt, generation, validation,
and send equivalence. Projection, retrieval Shadow, Planner hints, and prompt
consumption remain unauthorized.

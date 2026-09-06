# Stage C Write-Only Runtime Learning

## Phase goal

Connect deterministic episodic segmentation to accepted production ingress as
an independent, bounded, asynchronous write path. The stage persists only
structural episode state and preserves route, model-call, prompt, generation,
validation, send, and return-value behavior.

## Hypothesis and frozen variable

Accepted group turns can become group-isolated episode structure after the
archive boundary without adding awaited work or remote calls to the reply path.

- Baseline: Stage A repository and Stage B segmenter remain inert offline
  components; recent context, legacy summaries, background facts, OCR, search,
  Planner Shadow, prompts, generation, validation, and sending are unchanged.
- Sole variable: accepted ingress may schedule local structural persistence in
  a background worker.
- Projection, retrieval Shadow, Planner hints, prompt consumption, and proactive
  influence remain disabled and have no consumer.
- Added provider calls: zero.
- Added awaited reply-path work: zero.

## Implementation

Added runtime configuration and write ownership in:

- `qq_hermes_bridge/episodic_memory_runtime.py`;
- `qq_hermes_bridge/episodic_memory_service.py`.

Thin wiring lives in `qq_hermes_bridge/runtime.py`, strict aggregate-only
fields live in `qq_hermes_bridge/runtime_stats.py`, and default-off operating
controls are documented in `.env.example` and `README.md`.

~~~text
accepted group event
  -> event deduplication and group precheck
  -> raw archive attempt
  -> command handling
  -> secret and self-echo filtering
  -> private EpisodeTurnCandidate
  -> bounded per-group queue
  -> asyncio.to_thread(local segmentation + SQLite transaction)
  -> content-safe aggregate observation
~~~

Scheduling occurs only when the archive result is neither invalid nor an error.
Disabled learning initializes no repository. Commands, self echoes, malformed
identifiers, oversize text, and authentication-secret-like content are filtered.

Turn and speaker identities become group-scoped HMAC keys. The turn table stores
a content digest and structural metadata, not raw turn text. An explicit OneBot
reply anchor is accepted only when exactly one bounded anchor exists. Segment
types are reduced to a bounded structural tuple.

The coordinator owns 64 pending candidates globally and 16 per group. A batch
contains at most 12 turns or 6,000 source characters and waits at most 150 ms.
Each group has one ordered worker. Full queues return `busy` without delaying
the route. Lifespan shutdown drains bounded work and then cancels remaining
tasks without changing reply shutdown ownership.

Repository outcomes are explicitly classified as stored, duplicate, abstained,
rejected, or error. Restart-safe segmentation context is reconstructed from
persisted episode state and source-linked structural lexical tokens.
Participant deletion removes corresponding structural tokens; tombstones retain
deletion authority.

## Architectural decisions confirmed

1. Structural learning is admitted after the archive attempt. The archive
   remains the authoritative rebuild source.
2. Its coordinator is independent from background facts, OCR, context, style
   learning, and generation capacity.
3. Runtime wiring schedules work and immediately continues the existing route.
   No Stage C return value is consumed.
4. Projection and retrieval switches are parsed but have no Stage C owner or
   consumer.
5. Passive output uses fixed enums, bounded counts, and bounded durations only;
   identities, keys, hashes, text, topics, times, paths, prompts, provider data,
   URLs, SQL, and exception text are excluded.
6. Long retention does not imply automatic conversational use. Stored structure
   remains inert until separately gated projection and retrieval phases pass.

## Verification

The focused Stage C runtime, service, status, integration, and statistics set
passed with 57 tests. The combined episodic and background-fact gate passed with
60 tests. The complete OneBot ingress-adjacent regression set passed with 404
tests. Python compilation and `git diff --check` passed.

A real temporary-directory integration proved that accepted ingress created one
structural episode and turn, zero projected items, zero model calls, zero sends,
and the exact unchanged route result. Import-boundary tests verify that Stage C
owners do not import prompt, provider, HTTP, outbound, or OneBot modules.

The full repository suite result was:

~~~text
3349 passed, 1 skipped, 19 failed
~~~

Eighteen failures belong to pre-existing locked language-mechanics/factorial
artifacts. One is caused by an unrelated untracked OCR detector benchmark
importing `subprocess`. None involve Stage A-C episodic files. This negative
evidence remains recorded rather than being hidden or reclassified.

## Controlled production write-health evidence

A bounded aggregate-only production observation found:

- the service active and health endpoint healthy;
- one private database at schema version 1, with successful SQLite quick
  integrity check and mode `0600`;
- one structural episode, thirteen stored turns, and zero projected items;
- thirteen candidate observations, all queued;
- thirteen learning observations and thirteen stored turns;
- zero candidate errors, storage errors, rejects, duplicates, or abstentions;
- maximum observed local learning duration of 16.266 ms.

This satisfies the Stage C write-health gate because Stage C measures safe
admission and persistence, not semantic correctness or retrieval quality. It
does not satisfy the later seven-operational-date, two-group, 200-candidate
Stage E production Shadow gate.

No private identifiers, source keys, text, exact times, paths, or provider data
are recorded here.

## Known limitations

- Structural tokens are not semantic summaries or prompt-ready evidence.
- The production observation is too small to establish retrieval relevance or
  cross-group coverage.
- Episodes lacking authoritative archive sources must remain structural-only in
  Stage D.
- Episodic administration is not runtime-connected yet, although repository
  primitives exist.
- The cumulative Stage A-through-D implementation commit is 45122e9.

## Rollback

Disable `EPISODIC_MEMORY_LEARNING_ENABLED` first. Existing private state then
remains inert. Code rollback removes Stage C wiring, service, settings, stats,
documentation, and tests while retaining Stage A-B offline components. Data
deletion is a separate tombstone-aware administrative action.

## Commit status

The cumulative Stage A-through-D implementation was committed at 45122e9.
Nothing was pushed.

## Next gate

Stage D may implement one independently enabled, asynchronous, write-only
semantic projection variable using
`stage-d-asynchronous-semantic-projection-design.md`. It must not add a serial
model call, retrieval consumer, prompt section, Planner dependency, or visible
behavior change.
